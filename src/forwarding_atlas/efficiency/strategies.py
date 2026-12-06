"""Selection strategies and a search driver that keeps physical and computational cost apart.

Four strategies select the next stimulus:

* ``exhaustive`` — try stimuli in pool order.
* ``random`` — try stimuli in a seeded random order.
* ``greedy`` — minimise the largest remaining group (worst-case split). This reproduces the
  Phase I learner's selection rule exactly.
* ``information`` — minimise the expected size of the remaining version space, which is the
  information-gain criterion under a uniform prior over hypotheses.

The driver mirrors :meth:`forwarding_atlas.inference.RuleLearner.run` so that the comparison is
against the real learner rather than a reimplementation of it. The greedy policy is checked against
``RuleLearner.run`` by a test: same status and same query sequence on the same inputs.

Cost discipline: a strategy only simulates candidates to decide what to query. Every such simulation
is counted as computational cost, never as physical cost. The only physical cost is what the driver
presents to the observer.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from ..core import Outcome, StimulusSequence
from ..dut import SyntheticDut
from ..inference import (
    GroupMap,
    QueryRecord,
    RuleHypothesis,
    _prediction_groups,
    prediction_sequence_compatible,
)
from .instrumentation import SimulationCost


def _splits(groups: GroupMap, hypothesis_count: int) -> bool:
    return max(len(indices) for _, indices in groups.values()) < hypothesis_count


@dataclass
class VersionSpaceView:
    """What a strategy may look at, and the meter that records what looking costs."""

    hypotheses: Sequence[RuleHypothesis]
    simulators: Sequence[SyntheticDut]
    pool: Sequence[StimulusSequence]
    queried: set[int]
    simulation: SimulationCost

    def unqueried(self) -> list[int]:
        return [index for index in range(len(self.pool)) if index not in self.queried]

    def groups(self, index: int) -> GroupMap:
        size = len(self.hypotheses)
        self.simulation.hypothesis_simulations += size
        self.simulation.choice_simulations += size
        return _prediction_groups(self.hypotheses, self.simulators, self.pool[index])


class SelectionPolicy(Protocol):
    name: str

    def select(self, view: VersionSpaceView) -> tuple[int, GroupMap] | None: ...


class ExhaustivePolicy:
    """Present candidates in pool order, skipping ones that cannot split the version space."""

    name = "exhaustive"

    def select(self, view: VersionSpaceView) -> tuple[int, GroupMap] | None:
        for index in view.unqueried():
            groups = view.groups(index)
            if _splits(groups, len(view.hypotheses)):
                return index, groups
        return None


class RandomPolicy:
    """Present candidates in a reproducibly shuffled order."""

    name = "random"

    def __init__(self, seed: int = 0) -> None:
        self.seed = seed

    def select(self, view: VersionSpaceView) -> tuple[int, GroupMap] | None:
        candidates = view.unqueried()
        random.Random(f"{self.seed}:{len(view.queried)}").shuffle(candidates)
        for index in candidates:
            groups = view.groups(index)
            if _splits(groups, len(view.hypotheses)):
                return index, groups
        return None


class GreedyPolicy:
    """Minimise the largest remaining group, matching the Phase I learner's rule."""

    name = "greedy"

    def select(self, view: VersionSpaceView) -> tuple[int, GroupMap] | None:
        best: tuple[tuple[int, int, int, int], int, GroupMap] | None = None
        for index in view.unqueried():
            groups = view.groups(index)
            largest = max(len(indices) for _, indices in groups.values())
            score = (largest, -len(groups), len(view.pool[index]), index)
            if best is None or score < best[0]:
                best = (score, index, groups)
        if best is None:
            return None
        score, index, groups = best
        if not _splits(groups, len(view.hypotheses)):
            return None
        return index, groups


class InformationPolicy:
    """Minimise the expected size of the remaining version space.

    For a uniform prior over the surviving hypotheses, querying a candidate that partitions them into
    groups of sizes ``sᵢ`` leaves ``Σ sᵢ² / n`` hypotheses in expectation, so this maximises expected
    information gain about hypothesis identity.
    """

    name = "information"

    def select(self, view: VersionSpaceView) -> tuple[int, GroupMap] | None:
        total = len(view.hypotheses)
        best: tuple[tuple[float, int, int], int, GroupMap] | None = None
        for index in view.unqueried():
            groups = view.groups(index)
            expected = sum(len(indices) ** 2 for _, indices in groups.values()) / total
            score = (expected, len(view.pool[index]), index)
            if best is None or score < best[0]:
                best = (score, index, groups)
        if best is None:
            return None
        score, index, groups = best
        if len(groups) <= 1:
            return None
        return index, groups


@dataclass
class SearchOutcome:
    status: str
    remaining: list[RuleHypothesis]
    queries: list[QueryRecord] = field(default_factory=list)
    unknown_observations: int = 0
    validation_checks: int = 0

    @property
    def identified(self) -> RuleHypothesis | None:
        if self.status == "identified" and len(self.remaining) == 1:
            return self.remaining[0]
        return None


def run_search(
    pool: Sequence[StimulusSequence],
    hypotheses: Sequence[RuleHypothesis],
    observer: Any,
    policy: SelectionPolicy,
    simulation: SimulationCost,
    max_queries: int = 12,
) -> SearchOutcome:
    """Run a version-space search under ``policy``.

    The loop, the validation fallback and the stopping rules are the same as the Phase I learner's;
    only the selection of the next stimulus changes.
    """

    pool = list(pool)
    remaining = list(hypotheses)
    simulators = [SyntheticDut(item.to_config(), record_events=False) for item in remaining]
    queries: list[QueryRecord] = []
    unknown_total = 0
    validation_checks = 0
    queried: set[int] = set()

    while True:
        if not remaining:
            return SearchOutcome("inconsistent", [], queries, unknown_total, validation_checks)
        if len(remaining) == 1:
            valid, records, unknown = _validate(remaining[0], queried, pool, observer, simulation)
            queries.extend(records)
            unknown_total += unknown
            validation_checks += len(records)
            return SearchOutcome(
                "identified" if valid else "inconsistent",
                remaining if valid else [],
                queries,
                unknown_total,
                validation_checks,
            )
        if len(queries) >= max_queries:
            return SearchOutcome("budget-exhausted", remaining, queries, unknown_total, validation_checks)

        view = VersionSpaceView(remaining, simulators, pool, queried, simulation)
        choice = policy.select(view)
        if choice is None:
            return SearchOutcome("ambiguous", remaining, queries, unknown_total, validation_checks)
        index, groups = choice
        queried.add(index)

        candidate = pool[index]
        before = len(remaining)
        observer.reset()
        actual = observer.execute_sequence(candidate)
        unknown_count = sum(1 for item in actual if item.outcome is Outcome.UNKNOWN)
        unknown_total += unknown_count

        next_indices: list[int] = []
        for prediction, indices in groups.values():
            if prediction_sequence_compatible(prediction, actual):
                next_indices.extend(indices)
        next_indices = sorted(set(next_indices))
        queries.append(
            QueryRecord(
                candidate_index=index,
                stimuli=candidate,
                actual=actual,
                remaining_before=before,
                remaining_after=len(next_indices),
                unknown_count=unknown_count,
            )
        )
        remaining = [remaining[item] for item in next_indices]
        simulators = [simulators[item] for item in next_indices]


def _validate(
    hypothesis: RuleHypothesis,
    queried: set[int],
    pool: Sequence[StimulusSequence],
    observer: Any,
    simulation: SimulationCost,
) -> tuple[bool, list[QueryRecord], int]:
    """Confirm the sole survivor against every unqueried candidate, as the learner does."""

    simulator = SyntheticDut(hypothesis.to_config(), record_events=False)
    records: list[QueryRecord] = []
    unknown_total = 0
    for index, candidate in enumerate(pool):
        if index in queried:
            continue
        simulation.hypothesis_simulations += 1
        simulation.validation_simulations += 1
        simulator.reset()
        predicted = simulator.execute_sequence(candidate)
        observer.reset()
        actual = observer.execute_sequence(candidate)
        unknown_count = sum(1 for item in actual if item.outcome is Outcome.UNKNOWN)
        unknown_total += unknown_count
        compatible = prediction_sequence_compatible(predicted, actual)
        records.append(
            QueryRecord(
                candidate_index=index,
                stimuli=candidate,
                actual=actual,
                remaining_before=1,
                remaining_after=1 if compatible else 0,
                unknown_count=unknown_count,
                phase="validation",
            )
        )
        if not compatible:
            return False, records, unknown_total
    return True, records, unknown_total


def policies(seed: int = 0) -> tuple[SelectionPolicy, ...]:
    return (
        ExhaustivePolicy(),
        RandomPolicy(seed=seed),
        GreedyPolicy(),
        InformationPolicy(),
    )
