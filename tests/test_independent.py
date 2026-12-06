from __future__ import annotations

from pathlib import Path

from forwarding_atlas.core import AdvanceTime
from forwarding_atlas.independent.cases import (
    A_BLOCKED,
    A_EXT,
    A_REV,
    A,
    B,
    C,
    _seq,
    blind_cases,
    cases,
    equivalence_pairs,
)
from forwarding_atlas.independent.duts import (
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
)
from forwarding_atlas.independent.evaluation import (
    LearnerObserver,
    _outcome_metrics,
    learner_fingerprint,
    run_rule_case,
)


def _packet_outcomes(dut, sequence):
    dut.reset()
    return [item.outcome.value for item in dut.execute_sequence(sequence) if item.outcome.value != "no_output"]


def test_independent_duts_do_not_import_learner_modules(repo_root: Path):
    source = (repo_root / "src/forwarding_atlas/independent/duts.py").read_text(encoding="utf-8")
    assert "forwarding_atlas.dut" not in source
    assert "forwarding_atlas.inference" not in source
    assert "from ..dut" not in source
    assert "from ..inference" not in source


def test_linear_in_class_flow():
    assert _packet_outcomes(LinearInClassDut(), _seq(A, A)) == [
        "forwarded_software",
        "forwarded_hardware",
    ]


def test_payload_dependent_flow():
    assert _packet_outcomes(PayloadDependentDut(), _seq(A, A_BLOCKED, A_BLOCKED)) == [
        "forwarded_software",
        "forwarded_software",
        "forwarded_software",
    ]


def test_history_dependent_intervening_packet():
    assert _packet_outcomes(HistoryDependentDut(), _seq(A, B, A)) == [
        "forwarded_software",
        "forwarded_software",
        "forwarded_software",
    ]


def test_asymmetric_bidirectional():
    assert _packet_outcomes(AsymmetricBidirectionalDut(), _seq(A, A_REV, A)) == [
        "forwarded_software",
        "forwarded_software",
        "forwarded_hardware",
    ]


def test_multi_timer_absolute_expiry():
    sequence = _seq(A, A, AdvanceTime(2), A, AdvanceTime(2), A, AdvanceTime(2), A)
    assert _packet_outcomes(MultiTimerDut(), sequence) == [
        "forwarded_software",
        "forwarded_hardware",
        "forwarded_hardware",
        "forwarded_hardware",
        "forwarded_software",
    ]


def test_non_lru_eviction():
    assert _packet_outcomes(NonLruEvictionDut(), _seq(A, B, A, C, A, A)) == [
        "forwarded_software",
        "forwarded_software",
        "forwarded_hardware",
        "forwarded_software",
        "forwarded_software",
        "forwarded_hardware",
    ]


def test_hidden_contention_external_effect():
    assert _packet_outcomes(HiddenContentionDut(), _seq(A, B, C, C)) == [
        "forwarded_software",
        "forwarded_software",
        "forwarded_software",
        "forwarded_software",
    ]


def test_multi_table_shortcut():
    assert _packet_outcomes(MultiTableDut(), _seq(A, A, A_EXT, A_EXT)) == [
        "forwarded_software",
        "forwarded_hardware",
        "forwarded_hardware",
        "forwarded_hardware",
    ]


def test_nondeterministic_rng_persists_across_resets():
    dut = NondeterministicDut(seed=7)
    sequence = _seq(A, A, A, A, A, A, A, A)
    first = _packet_outcomes(dut, sequence)
    second = _packet_outcomes(dut, sequence)
    assert first != second


def test_storage_pair_is_equivalent():
    sequence = _seq(A, B, C, B, B)
    assert _packet_outcomes(EquivalentLinearDut(), sequence) == _packet_outcomes(EquivalentMappedDut(), sequence)


def test_timer_pair_short_equivalent_long_distinguishable():
    short = _seq(A, A, AdvanceTime(2), A)
    long = _seq(A, A, AdvanceTime(2), A, AdvanceTime(2), A, AdvanceTime(2), A)
    assert _packet_outcomes(NoAbsoluteTimerDut(), short) == _packet_outcomes(AbsoluteTimerDut(), short)
    assert _packet_outcomes(NoAbsoluteTimerDut(), long) != _packet_outcomes(AbsoluteTimerDut(), long)


def test_equivalence_pair_definitions_resolve():
    assert {pair.id for pair in equivalence_pairs()} == {"storage_pair", "timer_pair"}


def test_independent_in_class_case_is_recovered():
    case = next(item for item in cases() if item.id == "linear_in_class")
    result = run_rule_case(case)
    assert result["recovered"] is True
    assert result["rule"]["final_hypothesis_count"] == 1
    assert result["behavioral_validation_accuracy"] == 1.0


def test_learner_observer_carries_no_back_reference_to_the_dut():
    dut = LinearInClassDut()
    observer = LearnerObserver(dut)
    assert set(vars(observer)) == {"reset", "execute_sequence"}
    assert not hasattr(observer, "ground_truth")
    assert not hasattr(observer.__dict__["execute_sequence"], "__self__")


def test_learner_fingerprint_is_stable():
    first = learner_fingerprint()
    assert len(first) == 64
    assert first == learner_fingerprint()


def test_observation_channel_carries_no_dut_identity():
    for case in cases():
        dut = case.factory()
        for sequence in case.pool[:6]:
            dut.reset()
            for observation in dut.execute_sequence(sequence):
                assert observation.observer_id == "independent-dut"
                assert observation.note == ""
                assert observation.uncertainty in {"", "deterministic", "nondeterministic"}


def test_outcome_metrics_separate_recovery_from_detection():
    results = [
        {
            "case": "a",
            "expected": "in_class",
            "outcome_class": "recovered",
            "recovered": True,
            "detected_unsupported": False,
            "false_confidence": False,
            "rule": {"counterexamples": [], "final_hypothesis_count": 1},
        },
        {
            "case": "b",
            "expected": "out_of_class",
            "outcome_class": "inconsistency-detected",
            "recovered": False,
            "detected_unsupported": True,
            "false_confidence": False,
            "rule": {"counterexamples": [{}], "final_hypothesis_count": 0},
        },
        {
            "case": "c",
            "expected": "out_of_class",
            "outcome_class": "ambiguity-preserved",
            "recovered": False,
            "detected_unsupported": False,
            "false_confidence": False,
            "rule": {"counterexamples": [], "final_hypothesis_count": 2},
        },
    ]
    metrics = _outcome_metrics(results)
    assert metrics["in_class_recovered"] == 1
    assert metrics["out_of_class_detected"] == 1
    assert metrics["out_of_class_undetected"] == ["c"]
    assert metrics["counterexamples_reported"] == 1
    assert metrics["uncertainty_preserved"] == ["c"]
    assert metrics["false_confidence"] == []


def test_blind_cases_are_a_separate_authoring_context():
    authored = {case.id for case in blind_cases() if case.authored_by == "blind-subagent"}
    assert authored == {
        "blind_traffic_class",
        "blind_warmup_3",
        "blind_absolute_decay",
        "blind_port_parity",
    }


def test_blind_traffic_class_is_refuted_on_the_designed_pool():
    case = next(item for item in blind_cases() if item.id == "blind_traffic_class")
    result = run_rule_case(case)
    assert result["outcome_class"] == "inconsistency-detected"
    assert result["rule"]["counterexamples"]


def test_ambiguous_verdicts_are_checked_for_a_refutation_the_learner_skipped():
    """An 'ambiguous' stop is a claim about the pool, and this checks the pool still had a refutation."""

    case = next(item for item in blind_cases() if item.id == "blind_port_parity")
    result = run_rule_case(case)
    assert result["outcome_class"] == "ambiguity-preserved"
    false_ambiguity = result["false_ambiguity"]
    assert false_ambiguity is not None
    assert false_ambiguity["candidate_index"] < false_ambiguity["queries_available"]
    assert false_ambiguity["queries_used"] < false_ambiguity["queries_available"]


def test_pool_coverage_pair_isolates_the_stimulus_dimension():
    """One device, two pools: the verdict changes only because the pool added a dimension."""

    from forwarding_atlas.independent.cases import pool_coverage_cases

    designed, probed = pool_coverage_cases()
    assert designed.factory().name == probed.factory().name
    designed_result = run_rule_case(designed)
    probed_result = run_rule_case(probed)
    assert designed_result["outcome_class"] == "behaviourally-equivalent"
    assert designed_result["behavioral_validation_accuracy"] == 1.0
    assert probed_result["outcome_class"] == "inconsistency-detected"
    assert probed_result["rule"]["counterexamples"]
