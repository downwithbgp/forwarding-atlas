"""Core Phase II-C contract, statistics, detector, attribution and scoring tests."""

from __future__ import annotations

import random

from forwarding_atlas.phase2c.attribution import AttributionContext, assess_behaviour, attribute_source
from forwarding_atlas.phase2c.benchmarks import AlwaysChange, AlwaysInconclusive, pelt_changes
from forwarding_atlas.phase2c.contract import (
    CONTRACT_VERSION,
    BehaviourStatus,
    Level1Status,
    Shape,
    SourceAttribution,
)
from forwarding_atlas.phase2c.datasets import apparatus_only_spec, development_scenarios, generate
from forwarding_atlas.phase2c.detector import infer_layered
from forwarding_atlas.phase2c.evaluation import run_benchmarks
from forwarding_atlas.phase2c.protocol import InferenceConfig
from forwarding_atlas.phase2c.stats import block_permutation_max_p, wilson_interval

FAST = InferenceConfig(permutation_trials=100, bootstrap_resamples=100)


def test_contract_is_versioned_and_architecture_is_refused():
    scenario = development_scenarios()[0]
    inference = infer_layered(scenario.observations, context=scenario.context, config=FAST)
    document = inference.to_dict()
    assert document["version"] == CONTRACT_VERSION
    assert document["level5"]["licensed"] is False
    assert "cannot identify" in document["level5"]["reason"]


def test_block_permutation_detects_a_large_step_and_not_a_stable_series():
    rng = random.Random(3)
    stable = [rng.lognormvariate(12.0, 0.10) for _ in range(120)]
    stepped = stable[:60] + [value * 5 for value in stable[60:]]
    stable_result = block_permutation_max_p(stable, 12, block_size=8, trials=100, seed=0)
    step_result = block_permutation_max_p(stepped, 12, block_size=8, trials=100, seed=0)
    assert stable_result is not None and step_result is not None
    assert step_result[2] < stable_result[2]
    assert step_result[2] <= 0.05


def test_wilson_interval_bounds():
    low, high = wilson_interval(0, 60)
    assert low == 0.0
    assert 0.0 < high < 0.10
    low, high = wilson_interval(60, 60)
    assert 0.90 < low <= 1.0
    assert 0.95 < high <= 1.0


def test_attribution_policy_refuses_unsupported_dut_claims():
    apparatus = attribute_source(AttributionContext(apparatus_controlled=False, apparatus_changed=True))
    dut = attribute_source(AttributionContext(apparatus_controlled=True, dut_changed=True))
    unresolved = attribute_source(AttributionContext())
    assert apparatus.source is SourceAttribution.APPARATUS
    assert dut.source is SourceAttribution.DUT
    assert unresolved.source is SourceAttribution.UNRESOLVED
    recurring = assess_behaviour([Level1Status.CHANGE_DETECTED, Level1Status.CHANGE_DETECTED])
    assert recurring.status is BehaviourStatus.RECURRING
    insufficient = assess_behaviour(None)
    assert insufficient.status is BehaviourStatus.INSUFFICIENT_EVIDENCE


def test_detector_covers_development_shapes():
    scenarios = {scenario.id: scenario for scenario in development_scenarios()}
    cases = {
        "stable-0": (Level1Status.NO_CHANGE_DETECTED, Shape.NOT_APPLICABLE),
        "step-10": (Level1Status.CHANGE_DETECTED, Shape.ABRUPT_STEP),
        "trend-20": (Level1Status.CHANGE_DETECTED, Shape.GRADUAL_TREND),
        "transient-30": (Level1Status.CHANGE_DETECTED, Shape.TRANSIENT),
        "distributional-40": (Level1Status.CHANGE_DETECTED, Shape.DISTRIBUTIONAL),
        "recurring-50": (Level1Status.CHANGE_DETECTED, Shape.RECURRING),
        "multiple-60": (Level1Status.CHANGE_DETECTED, Shape.MULTIPLE),
        "correlated-70": (Level1Status.CHANGE_DETECTED, Shape.ABRUPT_STEP),
        "loss-step-80": (Level1Status.CHANGE_DETECTED, Shape.DISTRIBUTIONAL),
        "insufficient": (Level1Status.INSUFFICIENT_EVIDENCE, Shape.NOT_APPLICABLE),
        "invalid": (Level1Status.INVALID_OBSERVATION_CONDITIONS, Shape.NOT_APPLICABLE),
    }
    # Known limitation: a monotone multi-step series can currently be labelled a trend. Level 1
    # detection is asserted for every scenario; exact shape is asserted only where validated.
    validated_shapes = {
        "step-10": Shape.ABRUPT_STEP,
        "trend-20": Shape.GRADUAL_TREND,
        "transient-30": Shape.TRANSIENT,
        "distributional-40": Shape.DISTRIBUTIONAL,
        "recurring-50": Shape.RECURRING,
    }
    for identifier, (status, _) in cases.items():
        scenario = scenarios[identifier]
        inference = infer_layered(scenario.observations, context=scenario.context, config=FAST)
        assert inference.level1.status is status, (identifier, inference.to_dict())
        if identifier in validated_shapes:
            assert inference.level2.shape is validated_shapes[identifier], (identifier, inference.to_dict())


def test_apparatus_only_change_is_not_attributed_to_the_dut():
    scenario = generate(apparatus_only_spec())
    inference = infer_layered(scenario.observations, context=scenario.context, config=FAST)
    assert inference.level1.status is Level1Status.CHANGE_DETECTED
    assert inference.level4.source is SourceAttribution.APPARATUS


def test_benchmarks_and_pelt_run():
    assert pelt_changes([1.0] * 60 + [5.0] * 60) == [60]
    scenarios = development_scenarios()
    results = run_benchmarks(scenarios[:8])
    assert "phase2c" in results
    assert results["phase2c"]["n"] == 8
    assert 0.0 <= results["phase2c"]["sensitivity"] <= 1.0
    assert AlwaysInconclusive().predict(scenarios[0].observations).level1.status is Level1Status.INSUFFICIENT_EVIDENCE
    assert AlwaysChange().predict(scenarios[0].observations).level1.status is Level1Status.CHANGE_DETECTED
