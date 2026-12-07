"""Tests for the Linux forwarding surrogate.

Unit tests pin the frozen learner's input contract and the declared scenario expectations without
needing privileges. The end-to-end test is marked ``netns`` and runs only when the environment
explicitly allows isolated namespace creation.
"""

from __future__ import annotations

import inspect
import math
import os
import random

import pytest

from forwarding_atlas.oracle_free import PhysicalObservation
from forwarding_atlas.phase2b.linux_surrogate import (
    Scenario,
    ScenarioObservation,
    _evaluate,
    _matches_expected,
    _two_group_measurement,
    predict,
    run_experiment,
    scenarios,
)
from forwarding_atlas.regimes import RegimeInference


def _observations(values: list[float]) -> list[PhysicalObservation]:
    return [
        PhysicalObservation(
            delivered=True,
            egress_port=2,
            payload_tag="probe",
            latency_ns=int(value),
            sequence=index,
        )
        for index, value in enumerate(values)
    ]


def test_predict_accepts_only_observations():
    """The learner must not be able to receive a trial label or a qdisc configuration."""

    assert list(inspect.signature(predict).parameters) == ["observations"]


def test_predict_detects_a_clean_synthetic_separation():
    rng = random.Random(2)
    values = [rng.lognormvariate(math.log(1_000.0), 0.05) for _ in range(60)]
    values += [rng.lognormvariate(math.log(10_000.0), 0.05) for _ in range(60)]
    prediction = predict(_observations(values))
    assert prediction.verdict == "multiple-regimes"
    assert prediction.regime_count == 2


def test_predict_preserves_ambiguity_for_overlapping_distributions():
    rng = random.Random(3)
    values = [rng.lognormvariate(math.log(1_000.0), 0.15) for _ in range(60)]
    values += [rng.lognormvariate(math.log(1_100.0), 0.15) for _ in range(60)]
    assert predict(_observations(values)).verdict in {"inconclusive", "one-regime"}


def test_predict_returns_inconclusive_below_the_frozen_minimum():
    assert predict(_observations([1_000.0, 1_100.0, 1_200.0])).verdict == "inconclusive"


def test_losses_are_part_of_the_observation_trace_but_not_latency_samples():
    delivered = _observations([1_000.0, 1_010.0, 1_020.0])
    lost = [
        PhysicalObservation(
            delivered=False,
            egress_port=None,
            payload_tag="probe",
            latency_ns=None,
            sequence=99,
        )
    ]
    assert predict(delivered + lost).verdict == "inconclusive"


def test_six_scenarios_are_declared_with_ground_truth_before_the_run():
    declared = scenarios()
    assert [scenario.id for scenario in declared] == [
        "distinguishable",
        "indistinguishable",
        "stateful",
        "apparatus-change",
        "negative-control",
        "forwarding-disabled",
    ]
    for scenario in declared:
        assert scenario.expected_measurement
        assert scenario.expected_verdict in {"multiple-regimes", "not-multiple", "inconclusive", "any"}
        assert scenario.ground_truth
    assert [scenario.id for scenario in declared if not scenario.apparatus_controlled] == ["apparatus-change"]

    pinned = {scenario.id: (scenario.expected_verdict, scenario.apparatus_controlled) for scenario in declared}
    assert pinned == {
        "distinguishable": ("multiple-regimes", True),
        "indistinguishable": ("not-multiple", True),
        "stateful": ("multiple-regimes", True),
        "apparatus-change": ("any", False),
        "negative-control": ("not-multiple", True),
        "forwarding-disabled": ("inconclusive", True),
    }


def test_expected_verdict_matching_is_explicit():
    assert _matches_expected("multiple-regimes", "multiple-regimes")
    assert not _matches_expected("inconclusive", "multiple-regimes")
    assert _matches_expected("inconclusive", "not-multiple")
    assert _matches_expected("one-regime", "not-multiple")
    assert not _matches_expected("multiple-regimes", "not-multiple")
    assert _matches_expected("inconclusive", "inconclusive")
    assert _matches_expected("one-regime", "any")


def test_two_group_measurement_separates_a_large_effect():
    rng = random.Random(5)
    left = [int(rng.lognormvariate(math.log(1_000.0), 0.05)) for _ in range(60)]
    right = [int(rng.lognormvariate(math.log(10_000.0), 0.05)) for _ in range(60)]
    measurement = _two_group_measurement(left, right)
    assert measurement["non_overlapping"] is True
    assert measurement["separated_at_1pct"] is True
    assert measurement["median_ratio"] > 5.0


def test_two_group_measurement_preserves_overlap():
    rng = random.Random(6)
    left = [int(rng.lognormvariate(math.log(1_000.0), 0.15)) for _ in range(60)]
    right = [int(rng.lognormvariate(math.log(1_050.0), 0.15)) for _ in range(60)]
    measurement = _two_group_measurement(left, right)
    assert measurement["non_overlapping"] is False
    assert measurement["median_ratio"] < 1.2


@pytest.mark.netns
def test_linux_surrogate_end_to_end(tmp_path):
    if not os.environ.get("FORWARDING_ATLAS_NETNS"):
        pytest.skip("set FORWARDING_ATLAS_NETNS=1 to run the isolated namespace experiment")
    document = run_experiment(repetitions=1, root=tmp_path, write_artifacts=False)
    assert document["summary"]["rows"] == 6
    assert len(document["rows"]) == 6
    assert {row["scenario"] for row in document["rows"]} == {scenario.id for scenario in scenarios()}
    for row in document["rows"]:
        assert row["observed_verdict"] in {"one-regime", "multiple-regimes", "inconclusive"}
        assert row["ground_truth"]
    assert document["environment"]["physical_ethernet"] is False
    assert document["environment"]["hardware_timestamping"] is False


def test_inconclusive_prediction_does_not_license_a_variation_claim():
    scenario = Scenario(
        "forwarding-disabled",
        "no forwarding",
        "no samples",
        "inconclusive",
        True,
        "no forwarding",
    )
    observation = ScenarioObservation(
        "forwarding-disabled",
        0,
        {"forwarding-disabled": []},
        {"forwarding-disabled": 1.0},
        [],
        extra={"sent": 50, "received": 0},
    )
    row = _evaluate(scenario, observation, RegimeInference(verdict="inconclusive", regime_count=None))
    assert row["latent_variation_claim_licensed"] is False
    assert row["discrete_state_claim_licensed"] is False


def test_structural_result_licenses_variation_but_not_discreteness():
    scenario = Scenario(
        "distinguishable",
        "two groups",
        "two groups",
        "multiple-regimes",
        True,
        "two configurations",
    )
    observation = ScenarioObservation(
        "distinguishable",
        0,
        {"plain-forwarding": [1_000], "netem-delay-6ms": [2_000]},
        {"plain-forwarding": 0.0, "netem-delay-6ms": 0.0},
        [],
    )
    row = _evaluate(
        scenario,
        observation,
        RegimeInference(verdict="multiple-regimes", regime_count=2),
    )
    assert row["latent_variation_claim_licensed"] is True
    assert row["discrete_state_claim_licensed"] is False
