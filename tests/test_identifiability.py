from __future__ import annotations

from pathlib import Path

from forwarding_atlas.core import AdvanceTime, Observation, Outcome, SendPacket
from forwarding_atlas.identifiability.interface import (
    ExperimentalInterface,
    find_distinction,
    observation_signature,
)
from forwarding_atlas.identifiability.pairs import (
    BASE_ALPHABET,
    FLOW_A,
    AbsoluteLifetimeDut,
    CountdownExpiryDut,
    IdleOnlyDut,
    TimestampExpiryDut,
    pairs,
)


def _send(packet=FLOW_A) -> SendPacket:
    return SendPacket(packet=packet)


def test_observation_signature_excludes_apparatus_metadata():
    """Two observations that differ only in instrumentation must not be distinguishable."""

    a = Observation(outcome=Outcome.FORWARDED_HARDWARE, egress_port=2, observer_id="dut-a", note="x")
    b = Observation(outcome=Outcome.FORWARDED_HARDWARE, egress_port=2, observer_id="dut-b", note="y")
    assert observation_signature(a) == observation_signature(b)


def test_sequence_enumeration_is_by_length_then_lexicographic():
    interface = ExperimentalInterface(name="t", alphabet=(AdvanceTime(1), AdvanceTime(2)), max_sequence_length=2)
    sequences = list(interface.sequences())
    assert [len(item) for item in sequences] == [1, 1, 2, 2, 2, 2]
    assert interface.sequence_count() == 6


def test_interface_rejects_empty_alphabet_and_zero_length():
    import pytest

    with pytest.raises(ValueError):
        ExperimentalInterface(name="t", alphabet=(), max_sequence_length=1)
    with pytest.raises(ValueError):
        ExperimentalInterface(name="t", alphabet=(AdvanceTime(1),), max_sequence_length=0)


def test_countdown_and_timestamp_devices_are_observationally_equivalent():
    """The counting representation and the timestamp representation agree on every intervention."""

    result = find_distinction(
        CountdownExpiryDut(),
        TimestampExpiryDut(),
        ExperimentalInterface(name="check", alphabet=BASE_ALPHABET, max_sequence_length=4),
    )
    assert result.distinguished is False
    assert result.sequences_tested == 780
    repeated = find_distinction(
        CountdownExpiryDut(),
        TimestampExpiryDut(),
        ExperimentalInterface(name="check", alphabet=BASE_ALPHABET, max_sequence_length=4),
    )
    assert repeated.sequences_tested == result.sequences_tested


def test_idle_only_and_absolute_timer_are_separable_only_with_a_longer_budget():
    bounded = find_distinction(
        IdleOnlyDut(),
        AbsoluteLifetimeDut(),
        ExperimentalInterface(
            name="bounded",
            alphabet=(_send(), AdvanceTime(1), AdvanceTime(2)),
            max_sequence_length=6,
        ),
    )
    assert bounded.distinguished is False
    extended = find_distinction(
        IdleOnlyDut(),
        AbsoluteLifetimeDut(),
        ExperimentalInterface(
            name="extended",
            alphabet=(_send(), AdvanceTime(1), AdvanceTime(2)),
            max_sequence_length=8,
        ),
    )
    assert extended.distinguished is True
    assert extended.shortest_length == 7
    assert extended.shortest_sequence is not None


def test_shortest_distinction_is_minimal():
    """The reported sequence must distinguish, and no shorter permitted sequence may do so."""

    interface = ExperimentalInterface(
        name="extended",
        alphabet=(_send(), AdvanceTime(1), AdvanceTime(2)),
        max_sequence_length=8,
    )
    result = find_distinction(IdleOnlyDut(), AbsoluteLifetimeDut(), interface)
    assert result.shortest_sequence is not None
    assert result.shortest_length == 7
    for sequence in interface.sequences():
        if len(sequence) >= result.shortest_length:
            break
        a = IdleOnlyDut()
        b = AbsoluteLifetimeDut()
        a.reset()
        b.reset()
        assert list(a.execute_sequence(sequence)) == list(b.execute_sequence(sequence))


def test_equivalence_claims_require_an_argument():
    """A finite search cannot establish equivalence, so the runner refuses to report one without a proof."""

    import pytest

    from forwarding_atlas.identifiability.evaluation import run_pair
    from forwarding_atlas.identifiability.pairs import IdentifiabilityPair

    pair = IdentifiabilityPair(
        id="unproven",
        description="two devices asserted equivalent with no argument",
        internal_difference="none declared",
        factory_a=CountdownExpiryDut,
        factory_b=TimestampExpiryDut,
        defined_interface=ExperimentalInterface(name="bounded", alphabet=BASE_ALPHABET, max_sequence_length=2),
    )
    with pytest.raises(ValueError, match="equivalence_argument"):
        run_pair(pair)


def test_pair_registry_declares_a_difference_and_an_interface():
    registry = pairs()
    assert {pair.id for pair in registry} == {"countdown-vs-timestamp", "idle-vs-absolute-timer"}
    for pair in registry:
        assert pair.internal_difference
        assert pair.defined_interface.sequence_count() > 0
    proven = next(pair for pair in registry if pair.id == "countdown-vs-timestamp")
    assert proven.equivalence_argument


def test_identifiability_devices_do_not_import_the_learner(repo_root: Path):
    for name in ("interface.py", "pairs.py", "evaluation.py"):
        source = (repo_root / "src/forwarding_atlas/identifiability" / name).read_text(encoding="utf-8")
        assert "forwarding_atlas.dut" not in source
        assert "forwarding_atlas.inference" not in source
        assert "from ..dut" not in source
        assert "from ..inference" not in source


def test_reset_clears_all_hidden_state():
    for factory in (CountdownExpiryDut, TimestampExpiryDut, IdleOnlyDut, AbsoluteLifetimeDut):
        dut = factory()
        dut.execute_sequence((_send(), _send(), AdvanceTime(2)))
        dut.reset()
        fresh = factory()
        sequence = (_send(), _send(), AdvanceTime(1), _send())
        assert list(dut.execute_sequence(sequence)) == list(fresh.execute_sequence(sequence))
