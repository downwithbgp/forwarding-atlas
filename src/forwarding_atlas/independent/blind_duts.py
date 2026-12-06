"""Independently authored synthetic devices for the blind evaluation set.

Every device here implements the :class:`forwarding_atlas.independent.interface.IndependentDut`
protocol and shares nothing with the learner except the external stimulus and observation types in
:mod:`forwarding_atlas.core`. Each class below is a small state machine over a per-flow table, but
they differ deliberately: the eligibility rule, the warm-up rule, the eviction rule and the set of
timers that can invalidate an entry are all distinct, so a single naive single-table flow cache
cannot reproduce all four.

Observations are deliberately sparse: the ``observer_id`` is the constant ``"blind-dut"`` for every
device and ``note``/``uncertainty`` stay empty, so nothing about a device's parameters leaks into
what a learner sees. The richer description lives in :meth:`ground_truth`, which is only meant to be
read after an episode has been evaluated.

Devices are drop-free: an unaccelerated packet is still forwarded, just in software.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..core import (
    AdvanceTime,
    FlushFlows,
    LatencyBucket,
    Observation,
    ObservationSequence,
    Outcome,
    Packet,
    SendPacket,
    SetOffload,
    Stimulus,
    StimulusSequence,
)

__all__ = [
    "AbsoluteDecayDut",
    "LenientWarmupDut",
    "PortParityDut",
    "TrafficClassGatedDut",
]

OBSERVER_ID = "blind-dut"
PATH_CLASS_SOURCE = "oracle"

FlowKey = tuple[Any, ...]


@dataclass(slots=True)
class _FlowEntry:
    """One live table entry.

    ``packet_count`` counts the packets that have reached this entry, including the packet that is
    being processed right now. ``insert_order`` is a monotonically increasing stamp used to break
    ties between entries with otherwise identical rank.
    """

    created_tick: int
    last_seen_tick: int
    packet_count: int
    insert_order: int


class _BlindDut:
    """Shared plumbing: clock, offload flag, flow table and stimulus dispatch.

    Subclasses customise behaviour through four hooks:

    * ``capacity`` / ``idle_expiry_ticks`` / ``absolute_lifetime_ticks`` -- table geometry.
    * :meth:`_is_eligible` -- may this packet's flow ever use the fast path?
    * :meth:`_accelerates` -- does this live entry serve the current packet in hardware?
    * :meth:`_select_victim` -- which entry is evicted when the table is full?

    Timing convention: an entry is gone as soon as ``now - last_seen_tick >= idle_expiry_ticks``
    (and, if configured, as soon as ``now - created_tick >= absolute_lifetime_ticks``). Expiry is
    evaluated lazily at the next packet, which is observationally identical to eager expiry because
    the clock only moves on ``AdvanceTime`` and no observation is emitted for time passing.
    """

    name: str = "blind-dut"
    capacity: int = 4
    idle_expiry_ticks: int = 4
    absolute_lifetime_ticks: int | None = None

    _tick: int
    _offload_enabled: bool
    _entries: dict[FlowKey, _FlowEntry]
    _insert_counter: int

    def __init__(self) -> None:
        self.reset()

    # -- protocol surface -------------------------------------------------

    def reset(self) -> None:
        """Restore a pristine state: clock at zero, empty table, offload enabled."""

        self._tick = 0
        self._offload_enabled = True
        self._entries = {}
        self._insert_counter = 0

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            return self._on_packet(stimulus.packet)
        if isinstance(stimulus, AdvanceTime):
            self._tick += stimulus.ticks
            return self._no_output()
        if isinstance(stimulus, SetOffload):
            self._offload_enabled = stimulus.enabled
            return self._no_output()
        if isinstance(stimulus, FlushFlows):
            self._entries.clear()
            return self._no_output()
        raise TypeError(f"unsupported stimulus: {type(stimulus).__name__}")

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def ground_truth(self) -> dict[str, Any]:
        truth: dict[str, Any] = {
            "implementation": type(self).__name__,
            "name": self.name,
            "engine": "per-flow acceleration table backed by a software forwarding path",
            "capacity_flows": self.capacity,
            "idle_expiry_ticks": self.idle_expiry_ticks,
            "idle_expiry_semantics": "entry dies once (now - last_seen) >= idle_expiry_ticks",
            "absolute_lifetime_ticks": self.absolute_lifetime_ticks,
            "absolute_lifetime_semantics": (
                "entry dies once (now - created_tick) >= absolute_lifetime_ticks, no matter how busy the flow is"
                if self.absolute_lifetime_ticks is not None
                else "disabled; activity can keep an entry alive indefinitely"
            ),
            "eviction_policy": self._eviction_policy(),
            "first_packet_of_a_flow": "software forwarded; the entry is installed by that packet",
            "drops": "none; every packet is forwarded",
            "offload_default": "enabled",
            "offload_disabled_effect": (
                "every packet is software forwarded and no entry is created, refreshed or evicted; "
                "existing entries keep ageing (strictly speaking they keep accumulating idle time) "
                "until they expire lazily at the next packet once offload is re-enabled"
            ),
            "hardware_observation": "outcome=forwarded_hardware, packet egress_port, latency_bucket=low",
            "software_observation": "outcome=forwarded_software, packet egress_port, latency_bucket=high",
            "time_and_control_observations": "outcome=no_output, egress_port=None, latency_bucket=none",
        }
        truth.update(self._policy_truth())
        return truth

    # -- hooks ------------------------------------------------------------

    def _is_eligible(self, packet: Packet) -> bool:
        return True

    def _accelerates(self, entry: _FlowEntry) -> bool:
        return True

    def _select_victim(self) -> FlowKey:
        return min(self._entries, key=lambda key: (self._entries[key].last_seen_tick, self._entries[key].insert_order))

    def _eviction_policy(self) -> str:
        return "least-recently-used, ties broken by insertion order (oldest first)"

    def _policy_truth(self) -> dict[str, Any]:
        return {
            "eligibility": "all flows",
            "acceleration_rule": "entry present and alive -> hardware, otherwise software",
        }

    # -- packet path ------------------------------------------------------

    def _on_packet(self, packet: Packet) -> Observation:
        now = self._tick
        self._purge_expired(now)
        if not self._offload_enabled or not self._is_eligible(packet):
            return self._software(packet)

        key = packet.flow_key()
        entry = self._entries.get(key)
        if entry is None:
            self._install(key, now)
            return self._software(packet)

        entry.last_seen_tick = now
        entry.packet_count += 1
        if self._accelerates(entry):
            return self._hardware(packet)
        return self._software(packet)

    def _install(self, key: FlowKey, now: int) -> None:
        if len(self._entries) >= self.capacity:
            del self._entries[self._select_victim()]
        self._insert_counter += 1
        self._entries[key] = _FlowEntry(
            created_tick=now,
            last_seen_tick=now,
            packet_count=1,
            insert_order=self._insert_counter,
        )

    def _purge_expired(self, now: int) -> None:
        stale = [key for key, entry in self._entries.items() if self._entry_expired(entry, now)]
        for key in stale:
            del self._entries[key]

    def _entry_expired(self, entry: _FlowEntry, now: int) -> bool:
        if now - entry.last_seen_tick >= self.idle_expiry_ticks:
            return True
        lifetime = self.absolute_lifetime_ticks
        return lifetime is not None and now - entry.created_tick >= lifetime

    # -- observations -----------------------------------------------------

    @staticmethod
    def _hardware(packet: Packet) -> Observation:
        return Observation(
            outcome=Outcome.FORWARDED_HARDWARE,
            egress_port=packet.egress_port,
            latency_bucket=LatencyBucket.LOW,
            path_class_source=PATH_CLASS_SOURCE,
            observer_id=OBSERVER_ID,
        )

    @staticmethod
    def _software(packet: Packet) -> Observation:
        return Observation(
            outcome=Outcome.FORWARDED_SOFTWARE,
            egress_port=packet.egress_port,
            latency_bucket=LatencyBucket.HIGH,
            path_class_source=PATH_CLASS_SOURCE,
            observer_id=OBSERVER_ID,
        )

    @staticmethod
    def _no_output() -> Observation:
        return Observation(
            outcome=Outcome.NO_OUTPUT,
            latency_bucket=LatencyBucket.NONE,
            path_class_source=PATH_CLASS_SOURCE,
            observer_id=OBSERVER_ID,
        )


class TrafficClassGatedDut(_BlindDut):
    """Accelerates a flow only while the packet's traffic class stays at or below a fixed gate.

    The gate is applied per packet, not per flow: ``traffic_class`` is not part of the 5-tuple flow
    key, so two packets of the same flow may disagree about eligibility. An ineligible packet is
    forwarded in software and is otherwise inert -- it neither installs, refreshes nor evicts an
    entry.
    """

    name = "blind-traffic-class"
    capacity = 4
    idle_expiry_ticks = 4
    traffic_class_gate = 32

    def _is_eligible(self, packet: Packet) -> bool:
        return packet.traffic_class <= self.traffic_class_gate

    def _policy_truth(self) -> dict[str, Any]:
        return {
            "eligibility": f"packet.traffic_class <= {self.traffic_class_gate}",
            "eligibility_scope": (
                "per packet; traffic_class is not part of the flow key, so one flow can mix eligible "
                "and ineligible packets"
            ),
            "ineligible_packet_effect": (
                "software forwarded; creates, refreshes and evicts nothing, so it cannot extend the "
                "lifetime of an existing entry"
            ),
            "acceleration_rule": (
                "eligible packet with a live entry -> hardware; an eligible packet that has to create "
                "the entry, or whose entry expired, is software"
            ),
            "capacity_flow": "5-tuple flow key, 4 concurrent entries, LRU eviction",
        }


class LenientWarmupDut(_BlindDut):
    """Requires a short warm-up per flow and evicts the least-frequently-used entry.

    The first ``warmup_packets`` packets of a flow only build confidence; the following packets are
    accelerated. ``packet_count`` includes the current packet, so acceleration starts at
    ``packet_count > warmup_packets``. Eviction ranks by packets seen and breaks ties by insertion
    order, which makes a freshly installed entry the first victim whenever the table is full.
    """

    name = "blind-warmup-3"
    capacity = 3
    idle_expiry_ticks = 4
    warmup_packets = 3

    def _accelerates(self, entry: _FlowEntry) -> bool:
        return entry.packet_count > self.warmup_packets

    def _select_victim(self) -> FlowKey:
        return min(self._entries, key=lambda key: (self._entries[key].packet_count, self._entries[key].insert_order))

    def _eviction_policy(self) -> str:
        return "least-frequently-used by packets counted on the entry, ties broken by insertion order (oldest first)"

    def _policy_truth(self) -> dict[str, Any]:
        return {
            "eligibility": "all flows",
            "warmup_packets": self.warmup_packets,
            "acceleration_rule": (
                f"hardware from packet {self.warmup_packets + 1} of a flow onwards; packets "
                f"1..{self.warmup_packets} and any packet that re-creates an entry are software"
            ),
            "warmup_counter_reset": "idle expiry or eviction; a re-created entry starts counting again at one",
            "capacity_flow": "5-tuple flow key, 3 concurrent entries, LFU eviction",
            "note": "a full table with three busy flows will evict the least-used one, not the newest",
        }


class AbsoluteDecayDut(_BlindDut):
    """Bounds how long any entry may exist, on top of an ordinary idle timer.

    Idle expiry is shorter than on the other devices (3 ticks) and an entry additionally dies 6 ticks
    after creation even if the flow keeps sending. A continuously active flow therefore alternates
    between software and hardware forwarding as its entry is torn down and rebuilt.
    """

    name = "blind-absolute-decay"
    capacity = 4
    idle_expiry_ticks = 3
    absolute_lifetime_ticks = 6

    def _policy_truth(self) -> dict[str, Any]:
        return {
            "eligibility": "all flows",
            "acceleration_rule": (
                "hardware while the entry is younger than 6 ticks and has been touched within 3 ticks; "
                "otherwise software, and a software packet that finds no entry creates a fresh one"
            ),
            "absolute_age_effect": (
                "activity cannot save an entry: renewing last_seen does not postpone the 6-tick death, "
                "so a busy flow silently falls back to software and is re-accelerated later"
            ),
            "capacity_flow": "5-tuple flow key, 4 concurrent entries, LRU eviction",
        }


class PortParityDut(_BlindDut):
    """Accelerates only flows whose source port is even.

    Source port is part of the 5-tuple flow key, so eligibility is a per-flow property here and an
    odd-sourced flow stays on the software path forever. Ineligible packets are otherwise inert.
    """

    name = "blind-port-parity"
    capacity = 4
    idle_expiry_ticks = 4

    def _is_eligible(self, packet: Packet) -> bool:
        return packet.src_port % 2 == 0

    def _policy_truth(self) -> dict[str, Any]:
        return {
            "eligibility": "packet.src_port % 2 == 0",
            "eligibility_scope": "per flow; src_port is part of the flow key, so the verdict is stable for a flow",
            "ineligible_packet_effect": "software forwarded; creates, refreshes and evicts nothing",
            "acceleration_rule": "eligible flow with a live entry -> hardware; the first packet is always software",
            "capacity_flow": "5-tuple flow key, 4 concurrent entries, LRU eviction",
        }
