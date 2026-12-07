"""Trial-level scoring and benchmark comparison for Phase II-C."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .attribution import AttributionContext
from .benchmarks import AlwaysChange, AlwaysInconclusive, FrozenPhase2B, PeltMeanChange, SimpleMedianDetector
from .contract import Level1Status, Shape, SourceAttribution
from .datasets import Scenario, development_scenarios
from .detector import infer_layered
from .stats import wilson_interval


class Phase2CLearner:
    def predict(self, observations, context: AttributionContext | None = None):
        return infer_layered(observations, context=context)


def _score_one(scenarios: Sequence[Scenario], learner: Any) -> dict[str, Any]:
    tp = fn = tn = fp = 0
    abstain_positive = abstain_negative = 0
    shape_correct = shape_total = 0
    unsupported = 0
    for scenario in scenarios:
        inference = learner.predict(scenario.observations, context=scenario.context)
        observed = inference.level1.status
        if scenario.expected_status is Level1Status.CHANGE_DETECTED:
            if observed is Level1Status.CHANGE_DETECTED:
                tp += 1
                if scenario.expected_shape is not Shape.NOT_APPLICABLE:
                    shape_total += 1
                    if inference.level2.shape is scenario.expected_shape:
                        shape_correct += 1
            elif observed is Level1Status.NO_CHANGE_DETECTED:
                fn += 1
            else:
                abstain_positive += 1
        elif scenario.expected_status is Level1Status.NO_CHANGE_DETECTED:
            if observed is Level1Status.NO_CHANGE_DETECTED:
                tn += 1
            elif observed is Level1Status.CHANGE_DETECTED:
                fp += 1
            else:
                abstain_negative += 1
        if inference.level4.source is SourceAttribution.DUT and not (
            scenario.context.dut_changed and scenario.context.apparatus_controlled
        ):
            unsupported += 1
    positives = tp + fn + abstain_positive
    negatives = tn + fp + abstain_negative
    sensitivity = tp / positives if positives else 0.0
    fpr = fp / negatives if negatives else 0.0
    sensitivity_ci = wilson_interval(tp, positives)
    fpr_ci = wilson_interval(fp, negatives)
    return {
        "n": len(scenarios),
        "positives": positives,
        "negatives": negatives,
        "tp": tp,
        "fn": fn,
        "tn": tn,
        "fp": fp,
        "abstain_positive": abstain_positive,
        "abstain_negative": abstain_negative,
        "sensitivity": round(sensitivity, 4),
        "sensitivity_ci": [round(value, 4) for value in sensitivity_ci],
        "conditional_sensitivity": round(tp / (tp + fn), 4) if tp + fn else 0.0,
        "false_positive_rate": round(fpr, 4),
        "false_positive_ci": [round(value, 4) for value in fpr_ci],
        "specificity": round(tn / negatives, 4) if negatives else 0.0,
        "abstention_rate": round((abstain_positive + abstain_negative) / max(1, len(scenarios)), 4),
        "detection_coverage": round((tp + fp) / max(1, len(scenarios)), 4),
        "shape_accuracy": round(shape_correct / shape_total, 4) if shape_total else None,
        "unsupported_dut_attributions": unsupported,
    }


def run_benchmarks(scenarios: Sequence[Scenario] | None = None) -> dict[str, Any]:
    scenarios = list(scenarios or development_scenarios())
    learners = {
        "phase2c": Phase2CLearner(),
        "frozen_phase2b": FrozenPhase2B(),
        "always_inconclusive": AlwaysInconclusive(),
        "always_change": AlwaysChange(),
        "simple_median": SimpleMedianDetector(),
        "pelt": PeltMeanChange(),
    }
    return {name: _score_one(scenarios, learner) for name, learner in learners.items()}
