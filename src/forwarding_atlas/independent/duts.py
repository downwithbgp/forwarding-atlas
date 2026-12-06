"""Independently authored synthetic devices for Phase II-A.

These classes are a second implementation family. They do **not** import the learner's synthetic
DUT or inference modules. They share only the externally defined packet/stimulus/observation types.
"""

from __future__ import annotations

import random
from typing import Any

from ..core import (
    AdvanceTime,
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


class _BaseDut:
    name = "independent-dut"

    def __init__(self) -> None:
        self.tick = 0
        self.offload_enabled = True
        self._reset_state()

    def reset(self) -> None:
        self.tick = 0
        self.offload_enabled = True
        self._reset_state()

    def _reset_state(self) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            return self._send(stimulus.packet)
        if isinstance(stimulus, AdvanceTime):
            self.tick += stimulus.ticks
            self._on_tick()
            return self._no_output()
        if isinstance(stimulus, SetOffload):
            changed = stimulus.enabled != self.offload_enabled
            self.offload_enabled = stimulus.enabled
            if changed:
                self._on_offload_change()
            return self._no_output()
        if isinstance(stimulus, FlushFlows):
            self._flush()
            return self._no_output()
        raise TypeError(f"unsupported stimulus: {type(stimulus)!r}")

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def _no_output(self) -> Observation:
        return Observation(
            outcome=Outcome.NO_OUTPUT,
            latency_bucket=LatencyBucket.NONE,
            path_class_source="unknown",
            observer_id="independent-dut",
        )

    def _software(self, packet: Packet, uncertainty: str = "deterministic") -> Observation:
        return Observation(
            outcome=Outcome.FORWARDED_SOFTWARE,
            egress_port=packet.egress_port,
            latency_bucket=LatencyBucket.HIGH,
            path_class_source="oracle",
            observer_id="independent-dut",
            uncertainty=uncertainty,
        )

    def _hardware(self, packet: Packet, uncertainty: str = "deterministic") -> Observation:
        return Observation(
            outcome=Outcome.FORWARDED_HARDWARE,
            egress_port=packet.egress_port,
            latency_bucket=LatencyBucket.LOW,
            path_class_source="oracle",
            observer_id="independent-dut",
            uncertainty=uncertainty,
        )

    def _drop(self, uncertainty: str = "deterministic") -> Observation:
        return Observation(
            outcome=Outcome.DROPPED,
            latency_bucket=LatencyBucket.NONE,
            path_class_source="oracle",
            observer_id="independent-dut",
            uncertainty=uncertainty,
        )

    def _send(self, packet: Packet) -> Observation:  # pragma: no cover - overridden
        raise NotImplementedError

    def _on_tick(self) -> None:
        pass

    def _on_offload_change(self) -> None:
        pass

    def _flush(self) -> None:
        pass

    def ground_truth(self) -> dict:  # pragma: no cover - overridden
        raise NotImplementedError


def _standard_eligible(packet: Packet) -> bool:
    """An independent, explicitly written eligibility rule.

    This is not imported from the learner; it is the independent implementation's own predicate.
    """

    return (
        packet.frame_len <= 1518
        and packet.protocol in (Protocol.UDP, Protocol.TCP)
        and not packet.fragmented
        and not packet.extension_headers
        and not packet.srv6
        and not packet.vxlan
    )


class _StandardFlowDut(_BaseDut):
    """A small linear flow table with software fallback.

    Subclasses change capacity, timers, eligibility, eviction or the send path. The representation is
    a list, deliberately different from the learner's hash-bucket model.
    """

    capacity = 4
    idle_timeout = 4
    warmup_packets = 1

    def _reset_state(self) -> None:
        self.flows: list[dict[str, Any]] = []

    def _eligible(self, packet: Packet) -> bool:
        return _standard_eligible(packet)

    def _entry_for(self, packet: Packet) -> dict[str, Any] | None:
        key = packet.flow_key()
        return next((entry for entry in self.flows if entry["key"] == key), None)

    def _expire(self) -> None:
        self.flows = [entry for entry in self.flows if self.tick - entry["last_seen"] < self.idle_timeout]

    def _evict_if_needed(self) -> bool:
        """Return True if a slot was made available; software fallback by default."""

        return len(self.flows) < self.capacity

    def _install(self, packet: Packet) -> None:
        self.flows.append(
            {
                "key": packet.flow_key(),
                "created": self.tick,
                "last_seen": self.tick,
                "packets": 1,
            }
        )

    def _send(self, packet: Packet) -> Observation:
        self._expire()
        entry = self._entry_for(packet)
        if entry is not None:
            entry["last_seen"] = self.tick
            entry["packets"] += 1
            if self.offload_enabled and self._eligible(packet) and entry["packets"] > self.warmup_packets:
                return self._hardware(packet)
            return self._software(packet)

        if not self.offload_enabled or not self._eligible(packet):
            return self._software(packet)
        if not self._evict_if_needed():
            return self._software(packet)
        self._install(packet)
        return self._software(packet)

    def _on_tick(self) -> None:
        self._expire()

    def _on_offload_change(self) -> None:
        self.flows.clear()

    def _flush(self) -> None:
        self.flows.clear()

    def ground_truth(self) -> dict:
        return {
            "implementation": type(self).__name__,
            "capacity": self.capacity,
            "idle_timeout": self.idle_timeout,
            "warmup_packets": self.warmup_packets,
            "representation": "linear list",
        }


class LinearInClassDut(_StandardFlowDut):
    """A linear-table implementation whose external behaviour is in the core learner class."""

    name = "linear-in-class"

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "standard IPv6 UDP/TCP eligibility; capacity 4; idle 4; warmup 1; software fallback",
        }


class TrafficClassGateOnlyDut(_StandardFlowDut):
    """Identical to :class:`LinearInClassDut` except that packets above a traffic-class gate are
    ineligible.

    This is a controlled probe for pool coverage. Everything the learner's class can express is
    unchanged, so if the stimulus pool never varies ``traffic_class`` this device is observationally
    identical to an in-class DUT and must not be detected. If the pool adds that dimension it must
    be refuted. Any other verdict would be a learner error.
    """

    name = "traffic-class-gate-only"
    traffic_class_gate = 32

    def _eligible(self, packet: Packet) -> bool:
        return _standard_eligible(packet) and packet.traffic_class <= self.traffic_class_gate

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": ("in-class table geometry with one extra eligibility dimension: traffic_class <= 32"),
        }


class UnseenPredicateDut(_StandardFlowDut):
    """A predicate outside the learner's class: ICMPv6, fragmentation, 1300-byte limit, capacity 3."""

    name = "unseen-predicate"
    capacity = 3
    idle_timeout = 3

    def _eligible(self, packet: Packet) -> bool:
        return (
            packet.frame_len <= 1300
            and packet.protocol in (Protocol.UDP, Protocol.ICMPV6)
            and not packet.extension_headers
            and not packet.vlan_tags
            and not packet.srv6
            and not packet.vxlan
        )

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "ICMPv6 allowed, fragmentation allowed, VLAN rejected, max frame 1300, capacity 3, idle 3",
        }


class PayloadDependentDut(_StandardFlowDut):
    name = "payload-dependent"

    def _eligible(self, packet: Packet) -> bool:
        return _standard_eligible(packet) and packet.payload_tag != "blocked"

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "standard eligibility plus payload_tag=blocked is ineligible",
        }


class HistoryDependentDut(_StandardFlowDut):
    """Acceleration requires the same flow to be the immediately preceding packet."""

    name = "history-dependent"

    def _reset_state(self) -> None:
        self.flows = []
        self.sequence = 0

    def _send(self, packet: Packet) -> Observation:
        self.sequence += 1
        self._expire()
        entry = self._entry_for(packet)
        if entry is not None:
            consecutive = entry["last_seq"] == self.sequence - 1
            entry["last_seen"] = self.tick
            entry["last_seq"] = self.sequence
            entry["packets"] += 1
            if self.offload_enabled and self._eligible(packet) and consecutive:
                return self._hardware(packet)
            return self._software(packet)

        if not self.offload_enabled or not self._eligible(packet):
            return self._software(packet)
        if len(self.flows) >= self.capacity:
            return self._software(packet)
        self.flows.append(
            {
                "key": packet.flow_key(),
                "created": self.tick,
                "last_seen": self.tick,
                "last_seq": self.sequence,
                "packets": 1,
            }
        )
        return self._software(packet)

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": (
                "eligible flow is accelerated only when its previous packet was the immediately preceding packet"
            ),
        }


class AsymmetricBidirectionalDut(_StandardFlowDut):
    """Acceleration requires both directions to have been seen before the current packet."""

    name = "asymmetric-bidirectional"

    def _reset_state(self) -> None:
        self.flows = []

    def _send(self, packet: Packet) -> Observation:
        self._expire()
        entry = self._entry_for(packet)
        if entry is not None:
            both_before = entry["seen_forward"] and entry["seen_reverse"]
            entry["last_seen"] = self.tick
            entry["packets"] += 1
            if packet.direction.value == "forward":
                entry["seen_forward"] = True
            else:
                entry["seen_reverse"] = True
            if self.offload_enabled and self._eligible(packet) and both_before:
                return self._hardware(packet)
            return self._software(packet)

        if not self.offload_enabled or not self._eligible(packet):
            return self._software(packet)
        if len(self.flows) >= self.capacity:
            return self._software(packet)
        self.flows.append(
            {
                "key": packet.flow_key(),
                "created": self.tick,
                "last_seen": self.tick,
                "packets": 1,
                "seen_forward": packet.direction.value == "forward",
                "seen_reverse": packet.direction.value == "reverse",
            }
        )
        return self._software(packet)

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "acceleration only after both forward and reverse directions have been observed",
        }


class MultiTimerDut(_StandardFlowDut):
    """Idle timeout 3 plus absolute lifetime 5."""

    name = "multi-timer"
    idle_timeout = 3

    def _expire(self) -> None:
        self.flows = [
            entry
            for entry in self.flows
            if self.tick - entry["last_seen"] < self.idle_timeout and self.tick - entry["created"] < 5
        ]

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "idle timeout 3 and absolute lifetime 5",
        }


class NonLruEvictionDut(_StandardFlowDut):
    """Capacity 2; when full, evict the most recently used entry."""

    name = "non-lru-eviction"
    capacity = 2

    def _evict_if_needed(self) -> bool:
        if len(self.flows) < self.capacity:
            return True
        victim = max(self.flows, key=lambda entry: entry["last_seen"])
        self.flows.remove(victim)
        return True

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "capacity 2, most-recently-used eviction",
        }


class HiddenContentionDut(_BaseDut):
    """A destination table (2 entries) and a flow table (2 entries) contend."""

    name = "hidden-contention"

    def _reset_state(self) -> None:
        self.destinations: list[str] = []
        self.flows: list[dict[str, Any]] = []

    def _eligible(self, packet: Packet) -> bool:
        return _standard_eligible(packet)

    def _expire(self) -> None:
        self.flows = [entry for entry in self.flows if self.tick - entry["last_seen"] < 4]

    def _send(self, packet: Packet) -> Observation:
        self._expire()
        key = packet.flow_key()
        entry = next((item for item in self.flows if item["key"] == key), None)
        if entry is not None:
            entry["last_seen"] = self.tick
            entry["packets"] += 1
            if self.offload_enabled and self._eligible(packet) and entry["packets"] > 1:
                return self._hardware(packet)
            return self._software(packet)

        if not self.offload_enabled or not self._eligible(packet):
            return self._software(packet)
        if packet.dst_addr not in self.destinations:
            if len(self.destinations) >= 2:
                return self._software(packet)
            self.destinations.append(packet.dst_addr)
        if len(self.flows) >= 4:
            return self._software(packet)
        self.flows.append({"key": key, "created": self.tick, "last_seen": self.tick, "packets": 1})
        return self._software(packet)

    def _on_tick(self) -> None:
        self._expire()

    def _on_offload_change(self) -> None:
        self.flows.clear()

    def _flush(self) -> None:
        self.flows.clear()

    def ground_truth(self) -> dict:
        return {
            "implementation": type(self).__name__,
            "description": "destination table capacity 2 and flow table capacity 4 compete",
        }


class MultiTableDut(_BaseDut):
    """A learned destination entry creates an L2 shortcut that bypasses L3 eligibility."""

    name = "multi-table"

    def _reset_state(self) -> None:
        self.destinations: set[str] = set()
        self.flows: list[dict[str, Any]] = []

    def _eligible(self, packet: Packet) -> bool:
        return _standard_eligible(packet)

    def _expire(self) -> None:
        self.flows = [entry for entry in self.flows if self.tick - entry["last_seen"] < 4]

    def _send(self, packet: Packet) -> Observation:
        self._expire()
        l2_hit = packet.dst_addr in self.destinations
        self.destinations.add(packet.dst_addr)
        key = packet.flow_key()
        entry = next((item for item in self.flows if item["key"] == key), None)
        if entry is not None:
            entry["last_seen"] = self.tick
            entry["packets"] += 1
            if self.offload_enabled and l2_hit:
                return self._hardware(packet)
            if self.offload_enabled and self._eligible(packet) and entry["packets"] > 1:
                return self._hardware(packet)
            return self._software(packet)

        if not self.offload_enabled:
            return self._software(packet)
        if not l2_hit and not self._eligible(packet):
            return self._software(packet)
        if len(self.flows) >= 4:
            return self._software(packet)
        self.flows.append({"key": key, "created": self.tick, "last_seen": self.tick, "packets": 1})
        return self._software(packet)

    def _on_tick(self) -> None:
        self._expire()

    def _on_offload_change(self) -> None:
        self.flows.clear()

    def _flush(self) -> None:
        self.flows.clear()

    def ground_truth(self) -> dict:
        return {
            "implementation": type(self).__name__,
            "description": "destination-level L2 shortcut bypasses L3 eligibility after first packet",
        }


class NondeterministicDut(_BaseDut):
    """A seeded nondeterministic accelerated/software choice on established flows."""

    name = "nondeterministic"

    def __init__(self, seed: int = 0) -> None:
        self.seed = seed
        super().__init__()

    def reset(self) -> None:
        # Deliberately do not reset the RNG: repeated queries can produce different outcomes.
        self.tick = 0
        self.offload_enabled = True
        self.flows.clear()

    def _reset_state(self) -> None:
        self.flows: list[dict[str, Any]] = []
        self.rng = random.Random(self.seed)

    def _eligible(self, packet: Packet) -> bool:
        return _standard_eligible(packet)

    def _expire(self) -> None:
        self.flows = [entry for entry in self.flows if self.tick - entry["last_seen"] < 4]

    def _send(self, packet: Packet) -> Observation:
        self._expire()
        key = packet.flow_key()
        entry = next((item for item in self.flows if item["key"] == key), None)
        if entry is not None:
            entry["last_seen"] = self.tick
            entry["packets"] += 1
            if self.offload_enabled and self._eligible(packet) and entry["packets"] > 1 and self.rng.random() < 0.75:
                return self._hardware(packet, uncertainty="nondeterministic")
            return self._software(packet, uncertainty="nondeterministic")

        if not self.offload_enabled or not self._eligible(packet):
            return self._software(packet)
        if len(self.flows) >= 4:
            return self._software(packet)
        self.flows.append({"key": key, "created": self.tick, "last_seen": self.tick, "packets": 1})
        return self._software(packet)

    def _on_tick(self) -> None:
        self._expire()

    def _on_offload_change(self) -> None:
        self.flows.clear()

    def _flush(self) -> None:
        self.flows.clear()

    def ground_truth(self) -> dict:
        return {
            "implementation": type(self).__name__,
            "description": "established eligible flows choose hardware with probability 0.75",
            "seed": self.seed,
        }


# ---------------------------------------------------------------------------
# Identifiability pairs


class EquivalentLinearDut(_StandardFlowDut):
    """Pair 1A: capacity 2, software fallback, linear list."""

    name = "equiv-linear"
    capacity = 2

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "capacity 2, software fallback, linear list storage",
        }


class EquivalentMappedDut(_StandardFlowDut):
    """Pair 1B: same external behaviour, dict-plus-order storage."""

    name = "equiv-mapped"
    capacity = 2

    def _reset_state(self) -> None:
        self._order: list[tuple[Any, ...]] = []
        self._flows: dict[tuple[Any, ...], dict[str, Any]] = {}

    @property
    def flows(self) -> list[dict[str, Any]]:  # type: ignore[override]
        return [self._flows[key] for key in self._order if key in self._flows]

    @flows.setter
    def flows(self, value: list[dict[str, Any]]) -> None:
        self._order = [entry["key"] for entry in value]
        self._flows = {entry["key"]: entry for entry in value}

    def _entry_for(self, packet: Packet) -> dict[str, Any] | None:
        return self._flows.get(packet.flow_key())

    def _install(self, packet: Packet) -> None:
        key = packet.flow_key()
        self._flows[key] = {
            "key": key,
            "created": self.tick,
            "last_seen": self.tick,
            "packets": 1,
        }
        self._order.append(key)

    def _on_offload_change(self) -> None:
        self._flush()

    def _flush(self) -> None:
        self._order.clear()
        self._flows.clear()

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "capacity 2, software fallback, dict-plus-order storage",
        }


class NoAbsoluteTimerDut(_StandardFlowDut):
    """Pair 2A: idle timeout 3, no absolute lifetime."""

    name = "equiv-no-absolute"
    capacity = 4
    idle_timeout = 3

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "capacity 4, idle timeout 3, no absolute lifetime",
        }


class AbsoluteTimerDut(_StandardFlowDut):
    """Pair 2B: idle timeout 3 plus absolute lifetime 5."""

    name = "equiv-absolute"
    capacity = 4
    idle_timeout = 3

    def _expire(self) -> None:
        self.flows = [
            entry
            for entry in self.flows
            if self.tick - entry["last_seen"] < self.idle_timeout and self.tick - entry["created"] < 5
        ]

    def ground_truth(self) -> dict:
        return {
            **super().ground_truth(),
            "description": "capacity 4, idle timeout 3, absolute lifetime 5",
        }
