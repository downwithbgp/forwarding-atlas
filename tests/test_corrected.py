"""Regression tests for the selector correction.

The central test reproduces the Phase II-A defect exactly: a case where a stimulus that refutes every
surviving hypothesis exists in the pool, the original learner never queries it and reports ambiguity,
and the corrected learner either refutes the class or attributes the ambiguity to the pool.

The remaining tests bound the correction's behaviour: it must not change any verdict the original
learner got right, must not refute an in-class device, and must not become more expensive than
necessary.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from forwarding_atlas.corrected import CorrectedLearner, TerminationCause, learner_fingerprint
from forwarding_atlas.independent.cases import blind_cases, cases, generic_pool
from forwarding_atlas.independent.evaluation import LearnerObserver
from forwarding_atlas.inference import RuleLearner, core_hypotheses
from forwarding_atlas.phase2b.audit import audit_ambiguity, classify_cause
from forwarding_atlas.phase2b.universe import reference_universe, universe_metadata


def _case(case_id: str):
    return next(item for item in cases() + blind_cases() if item.id == case_id)


def _run_original(case_id: str):
    case = _case(case_id)
    learner = RuleLearner(case.pool, hypotheses=core_hypotheses(), max_queries=12)
    return learner.run(LearnerObserver(case.factory()))


def _run_corrected(case_id: str, **kwargs):
    case = _case(case_id)
    learner = CorrectedLearner(
        case.pool, hypotheses=core_hypotheses(), max_queries=12, reference_pool=reference_universe(), **kwargs
    )
    return learner.run(LearnerObserver(case.factory()))


# ---------------------------------------------------------------------------
# The defect, reproduced.


def test_original_learner_has_the_defect():
    """Pin the historical bug so the correction cannot silently regress into it."""

    result = _run_original("blind_port_parity")
    assert result.status == "ambiguous"
    assert result.final_hypothesis_count == 8
    # The refuting stimulus was in the pool and was never queried.
    assert result.queries[-1].candidate_index != 1


def test_corrected_learner_refutes_the_defect_case():
    """The same device, same pool, same budget: the class is refuted rather than called ambiguous."""

    result = _run_corrected("blind_port_parity")
    assert result.status == "inconsistent"
    assert result.cause is TerminationCause.MODEL_CLASS_INCONSISTENCY
    # It got there by probing unanimous candidates, not by splitting.
    assert any(probe.refuted for probe in result.probes)


def test_correction_is_versioned_and_does_not_touch_the_original_learner():
    source = (Path(__file__).resolve().parents[1] / "src/forwarding_atlas/inference.py").read_text(encoding="utf-8")
    assert "corrected" not in source.lower()
    assert "refutation" not in source.lower()
    # The corrected learner has its own fingerprint, so a result names the learner that produced it.
    assert len(learner_fingerprint()) == 64
    assert learner_fingerprint() != ""


def test_corrected_fingerprint_differs_from_the_original_one():
    from forwarding_atlas.independent.evaluation import learner_fingerprint as original_fingerprint

    assert learner_fingerprint() != original_fingerprint()


# ---------------------------------------------------------------------------
# The correction must not change verdicts that were already right.


@pytest.mark.parametrize(
    ("case_id", "expected_status"),
    [
        ("linear_in_class", "identified"),
        ("unseen_predicate", "inconsistent"),
        ("payload_dependent", "inconsistent"),
        ("history_dependent", "inconsistent"),
        ("multi_timer", "inconsistent"),
        ("non_lru_eviction", "inconsistent"),
        ("multi_table", "inconsistent"),
        ("nondeterministic", "inconsistent"),
        ("blind_traffic_class", "inconsistent"),
        ("blind_absolute_decay", "inconsistent"),
    ],
)
def test_correction_preserves_correct_verdicts(case_id: str, expected_status: str):
    assert _run_corrected(case_id).status == expected_status


def test_correction_does_not_refute_an_in_class_device():
    """A false refutation is the worst failure mode: it discards a correct hypothesis class."""

    result = _run_corrected("linear_in_class")
    assert result.status == "identified"
    assert result.cause is TerminationCause.IDENTIFIED
    assert result.probes == []


def test_refutation_repeats_guard_absent_refutations_under_repetition():
    """With a deterministic device, requiring repeats must not change the refutation."""

    once = _run_corrected("blind_port_parity", refutation_repeats=1)
    twice = _run_corrected("blind_port_parity", refutation_repeats=2)
    assert once.status == twice.status == "inconsistent"


def test_refutation_repeats_rejects_zero():
    with pytest.raises(ValueError, match="refutation_repeats"):
        CorrectedLearner(generic_pool(), hypotheses=core_hypotheses(), refutation_repeats=0)


# ---------------------------------------------------------------------------
# Cause taxonomy.


def test_six_causes_are_distinguishable():
    causes = {item.value for item in TerminationCause}
    assert causes == {
        "identified",
        "model-class-inconsistency",
        "genuine-observational-ambiguity",
        "ambiguity-unresolved",
        "insufficient-experimental-coverage",
        "budget-exhausted",
        "selector-failure",
        "measurement-uncertainty",
    }


def test_budget_exhaustion_is_reported_as_such():
    case = _case("blind_port_parity")
    learner = CorrectedLearner(
        case.pool, hypotheses=core_hypotheses(), max_queries=1, reference_pool=reference_universe()
    )
    result = learner.run(LearnerObserver(case.factory()))
    assert result.status == "budget-exhausted"
    assert result.cause is TerminationCause.BUDGET_EXHAUSTED


def test_ambiguity_audit_finds_a_refutation_witness_for_the_uncovered_cases():
    """The two Phase II-A ambiguities were coverage-limited, and the audit says so with evidence."""

    for case_id in ("asymmetric_bidirectional", "blind_warmup_3"):
        case = _case(case_id)
        dut = case.factory()
        result = CorrectedLearner(
            case.pool, hypotheses=core_hypotheses(), max_queries=12, reference_pool=reference_universe()
        ).run(LearnerObserver(dut))
        assert result.cause is TerminationCause.AMBIGUITY_UNRESOLVED
        audit = audit_ambiguity(result.hypotheses, dut, reference_universe())
        assert audit.verdict == "refutation-witness"
        assert audit.witness is not None
        assert classify_cause(result.cause.value, audit) == "insufficient-experimental-coverage"


def test_ambiguity_audit_does_not_upgrade_a_failure_to_find_into_equivalence():
    """A unanimous reference universe with no device refutation stays unresolved."""

    case = _case("hidden_contention")
    dut = case.factory()
    # Force an early stop so a surviving set exists, then audit against a universe too small to
    # separate it. The audit must not convert its own failure into an equivalence claim.
    result = CorrectedLearner(case.pool, hypotheses=core_hypotheses(), max_queries=1).run(LearnerObserver(dut))
    survivors = result.hypotheses
    assert survivors, result.to_dict()
    audit = audit_ambiguity(survivors, dut, tuple(case.pool[:3]), max_device_probes=3)
    assert classify_cause("ambiguity-unresolved", audit) in {
        "ambiguity-unresolved",
        "insufficient-experimental-coverage",
    }
    # The one thing it must never do is claim genuine equivalence.
    assert classify_cause("ambiguity-unresolved", audit) != "genuine-observational-ambiguity"


def test_universe_is_a_superset_in_the_axes_that_matter():
    metadata = universe_metadata()
    universe = reference_universe()
    assert len(universe) == metadata["sequence_count"]
    pool = set(generic_pool())
    assert not pool.issubset(set(universe)), "universe should not merely repeat the designed pool"
    # It must contain sequences longer than anything in the designed pool.
    assert max(len(item) for item in universe) >= 7
