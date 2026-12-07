"""Run the Phase II-C development benchmark suite and print JSON metrics."""

from __future__ import annotations

import json

from forwarding_atlas.phase2c.benchmarks import (
    AlwaysChange,
    AlwaysInconclusive,
    FrozenPhase2B,
    PeltMeanChange,
    SimpleMedianDetector,
)
from forwarding_atlas.phase2c.datasets import development_scenarios
from forwarding_atlas.phase2c.detector import infer_layered
from forwarding_atlas.phase2c.evaluation import _score_one
from forwarding_atlas.phase2c.protocol import InferenceConfig


class DevelopmentLearner:
    def __init__(self) -> None:
        self.config = InferenceConfig(permutation_trials=100, bootstrap_resamples=100)

    def predict(self, observations, context=None):
        return infer_layered(observations, context=context, config=self.config)


def main() -> None:
    scenarios = development_scenarios()
    learners = {
        "phase2c": DevelopmentLearner(),
        "frozen_phase2b": FrozenPhase2B(),
        "always_inconclusive": AlwaysInconclusive(),
        "always_change": AlwaysChange(),
        "simple_median": SimpleMedianDetector(),
        "pelt": PeltMeanChange(),
    }
    results = {name: _score_one(scenarios, learner) for name, learner in learners.items()}
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
