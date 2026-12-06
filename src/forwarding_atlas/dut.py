"""A deterministic synthetic device under test (DUT).

The synthetic DUT is a methodology test article, not a model of the MT7621. It has hidden
eligibility rules, a finite flow table, set-associative hash buckets, idle expiry and configuration
transitions. The learner sees only :class:`~forwarding_atlas.core.Observation` values; the oracle
snapshot is for tests and post-hoc analysis.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .core import (
    SCHEMA_VERSION,
    AdvanceTime,
    Direction,
    FlushFlows,
    LatencyBucket,
    Observation,
    ObservationSequence,
    Outcome,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    Stimulus,
    StimulusSequence,
)
from .hashing import flow_hash


class TablePolicy(StrEnum):
    SOFTWARE_FALLBACK = "software_fallback"
    EVICT_LRU = "evict_lru"
    DROP = "drop"


class IneligibleAction(StrEnum):
    SOFTWARE = "software"
    DROP = "drop"


@dataclass(frozen=True, slots=True)
class SyntheticDutConfig:
    """Hidden configuration of the synthetic DUT."""

    offload_enabled: bool = True
    max_frame_len: int = 1518
    allowed_protocols: tuple[Protocol, ...] = (Protocol.UDP, Protocol.TCP)
    allow_fragmented: bool = False
    allow_extension_headers: bool = False
    allow_vlan: bool = True
    allow_srv6: bool = False
    allow_vxlan: bool = False
    flow_table_capacity: int = 4
    hash_buckets: int = 2
    bucket_capacity: int = 2
    idle_timeout_ticks: int = 4
    warmup_packets: int = 1
    on_table_full: TablePolicy = TablePolicy.SOFTWARE_FALLBACK
    flush_on_offload_change: bool = True
    require_bidirectional: bool = False
    ineligible_action: IneligibleAction = IneligibleAction.SOFTWARE
    payload_dependent: bool = False
    payload_block_tag: str = "blocked"

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "allowed_protocols",
            tuple(item if isinstance(item, Protocol) else Protocol(item) for item in self.allowed_protocols),
        )
        object.__setattr__(
            self,
            "on_table_full",
            self.on_table_full if isinstance(self.on_table_full, TablePolicy) else TablePolicy(self.on_table_full),
        )
        object.__setattr__(
            self,
            "ineligible_action",
            self.ineligible_action
            if isinstance(self.ineligible_action, IneligibleAction)
            else IneligibleAction(self.ineligible_action),
        )
        if not 64 <= self.max_frame_len <= 9000:
            raise ValueError("max_frame_len must be between 64 and 9000")
        if self.flow_table_capacity < 1:
            raise ValueError("flow_table_capacity must be at least 1")
        if self.hash_buckets < 1:
            raise ValueError("hash_buckets must be at least 1")
        if self.bucket_capacity < 1:
            raise ValueError("bucket_capacity must be at least 1")
        if self.idle_timeout_ticks < 1:
            raise ValueError("idle_timeout_ticks must be at least 1")
        if self.warmup_packets < 1:
            raise ValueError("warmup_packets must be at least 1")

    def to_dict(self) -> dict[str, Any]:
        return {
            "offload_enabled": self.offload_enabled,
            "max_frame_len": self.max_frame_len,
            "allowed_protocols": [item.value for item in self.allowed_protocols],
            "allow_fragmented": self.allow_fragmented,
            "allow_extension_headers": self.allow_extension_headers,
            "allow_vlan": self.allow_vlan,
            "allow_srv6": self.allow_srv6,
            "allow_vxlan": self.allow_vxlan,
            "flow_table_capacity": self.flow_table_capacity,
            "hash_buckets": self.hash_buckets,
            "bucket_capacity": self.bucket_capacity,
            "idle_timeout_ticks": self.idle_timeout_ticks,
            "warmup_packets": self.warmup_packets,
            "on_table_full": self.on_table_full.value,
            "flush_on_offload_change": self.flush_on_offload_change,
            "require_bidirectional": self.require_bidirectional,
            "ineligible_action": self.ineligible_action.value,
            "payload_dependent": self.payload_dependent,
            "payload_block_tag": self.payload_block_tag,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SyntheticDutConfig:
        return cls(**data)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


@dataclass(slots=True)
class FlowEntry:
    key: tuple[Any, ...]
    created_tick: int
    last_seen_tick: int
    packets: int
    bucket: int
    hw_eligible: bool
    direction_seen: set[Direction] = field(default_factory=set)

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": list(self.key),
            "created_tick": self.created_tick,
            "last_seen_tick": self.last_seen_tick,
            "packets": self.packets,
            "bucket": self.bucket,
            "hw_eligible": self.hw_eligible,
            "directions": sorted(item.value for item in self.direction_seen),
        }


class SyntheticDut:
    """Deterministic synthetic forwarding device."""

    def __init__(self, config: SyntheticDutConfig | None = None, *, record_events: bool = True) -> None:
        self.config = config or SyntheticDutConfig()
        self.record_events = record_events
        self.tick = 0
        self.offload_enabled = self.config.offload_enabled
        self.flows: dict[tuple[Any, ...], FlowEntry] = {}
        self.events: list[dict[str, Any]] = []
        self.reset_count = 0
        self.last_reason: str | None = None

    def reset(self) -> None:
        self.tick = 0
        self.offload_enabled = self.config.offload_enabled
        self.flows.clear()
        self.events.clear()
        self.reset_count += 1
        self.last_reason = None

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            observation = self._send_packet(stimulus.packet)
        elif isinstance(stimulus, AdvanceTime):
            self.tick += stimulus.ticks
            self._expire()
            self.last_reason = "time_advanced"
            observation = Observation(outcome=Outcome.NO_OUTPUT)
        elif isinstance(stimulus, SetOffload):
            changed = stimulus.enabled != self.offload_enabled
            if changed and self.config.flush_on_offload_change:
                self._clear_flows("offload_change_flush")
            self.offload_enabled = stimulus.enabled
            self.last_reason = "offload_set"
            observation = Observation(outcome=Outcome.NO_OUTPUT)
        elif isinstance(stimulus, FlushFlows):
            self._clear_flows("explicit_flush")
            self.last_reason = "flows_flushed"
            observation = Observation(outcome=Outcome.NO_OUTPUT)
        else:  # pragma: no cover - exhaustive guard
            raise TypeError(f"unsupported stimulus type: {type(stimulus)!r}")

        self.events.append(
            {
                "tick": self.tick,
                "stimulus": stimulus.kind,
                "outcome": observation.outcome.value,
                "reason": self.last_reason,
                "flow_count": len(self.flows),
            }
        )
        return observation

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def _clear_flows(self, reason: str) -> None:
        self.flows.clear()
        self.last_reason = reason

    def _expire(self) -> None:
        expired = [
            key
            for key, entry in self.flows.items()
            if self.tick - entry.last_seen_tick >= self.config.idle_timeout_ticks
        ]
        for key in expired:
            del self.flows[key]
        if expired:
            self.last_reason = "idle_expiry"
            if self.record_events:
                self.events.append(
                    {
                        "tick": self.tick,
                        "stimulus": "idle_expiry",
                        "outcome": "no_output",
                        "reason": "idle_expiry",
                        "flow_count": len(self.flows),
                    }
                )

    def _bucket(self, key: tuple[Any, ...]) -> int:
        return flow_hash(key, self.config.hash_buckets)

    def _bucket_keys(self, bucket: int) -> list[tuple[Any, ...]]:
        return [key for key, entry in self.flows.items() if entry.bucket == bucket]

    def _evict_lru(self, bucket: int | None = None) -> tuple[Any, ...] | None:
        candidates = [(key, entry) for key, entry in self.flows.items() if bucket is None or entry.bucket == bucket]
        if not candidates:
            return None
        key, _ = min(
            candidates,
            key=lambda item: (
                item[1].last_seen_tick,
                item[1].created_tick,
                item[0],
            ),
        )
        del self.flows[key]
        return key

    def _eligibility(self, packet: Packet) -> tuple[bool, str]:
        if not self.offload_enabled:
            return False, "offload_disabled"
        if packet.frame_len > self.config.max_frame_len:
            return False, "frame_too_large"
        if packet.protocol not in self.config.allowed_protocols:
            return False, "protocol"
        if packet.fragmented and not self.config.allow_fragmented:
            return False, "fragmented"
        if packet.extension_headers and not self.config.allow_extension_headers:
            return False, "extension_header"
        if packet.vlan_tags and not self.config.allow_vlan:
            return False, "vlan"
        if packet.srv6 and not self.config.allow_srv6:
            return False, "srv6"
        if packet.vxlan and not self.config.allow_vxlan:
            return False, "vxlan"
        if self.config.payload_dependent and packet.payload_tag == self.config.payload_block_tag:
            return False, "payload"
        return True, "eligible"

    def _install(self, packet: Packet, key: tuple[Any, ...]) -> tuple[FlowEntry | None, str]:
        if len(self.flows) >= self.config.flow_table_capacity:
            if self.config.on_table_full is TablePolicy.DROP:
                return None, "table_full_drop"
            if self.config.on_table_full is TablePolicy.EVICT_LRU:
                self._evict_lru()
            else:
                return None, "table_full_software"

        bucket = self._bucket(key)
        if len(self._bucket_keys(bucket)) >= self.config.bucket_capacity:
            if self.config.on_table_full is TablePolicy.DROP:
                return None, "bucket_full_drop"
            if self.config.on_table_full is TablePolicy.EVICT_LRU:
                self._evict_lru(bucket)
            else:
                return None, "bucket_full_software"

        entry = FlowEntry(
            key=key,
            created_tick=self.tick,
            last_seen_tick=self.tick,
            packets=1,
            bucket=bucket,
            hw_eligible=True,
            direction_seen={packet.direction},
        )
        self.flows[key] = entry
        return entry, "installed"

    def _software(self, packet: Packet) -> Observation:
        return Observation(
            outcome=Outcome.FORWARDED_SOFTWARE,
            egress_port=packet.egress_port,
            latency_bucket=LatencyBucket.HIGH,
            path_class_source="oracle",
            observer_id="synthetic-dut",
            uncertainty="deterministic",
        )

    def _hardware(self, packet: Packet) -> Observation:
        return Observation(
            outcome=Outcome.FORWARDED_HARDWARE,
            egress_port=packet.egress_port,
            latency_bucket=LatencyBucket.LOW,
            path_class_source="oracle",
            observer_id="synthetic-dut",
            uncertainty="deterministic",
        )

    def _drop(self) -> Observation:
        return Observation(
            outcome=Outcome.DROPPED,
            egress_port=None,
            latency_bucket=LatencyBucket.NONE,
            path_class_source="oracle",
            observer_id="synthetic-dut",
            uncertainty="deterministic",
        )

    def _send_packet(self, packet: Packet) -> Observation:
        self._expire()
        key = packet.flow_key()
        eligible, reason = self._eligibility(packet)
        self.last_reason = reason

        if key in self.flows:
            entry = self.flows[key]
            entry.last_seen_tick = self.tick
            entry.packets += 1
            entry.direction_seen.add(packet.direction)

            if not eligible:
                if self.config.ineligible_action is IneligibleAction.DROP:
                    return self._drop()
                return self._software(packet)
            if not entry.hw_eligible:
                return self._software(packet)
            if entry.packets <= self.config.warmup_packets:
                return self._software(packet)
            if self.config.require_bidirectional and Direction.REVERSE not in entry.direction_seen:
                return self._software(packet)
            return self._hardware(packet)

        if not eligible:
            if self.config.ineligible_action is IneligibleAction.DROP:
                return self._drop()
            return self._software(packet)

        entry, install_reason = self._install(packet, key)
        self.last_reason = install_reason
        if entry is None:
            if install_reason.endswith("_drop"):
                return self._drop()
            return self._software(packet)
        # The first packet installs state and is processed by the slow path.
        return self._software(packet)

    def oracle_snapshot(self) -> dict[str, Any]:
        """Ground truth for tests and post-hoc analysis; never shown to the learner."""

        return {
            "schema_version": SCHEMA_VERSION,
            "config": self.config.to_dict(),
            "tick": self.tick,
            "offload_enabled": self.offload_enabled,
            "flow_count": len(self.flows),
            "flows": [entry.to_dict() for _, entry in sorted(self.flows.items(), key=lambda item: item[0])],
            "events": list(self.events),
            "reset_count": self.reset_count,
        }


class NoisyObserver:
    """Wrap a DUT and hide every ``unknown_every``-th packet observation.

    The hidden observation becomes ``Outcome.UNKNOWN``. This is an epistemic limitation, not a
    negative outcome. The wrapper is deterministic given its seed; the current implementation uses
    a stable counter rather than a random draw so runs are exactly reproducible.
    """

    def __init__(self, dut: SyntheticDut, unknown_every: int = 4, seed: int = 0) -> None:
        if unknown_every < 1:
            raise ValueError("unknown_every must be at least 1")
        self.dut = dut
        self.unknown_every = unknown_every
        self.seed = seed
        self.packet_counter = self.seed % self.unknown_every
        self.unknown_count = 0

    @property
    def config(self) -> SyntheticDutConfig:
        return self.dut.config

    def reset(self) -> None:
        self.dut.reset()
        self.packet_counter = self.seed % self.unknown_every
        self.unknown_count = 0

    def execute(self, stimulus: Stimulus) -> Observation:
        observation = self.dut.execute(stimulus)
        if isinstance(stimulus, SendPacket):
            self.packet_counter += 1
            if self.packet_counter % self.unknown_every == 0:
                self.unknown_count += 1
                return Observation(
                    outcome=Outcome.UNKNOWN,
                    egress_port=None,
                    latency_bucket=LatencyBucket.UNKNOWN,
                    note="observer_hidden",
                    path_class_source="unknown",
                    observer_id="noisy-observer",
                    uncertainty="hidden_observation",
                )
        return observation

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def oracle_snapshot(self) -> dict[str, Any]:
        snapshot = self.dut.oracle_snapshot()
        snapshot["noisy_observer"] = {
            "unknown_every": self.unknown_every,
            "seed": self.seed,
            "packet_counter": self.packet_counter,
            "unknown_count": self.unknown_count,
        }
        return snapshot
