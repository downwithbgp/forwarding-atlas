"""Device pairs whose internal implementations differ while their externally observable behaviour
does not — or does not within a declared experimental budget.

Each pair is a controlled experiment about identifiability:

* ``countdown-vs-timestamp`` differs in *how* time is represented (a per-entry countdown that is
  decremented eagerly, versus an absolute last-seen tick compared lazily against a clock). No
  permitted external intervention should separate them, however long the experiment runs.
* ``idle-vs-absolute-timer`` differs in *which timers exist*. They are equivalent under a bounded
  interface and separable once longer interventions are permitted, which shows that every
  equivalence claim here is relative to an experimental budget.

Nothing in this module imports the learner or the Phase II-A devices. The devices share only the
externally defined stimulus and observation types.
"""

from __future__ import annotations

from collections.abc import Callable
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
    Protocol,
    SendPacket,
    SetOffload,
    Stimulus,
    StimulusSequence,
)
from .interface import ExperimentalInterface

OBSERVER_ID = "identifiability-dut"
FLOW_KEY = tuple[Any, ...]


def _eligible(packet: Packet) -> bool:
    """The shared eligibility policy. Identical in both devices of a pair, so it cannot account for a
    difference between them."""

    return (
        packet.frame_len <= 1518
        and packet.protocol in (Protocol.UDP, Protocol.TCP)
        and not packet.fragmented
        and not packet.extension_headers
        and not packet.srv6
        and not packet.vxlan
    )


def _hardware(packet: Packet) -> Observation:
    return Observation(
        outcome=Outcome.FORWARDED_HARDWARE,
        egress_port=packet.egress_port,
        latency_bucket=LatencyBucket.LOW,
        path_class_source="oracle",
        observer_id=OBSERVER_ID,
    )


def _software(packet: Packet) -> Observation:
    return Observation(
        outcome=Outcome.FORWARDED_SOFTWARE,
        egress_port=packet.egress_port,
        latency_bucket=LatencyBucket.HIGH,
        path_class_source="oracle",
        observer_id=OBSERVER_ID,
    )


def _no_output() -> Observation:
    return Observation(
        outcome=Outcome.NO_OUTPUT,
        latency_bucket=LatencyBucket.NONE,
        path_class_source="oracle",
        observer_id=OBSERVER_ID,
    )


class CountdownExpiryDut:
    """Idle expiry from an eagerly decremented per-entry countdown.

    **Hidden state:** ``{flow key -> remaining ticks}`` and an offload flag. There is no clock at all.
    A flow's remaining lifetime is carried inside its own entry and is decremented by ``AdvanceTime``,
    so entries expire *during* the advance and the table is empty of stale entries between stimuli.
    """

    name = "countdown-expiry"
    capacity = 4
    idle_ticks = 3

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._remaining: dict[FLOW_KEY, int] = {}
        self._offload_enabled = True

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            return self._send(stimulus.packet)
        if isinstance(stimulus, AdvanceTime):
            self._remaining = {
                key: remaining - stimulus.ticks
                for key, remaining in self._remaining.items()
                if remaining - stimulus.ticks > 0
            }
            return _no_output()
        if isinstance(stimulus, SetOffload):
            self._offload_enabled = stimulus.enabled
            return _no_output()
        if isinstance(stimulus, FlushFlows):
            self._remaining.clear()
            return _no_output()
        raise TypeError(f"unsupported stimulus: {type(stimulus).__name__}")

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def _send(self, packet: Packet) -> Observation:
        if not self._offload_enabled or not _eligible(packet):
            return _software(packet)
        key = packet.flow_key()
        if key in self._remaining:
            self._remaining[key] = self.idle_ticks
            return _hardware(packet)
        if len(self._remaining) >= self.capacity:
            return _software(packet)
        self._remaining[key] = self.idle_ticks
        return _software(packet)

    def implementation(self) -> dict[str, Any]:
        return {
            "implementation": type(self).__name__,
            "hidden_state": "{flow key -> remaining ticks}, plus an offload flag; no clock",
            "expiry": "eager: AdvanceTime decrements every entry and drops those reaching zero",
            "capacity": self.capacity,
            "idle_ticks": self.idle_ticks,
        }


class TimestampExpiryDut:
    """Idle expiry from an absolute last-seen tick compared lazily against a clock.

    **Hidden state:** ``{flow key -> last-seen tick}`` *plus* a global clock. Expiry is computed when
    a packet arrives, never while time advances, so stale entries remain in the table between
    stimuli and are only purged on demand.
    """

    name = "timestamp-expiry"
    capacity = 4
    idle_ticks = 3

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._last_seen: dict[FLOW_KEY, int] = {}
        self._tick = 0
        self._offload_enabled = True

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            return self._send(stimulus.packet)
        if isinstance(stimulus, AdvanceTime):
            self._tick += stimulus.ticks
            return _no_output()
        if isinstance(stimulus, SetOffload):
            self._offload_enabled = stimulus.enabled
            return _no_output()
        if isinstance(stimulus, FlushFlows):
            self._last_seen.clear()
            return _no_output()
        raise TypeError(f"unsupported stimulus: {type(stimulus).__name__}")

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def _purge(self) -> None:
        self._last_seen = {key: seen for key, seen in self._last_seen.items() if self._tick - seen < self.idle_ticks}

    def _send(self, packet: Packet) -> Observation:
        self._purge()
        if not self._offload_enabled or not _eligible(packet):
            return _software(packet)
        key = packet.flow_key()
        if key in self._last_seen:
            self._last_seen[key] = self._tick
            return _hardware(packet)
        if len(self._last_seen) >= self.capacity:
            return _software(packet)
        self._last_seen[key] = self._tick
        return _software(packet)

    def implementation(self) -> dict[str, Any]:
        return {
            "implementation": type(self).__name__,
            "hidden_state": "{flow key -> last-seen tick}, plus a global clock",
            "expiry": "lazy: a packet purges entries whose last-seen tick is at least idle_ticks old",
            "capacity": self.capacity,
            "idle_ticks": self.idle_ticks,
        }


class IdleOnlyDut:
    """Idle expiry (3 ticks) and no other timer.

    **Hidden state:** ``{flow key -> last-seen tick}``, a clock, and an offload flag.
    """

    name = "idle-only"
    capacity = 4
    idle_ticks = 3

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._last_seen: dict[FLOW_KEY, int] = {}
        self._tick = 0
        self._offload_enabled = True

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            return self._send(stimulus.packet)
        if isinstance(stimulus, AdvanceTime):
            self._tick += stimulus.ticks
            return _no_output()
        if isinstance(stimulus, SetOffload):
            self._offload_enabled = stimulus.enabled
            return _no_output()
        if isinstance(stimulus, FlushFlows):
            self._last_seen.clear()
            return _no_output()
        raise TypeError(f"unsupported stimulus: {type(stimulus).__name__}")

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def _send(self, packet: Packet) -> Observation:
        self._last_seen = {key: seen for key, seen in self._last_seen.items() if self._tick - seen < self.idle_ticks}
        if not self._offload_enabled or not _eligible(packet):
            return _software(packet)
        key = packet.flow_key()
        if key in self._last_seen:
            self._last_seen[key] = self._tick
            return _hardware(packet)
        if len(self._last_seen) >= self.capacity:
            return _software(packet)
        self._last_seen[key] = self._tick
        return _software(packet)

    def implementation(self) -> dict[str, Any]:
        return {
            "implementation": type(self).__name__,
            "hidden_state": "{flow key -> last-seen tick}, a clock, an offload flag",
            "timers": "idle expiry only (3 ticks)",
            "capacity": self.capacity,
        }


class AbsoluteLifetimeDut:
    """Idle expiry (3 ticks) plus an absolute 6-tick lifetime that activity cannot postpone.

    **Hidden state:** ``{flow key -> (created tick, last-seen tick)}``, a clock and an offload flag.
    A continuously active flow therefore loses its entry 6 ticks after it was installed, no matter how
    recently it sent.
    """

    name = "idle-plus-absolute"
    capacity = 4
    idle_ticks = 3
    absolute_lifetime_ticks = 6

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._created: dict[FLOW_KEY, int] = {}
        self._last_seen: dict[FLOW_KEY, int] = {}
        self._tick = 0
        self._offload_enabled = True

    def execute(self, stimulus: Stimulus) -> Observation:
        if isinstance(stimulus, SendPacket):
            return self._send(stimulus.packet)
        if isinstance(stimulus, AdvanceTime):
            self._tick += stimulus.ticks
            return _no_output()
        if isinstance(stimulus, SetOffload):
            self._offload_enabled = stimulus.enabled
            return _no_output()
        if isinstance(stimulus, FlushFlows):
            self._created.clear()
            self._last_seen.clear()
            return _no_output()
        raise TypeError(f"unsupported stimulus: {type(stimulus).__name__}")

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        return tuple(self.execute(stimulus) for stimulus in stimuli)

    def _purge(self) -> None:
        stale = [
            key
            for key, seen in self._last_seen.items()
            if self._tick - seen >= self.idle_ticks or self._tick - self._created[key] >= self.absolute_lifetime_ticks
        ]
        for key in stale:
            del self._last_seen[key]
            del self._created[key]

    def _send(self, packet: Packet) -> Observation:
        self._purge()
        if not self._offload_enabled or not _eligible(packet):
            return _software(packet)
        key = packet.flow_key()
        if key in self._last_seen:
            self._last_seen[key] = self._tick
            return _hardware(packet)
        if len(self._last_seen) >= self.capacity:
            return _software(packet)
        self._created[key] = self._tick
        self._last_seen[key] = self._tick
        return _software(packet)

    def implementation(self) -> dict[str, Any]:
        return {
            "implementation": type(self).__name__,
            "hidden_state": "{flow key -> (created tick, last-seen tick)}, a clock, an offload flag",
            "timers": "idle expiry (3 ticks) plus an absolute lifetime (6 ticks)",
            "capacity": self.capacity,
        }


# ---------------------------------------------------------------------------
# Declared experimental interfaces and the pair registry


def _flow(index: int, **overrides: Any) -> Packet:
    values: dict[str, Any] = {
        "src_addr": f"2001:db8:610::{index}",
        "dst_addr": f"2001:db8:620::{index}",
        "src_port": 41000 + index,
        "dst_port": 42000 + index,
        "frame_len": 256,
    }
    values.update(overrides)
    return Packet(**values)


FLOW_A = _flow(1)
FLOW_B = _flow(2)
FLOW_C = _flow(3)

BASE_ALPHABET: tuple[Stimulus, ...] = (
    SendPacket(FLOW_A),
    SendPacket(FLOW_B),
    AdvanceTime(1),
    AdvanceTime(2),
    SetOffload(False),
)

FULL_ALPHABET: tuple[Stimulus, ...] = BASE_ALPHABET + (
    SendPacket(FLOW_C),
    AdvanceTime(4),
    SetOffload(True),
    FlushFlows(),
)

TIMER_ALPHABET: tuple[Stimulus, ...] = (
    SendPacket(FLOW_A),
    AdvanceTime(1),
    AdvanceTime(2),
)


@dataclass(frozen=True)
class IdentifiabilityPair:
    """Two devices and the interface under which their distinguishability is claimed.

    ``defined_interface`` is where the equivalence is asserted. ``extended_interface`` is an attempt
    to break it: if it succeeds, the equivalence was bounded by the experiment, not by the devices.

    ``equivalence_argument`` is required whenever no separating intervention exists, because a finite
    search can only ever corroborate an equivalence, never establish one. The argument must show why
    *no* intervention could separate the pair; :func:`~.evaluation.run_pair` refuses to report an
    equivalence without it.
    """

    id: str
    description: str
    internal_difference: str
    factory_a: Callable[[], Any]
    factory_b: Callable[[], Any]
    defined_interface: ExperimentalInterface
    extended_interface: ExperimentalInterface | None = None
    implication: str = ""
    equivalence_argument: str = ""


def pairs() -> tuple[IdentifiabilityPair, ...]:
    return (
        IdentifiabilityPair(
            id="countdown-vs-timestamp",
            description=(
                "The same idle-expiry policy represented two ways: an eagerly decremented per-entry "
                "countdown versus an absolute last-seen tick compared lazily against a clock"
            ),
            internal_difference=(
                "different hidden state (relative countdown vs absolute timestamp plus a clock) and "
                "different update timing (expiry during AdvanceTime vs expiry on packet arrival)"
            ),
            factory_a=CountdownExpiryDut,
            factory_b=TimestampExpiryDut,
            defined_interface=ExperimentalInterface(
                name="bounded",
                alphabet=BASE_ALPHABET,
                max_sequence_length=4,
                description="single and paired flows, short time steps, one offload transition",
            ),
            extended_interface=ExperimentalInterface(
                name="extended",
                alphabet=FULL_ALPHABET,
                max_sequence_length=5,
                description=("three flows, larger time steps, both offload directions and an explicit flush"),
            ),
            implication=(
                "if this pair stays indistinguishable, the internal representation of time is not "
                "architecturally identifiable from external observations, and a model that reports "
                "either representation is equally supported by the evidence"
            ),
            equivalence_argument=(
                "Map each device state to the other. Both keep a set of live flows and an offload flag. "
                "An entry installed at tick c with countdown r corresponds to one with last_seen = c "
                "and r = idle_ticks - (now - c). AdvanceTime(n) subtracts n from r and ticks the clock "
                "by n, which preserves the relation exactly; an entry is dropped by the countdown when "
                "r <= 0 and by the timestamp device when now - last_seen >= idle_ticks, which is the "
                "same condition under the mapping. A packet that finds a live entry resets r to "
                "idle_ticks on one device and last_seen to now on the other, preserving the relation. "
                "The only remaining difference is when stale entries are physically removed, and no "
                "stimulus observes table contents, so no intervention can separate the pair. The "
                "finite search corroborates this up to length 5 over the extended alphabet."
            ),
        ),
        IdentifiabilityPair(
            id="idle-vs-absolute-timer",
            description=(
                "Idle expiry alone versus idle expiry plus an absolute lifetime that activity cannot postpone"
            ),
            internal_difference=(
                "one device stores a last-seen tick only; the other also stores a created tick and "
                "expires continuously active flows on a second timer"
            ),
            factory_a=IdleOnlyDut,
            factory_b=AbsoluteLifetimeDut,
            defined_interface=ExperimentalInterface(
                name="bounded",
                alphabet=TIMER_ALPHABET,
                max_sequence_length=6,
                description="one flow, time steps of 1 and 2 ticks, no flush and no offload control",
            ),
            extended_interface=ExperimentalInterface(
                name="extended",
                alphabet=TIMER_ALPHABET,
                max_sequence_length=8,
                description="the same alphabet with longer interventions permitted",
            ),
            implication=(
                "an equivalence that disappears when the experiment is extended is a statement "
                "about the experimental budget, not about the devices; bounded equivalence must "
                "never be reported as identity"
            ),
        ),
    )
