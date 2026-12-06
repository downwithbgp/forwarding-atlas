"""Independent Phase II-A cases and stimulus suites."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..core import (
    AdvanceTime,
    Direction,
    FlushFlows,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    Stimulus,
    StimulusSequence,
)
from .blind_duts import (
    AbsoluteDecayDut,
    LenientWarmupDut,
    PortParityDut,
    TrafficClassGatedDut,
)
from .duts import (
    AbsoluteTimerDut,
    AsymmetricBidirectionalDut,
    EquivalentLinearDut,
    EquivalentMappedDut,
    HiddenContentionDut,
    HistoryDependentDut,
    LinearInClassDut,
    MultiTableDut,
    MultiTimerDut,
    NoAbsoluteTimerDut,
    NondeterministicDut,
    NonLruEvictionDut,
    PayloadDependentDut,
    TrafficClassGateOnlyDut,
    UnseenPredicateDut,
)
from .interface import IndependentDut


def _packet(index: int, **overrides: object) -> Packet:
    values: dict[str, object] = {
        "src_addr": f"2001:db8:300::{index}",
        "dst_addr": f"2001:db8:400::{index}",
        "src_port": 30000 + index,
        "dst_port": 40000 + index,
        "frame_len": 256,
    }
    values.update(overrides)
    return Packet(**values)


def _seq(*items: Stimulus | Packet) -> StimulusSequence:
    return tuple(SendPacket(item) if isinstance(item, Packet) else item for item in items)


A = _packet(1)
B = _packet(2)
C = _packet(3)
D = _packet(7)
A_BLOCKED = _packet(1, payload_tag="blocked")
A_EXT = _packet(1, extension_headers=("hop_by_hop",))
EXT_NEW = _packet(13, extension_headers=("hop_by_hop",))
A_FRAG = _packet(1, fragmented=True)
A_VLAN = _packet(1, vlan_tags=(100,))
A_SRV6 = _packet(1, srv6=True)
A_VXLAN = _packet(1, vxlan=True)
A_REV = _packet(1, direction=Direction.REVERSE)
ICMP = _packet(11, protocol=Protocol.ICMPV6, src_port=0, dst_port=0)
TCP = _packet(12, protocol=Protocol.TCP)
LARGE = _packet(4, frame_len=1200)
MAX = _packet(5, frame_len=1518)
X1400 = _packet(6, frame_len=1400)


def held_out_pool() -> tuple[StimulusSequence, ...]:
    """A separate suite for behavioural validation of an identified in-class hypothesis."""

    return (
        _seq(A, A, B, B),
        _seq(A, B, B, A),
        _seq(A, A, A_BLOCKED),
        _seq(A, A_EXT),
        _seq(A, A_FRAG),
        _seq(A, A_VLAN),
        _seq(A, A_SRV6),
        _seq(A, A_VXLAN),
        _seq(A, B, C, C, A),
        _seq(A, A, AdvanceTime(2), A),
        _seq(A, A, SetOffload(False), A),
        _seq(A, A, FlushFlows(), A),
        _seq(A, B, A, B),
        _seq(A, A_REV, A_REV),
        _seq(A, A, A, A, A, A),
    )


def generic_pool() -> tuple[StimulusSequence, ...]:
    """A designed pool covering the independent cases.

    The flow keys are chosen to avoid the learner's synthetic hash-bucket overflow so that the
    in-class linear implementation is behaviourally equivalent on this pool. The pool is designed,
    not oracle-blind; the oracle-blind qualification is a separate experiment.
    """

    return (
        _seq(A, A),
        _seq(A, A, A),
        _seq(B, B),
        _seq(C, C),
        _seq(ICMP, ICMP),
        _seq(TCP, TCP),
        _seq(A, A_BLOCKED, A_BLOCKED),
        _seq(A, A_EXT, A_EXT),
        _seq(EXT_NEW, EXT_NEW, EXT_NEW),
        _seq(A, A_FRAG, A_FRAG),
        _seq(A, A_VLAN, A_VLAN),
        _seq(A, A_SRV6, A_SRV6),
        _seq(A, A_VXLAN, A_VXLAN),
        _seq(LARGE, LARGE),
        _seq(MAX, MAX),
        _seq(X1400, X1400),
        _seq(A, B, C, C),
        _seq(A, B, C, A, A),
        _seq(A, B, C, D, D),
        _seq(A, B, A),
        _seq(A, A_REV, A),
        _seq(A, A, AdvanceTime(1), A),
        _seq(A, A, AdvanceTime(2), A),
        _seq(A, A, AdvanceTime(4), A),
        _seq(A, A, AdvanceTime(6), A),
        _seq(A, A, AdvanceTime(2), A, AdvanceTime(2), A, AdvanceTime(2), A),
        _seq(A, A, SetOffload(False), SetOffload(True), A),
        _seq(A, A, FlushFlows(), A),
        _seq(A, B, C, B, B),
        _seq(A, A, A, A, A, A, A, A),
    )


@dataclass(frozen=True)
class IndependentCase:
    id: str
    description: str
    factory: Callable[[], IndependentDut]
    expected: str
    pool: tuple[StimulusSequence, ...]
    notes: str = ""
    authored_by: str = "first-pass"


@dataclass(frozen=True)
class EquivalencePair:
    id: str
    description: str
    factory_a: Callable[[], IndependentDut]
    factory_b: Callable[[], IndependentDut]
    defined_suite: tuple[StimulusSequence, ...]
    intervention_suite: tuple[StimulusSequence, ...]


def blind_cases() -> tuple[IndependentCase, ...]:
    """Cases whose devices were authored in a separate, blind agent context.

    The authoring context saw only the stimulus and observation types; it did not see the learner,
    the hypothesis class or these pools. The pool is the one designed before that authoring, so the
    devices are held out with respect to it.
    """

    pool = generic_pool()
    return (
        IndependentCase(
            "blind_traffic_class",
            "Acceleration gated on traffic_class <= 32 (per packet; traffic_class is not in the flow key)",
            TrafficClassGatedDut,
            "out_of_class",
            pool,
            notes="traffic_class is never varied by this pool, so the gate is not exercised",
            authored_by="blind-subagent",
        ),
        IndependentCase(
            "blind_warmup_3",
            "Capacity 3, acceleration from the 4th packet of a flow, LFU eviction",
            LenientWarmupDut,
            "out_of_class",
            pool,
            authored_by="blind-subagent",
        ),
        IndependentCase(
            "blind_absolute_decay",
            "Idle expiry 3 plus an absolute 6-tick lifetime that activity cannot postpone",
            AbsoluteDecayDut,
            "out_of_class",
            pool,
            authored_by="blind-subagent",
        ),
        IndependentCase(
            "blind_port_parity",
            "Acceleration only for flows whose source port is even",
            PortParityDut,
            "out_of_class",
            pool,
            authored_by="blind-subagent",
        ),
    )


def traffic_class_probe_pool() -> tuple[StimulusSequence, ...]:
    """The designed pool plus one stimulus dimension, to test a specific non-detection."""

    probed = _packet(1, traffic_class=200)
    return generic_pool() + (
        _seq(A, probed, probed),
        _seq(probed, probed, probed, probed),
    )


def pool_coverage_cases() -> tuple[IndependentCase, ...]:
    """A controlled pool-coverage experiment: one device, two stimulus pools.

    The device differs from the in-class linear DUT in exactly one respect — a ``traffic_class``
    gate — so any verdict change between the two pools is attributable to the pool, not to the
    device. On the designed pool the gate is unreachable and the learner's model should be correct
    about everything observable; once the pool varies ``traffic_class`` the device must be refuted.
    """

    return (
        IndependentCase(
            "gate_only_designed_pool",
            "In-class geometry plus a traffic_class<=32 gate, on a pool that never varies traffic_class",
            TrafficClassGateOnlyDut,
            "unobservable_on_pool",
            generic_pool(),
            notes=(
                "the extra dimension is never exercised, so a correct model of the observable "
                "behaviour is the right answer"
            ),
        ),
        IndependentCase(
            "gate_only_probe_pool",
            "The same device on the pool extended with traffic_class variation",
            TrafficClassGateOnlyDut,
            "out_of_class",
            traffic_class_probe_pool(),
            notes="one added stimulus dimension should turn a correct model into a refutation",
        ),
    )


def cases() -> tuple[IndependentCase, ...]:
    pool = generic_pool()
    return (
        IndependentCase(
            "linear_in_class",
            "Independently implemented linear-table DUT with in-class external behaviour",
            LinearInClassDut,
            "in_class",
            pool,
        ),
        IndependentCase(
            "unseen_predicate",
            "ICMPv6 allowed, fragmentation allowed, VLAN rejected, 1300-byte limit, capacity 3, idle 3",
            UnseenPredicateDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "payload_dependent",
            "Payload-tag-dependent eligibility",
            PayloadDependentDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "history_dependent",
            "Acceleration requires the same flow to be the immediately preceding packet",
            HistoryDependentDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "asymmetric_bidirectional",
            "Acceleration only after both directions have been observed",
            AsymmetricBidirectionalDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "multi_timer",
            "Idle timeout 3 plus absolute lifetime 5",
            MultiTimerDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "non_lru_eviction",
            "Capacity 2 with most-recently-used eviction",
            NonLruEvictionDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "hidden_contention",
            "Destination table capacity 2 and flow table capacity 2 contend",
            HiddenContentionDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "multi_table",
            "Destination-level L2 shortcut bypasses L3 eligibility",
            MultiTableDut,
            "out_of_class",
            pool,
        ),
        IndependentCase(
            "nondeterministic",
            "Seeded nondeterministic hardware/software choice on established flows",
            lambda: NondeterministicDut(seed=7),
            "out_of_class",
            pool,
        ),
    )


def equivalence_pairs() -> tuple[EquivalencePair, ...]:
    short_timer = (
        _seq(A, A),
        _seq(A, A, AdvanceTime(1), A),
        _seq(A, A, AdvanceTime(2), A),
        _seq(A, A, AdvanceTime(2), A, AdvanceTime(1), A),
    )
    long_timer = (_seq(A, A, AdvanceTime(2), A, AdvanceTime(2), A, AdvanceTime(2), A),)
    return (
        EquivalencePair(
            "storage_pair",
            "Linear-list and dict-plus-order storage with identical capacity-2 software-fallback behaviour",
            EquivalentLinearDut,
            EquivalentMappedDut,
            generic_pool(),
            (_seq(A, B, C, B, B), _seq(A, B, C, C)),
        ),
        EquivalencePair(
            "timer_pair",
            "Idle-only and idle-plus-absolute timers are equivalent on a short domain but "
            "distinguishable by a longer continuous intervention",
            NoAbsoluteTimerDut,
            AbsoluteTimerDut,
            short_timer,
            long_timer,
        ),
    )
