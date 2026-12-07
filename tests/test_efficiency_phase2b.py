"""Tests for the Phase II-B experimental-efficiency comparison.

The tests pin the scientific distinctions, not the exact simulated rates: exhaustive validation is
complete over the pool; random and risk-bounded stopping can falsely accept a refuted hypothesis;
cost-aware stopping buys a cost bound and no correctness guarantee; adaptive and coverage searches
find a counterexample that lives in a behaviourally novel category; and a unanimous stimulus can
refute every survivor, which splitting alone never discovers.
"""

from __future__ import annotations

import random

import pytest

from forwarding_atlas.dut import SyntheticDut
from forwarding_atlas.efficiency.instrumentation import CountingObserver
from forwarding_atlas.experiments import candidate_pool
from forwarding_atlas.inference import core_hypotheses
from forwarding_atlas.phase2b.efficiency import (
    PredictionTable,
    ValidationSetup,
    compare,
    equivalence_class,
    learn,
    primary_approaches,
    scenarios,
    sensitivity,
    true_signatures,
    validate_adaptive,
    validate_cost_aware,
    validate_coverage,
    validate_exhaustive,
    validate_random,
    validate_risk_bounded,
)

MISSING_COUNTEREXAMPLE = 16
AMBIGUOUS_COUNTEREXAMPLE = 15


@pytest.fixture(scope="module")
def baseline_table() -> PredictionTable:
    return PredictionTable(core_hypotheses(), candidate_pool("baseline"))


@pytest.fixture(scope="module")
def ambiguous_table() -> PredictionTable:
    return PredictionTable(core_hypotheses(), candidate_pool("ambiguous"))


def _scenario(identifier: str):
    return next(item for item in scenarios() if item.id == identifier)


def _learn_and_setup(
    table: PredictionTable,
    true_config,
    order: list[int] | None = None,
) -> tuple[ValidationSetup, object, list]:
    order = list(range(len(table.pool))) if order is None else list(order)
    observations = true_signatures(true_config, table.pool)
    learning = learn(
        table,
        observations,
        order,
        CountingObserver(SyntheticDut(true_config, record_events=False)),
    )
    setup = ValidationSetup(
        table=table,
        observations=observations,
        order=order,
        survivors=learning.survivors,
        queried=learning.queried,
        observer=CountingObserver(SyntheticDut(true_config, record_events=False)),
    )
    return setup, learning, observations


def _seed_excluding(unqueried: list[int], sample_size: int, candidate: int, prefix: str) -> int:
    for seed in range(500):
        candidates = list(unqueried)
        random.Random(f"{prefix}:{seed}").shuffle(candidates)
        if candidate not in candidates[:sample_size]:
            return seed
    raise AssertionError("no seed excluded the counterexample")


def test_six_approaches_are_registered_with_explicit_guarantees():
    specs = primary_approaches()
    assert [spec.name for spec in specs] == [
        "exhaustive",
        "random",
        "adaptive",
        "coverage",
        "risk-bounded",
        "cost-aware",
    ]
    for spec in specs:
        assert spec.guarantee
        assert spec.assumptions


def test_learning_reaches_the_expected_endpoints(baseline_table, ambiguous_table):
    identifiable = _scenario("identifiable")
    observations = true_signatures(identifiable.true_config, baseline_table.pool)
    learning = learn(
        baseline_table,
        observations,
        list(range(len(baseline_table.pool))),
        CountingObserver(SyntheticDut(identifiable.true_config, record_events=False)),
    )
    assert learning.survivor_count == 1
    survivor = learning.survivors[0]
    assert baseline_table.hypotheses[survivor].key() == core_hypotheses()[512].key()

    ambiguous = _scenario("ambiguous")
    observations = true_signatures(ambiguous.true_config, ambiguous_table.pool)
    learning = learn(
        ambiguous_table,
        observations,
        list(range(len(ambiguous_table.pool))),
        CountingObserver(SyntheticDut(ambiguous.true_config, record_events=False)),
    )
    assert learning.survivor_count == 2


def test_equivalence_classes_express_pool_level_identifiability(baseline_table, ambiguous_table):
    identifiable = _scenario("identifiable")
    assert len(equivalence_class(baseline_table, true_signatures(identifiable.true_config, baseline_table.pool))) == 1

    ambiguous = _scenario("ambiguous")
    assert len(equivalence_class(ambiguous_table, true_signatures(ambiguous.true_config, ambiguous_table.pool))) == 2

    misspecified = _scenario("misspecified")
    assert equivalence_class(baseline_table, true_signatures(misspecified.true_config, baseline_table.pool)) == []


def test_exhaustive_validation_refutes_the_misspecified_device(baseline_table):
    scenario = _scenario("misspecified")
    setup, learning, _ = _learn_and_setup(baseline_table, scenario.true_config)
    assert learning.survivor_count == 1
    outcome = validate_exhaustive(setup)
    assert outcome.status == "refuted"
    assert outcome.counterexamples >= 1
    assert MISSING_COUNTEREXAMPLE in outcome.tested


def test_random_validation_can_false_accept_a_refuted_hypothesis(baseline_table):
    scenario = _scenario("misspecified")
    setup, learning, observations = _learn_and_setup(baseline_table, scenario.true_config)
    unqueried = [index for index in setup.order if index not in learning.queried]
    seed = _seed_excluding(unqueried, 5, MISSING_COUNTEREXAMPLE, "random")
    outcome = validate_random(setup, seed=seed)
    assert outcome.status == "accepted"
    assert outcome.accepted not in equivalence_class(baseline_table, observations)


def test_risk_bounded_stopping_trades_confidence_for_measurement(baseline_table):
    scenario = _scenario("misspecified")
    setup, learning, observations = _learn_and_setup(baseline_table, scenario.true_config)
    unqueried = [index for index in setup.order if index not in learning.queried]
    seed = _seed_excluding(unqueried, 7, MISSING_COUNTEREXAMPLE, "risk")
    weak = validate_risk_bounded(setup, risk_threshold=0.35, seed=seed)
    assert weak.status == "accepted"
    assert weak.accepted not in equivalence_class(baseline_table, observations)

    setup, learning, _ = _learn_and_setup(baseline_table, scenario.true_config)
    strong = validate_risk_bounded(setup, risk_threshold=0.2, seed=seed)
    assert strong.status == "refuted"


def test_cost_aware_budget_trades_measurement_for_residual_risk(baseline_table):
    scenario = _scenario("misspecified")
    setup, _, observations = _learn_and_setup(baseline_table, scenario.true_config)
    cheap = validate_cost_aware(setup, stimulus_budget=10)
    assert cheap.status == "accepted"
    assert cheap.accepted not in equivalence_class(baseline_table, observations)

    setup, _, _ = _learn_and_setup(baseline_table, scenario.true_config)
    adequate = validate_cost_aware(setup, stimulus_budget=14)
    assert adequate.status == "refuted"


def test_adaptive_and_coverage_find_the_novel_payload_counterexample(baseline_table):
    scenario = _scenario("misspecified")

    setup, _, _ = _learn_and_setup(baseline_table, scenario.true_config)
    adaptive = validate_adaptive(setup)
    assert adaptive.status == "refuted"
    assert MISSING_COUNTEREXAMPLE in adaptive.tested

    setup, _, _ = _learn_and_setup(baseline_table, scenario.true_config)
    coverage = validate_coverage(setup)
    assert coverage.status == "refuted"
    assert MISSING_COUNTEREXAMPLE in coverage.tested


def test_a_unanimous_stimulus_can_refute_all_survivors(ambiguous_table):
    scenario = _scenario("refute-all-survivors")
    setup, learning, _ = _learn_and_setup(ambiguous_table, scenario.true_config)
    assert learning.survivor_count == 2

    setup, _, _ = _learn_and_setup(ambiguous_table, scenario.true_config)
    coverage = validate_coverage(setup)
    assert coverage.status == "refuted"
    assert AMBIGUOUS_COUNTEREXAMPLE in coverage.tested

    setup, _, _ = _learn_and_setup(ambiguous_table, scenario.true_config)
    adaptive = validate_adaptive(setup)
    assert adaptive.status == "refuted"

    setup, _, _ = _learn_and_setup(ambiguous_table, scenario.true_config)
    cheap = validate_cost_aware(setup, stimulus_budget=10)
    assert cheap.status == "ambiguous"
    assert AMBIGUOUS_COUNTEREXAMPLE not in cheap.tested


def test_comparison_pairs_trials_and_reports_rates_in_range():
    data = compare(trials=2)
    assert data["trial_count"] == 2
    assert data["setup_predictions"] > 0
    assert len(data["scenarios"]) == 4
    for scenario in data["scenarios"]:
        approaches = data["per_scenario_approach"][scenario["id"]]
        assert {spec.name for spec in primary_approaches()} == set(approaches)
        for aggregate in approaches.values():
            assert sum(aggregate["status_counts"].values()) == 2
            for key in (
                "false_acceptance_rate",
                "false_ambiguity_rate",
                "counterexample_discovery_rate",
            ):
                assert 0.0 <= aggregate[key] <= 1.0

    misspecified = data["per_scenario_approach"]["misspecified"]
    assert misspecified["exhaustive"]["refuted_rate"] == 1.0
    assert misspecified["cost-aware"]["false_acceptance_rate"] == 1.0
    refute_all = data["per_scenario_approach"]["refute-all-survivors"]
    assert refute_all["cost-aware"]["false_ambiguity_rate"] == 1.0
    assert refute_all["coverage"]["refuted_rate"] == 1.0


def test_sensitivity_moves_the_cost_error_trade_off():
    data = sensitivity(trials=5)
    assert set(data["risk"]) == {"0.5", "0.35", "0.2"}
    assert set(data["cost"]) == {"10", "12", "14"}
    # A weaker risk bound is cheaper or equal and less safe; a larger cost budget is safer.
    assert data["risk"]["0.5"]["false_acceptance_rate"] >= data["risk"]["0.35"]["false_acceptance_rate"]
    assert data["risk"]["0.35"]["false_acceptance_rate"] >= data["risk"]["0.2"]["false_acceptance_rate"]
    assert data["cost"]["10"]["false_acceptance_rate"] > data["cost"]["14"]["false_acceptance_rate"]
