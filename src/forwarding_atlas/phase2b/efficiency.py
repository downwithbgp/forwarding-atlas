"""Experimental efficiency: six ways to validate a candidate, and what each one guarantees.

The Phase II-A learner ends every search with an *exhaustive* validation pass: the sole survivor is
tested against every unqueried stimulus in the pool. That is the safest rule available and it is also
the most expensive one. This module compares five alternatives against it on the same frozen
hypothesis class, pool and hidden devices:

``exhaustive``
    Test every unqueried stimulus. Universal over the pool, silent about everything outside it.

``random``
    Test a fixed random sample of ``k`` held-out stimuli. A rate bound, not a correctness proof.

``adaptive``
    Search for a counterexample, most behaviourally novel stimulus first. Still exhaustive in the
    worst case; it only saves measurement when a counterexample is actually found early.

``coverage``
    Cover every stimulus category in a declared feature model. The guarantee is conditional on the
    model: an unmodelled category is invisible.

``risk-bounded``
    Stop when a one-sided upper confidence bound on the counterexample rate falls below a threshold.
    Probabilistic and dependent on the sampling assumptions; it is not universal behavioural
    correctness.

``cost-aware``
    Test the cheapest stimuli first until a stimulus budget is spent. The bound is on cost only; the
    decision to accept a survivor at the budget carries no correctness guarantee.

Two failure modes are measured, not assumed away:

* **false acceptance** — a hypothesis is accepted although the pool contains a stimulus on which it
  differs from the true device. In the misspecified scenarios every acceptance is also a model-class
  overclaim, because the true device is outside the hypothesis class.
* **false ambiguity** — the approach stops with survivors although the pool contains a stimulus that
  would split them or refute them all. This is the set-valued version of the selector defect fixed in
  p2b_02: an experiment that refutes every survivor is not a split, and a rule that only looks for
  splits will never ask it.

The learning phase is held fixed and shared by all six approaches, so the comparison isolates
validation. Hypothesis predictions are memoised in a deterministic table; ``predictions`` counts how
many table entries each approach had to consult, which is the computational cost this comparison is
about. Table construction is reported separately and is not charged to any approach.
"""

from __future__ import annotations

import random
import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ..core import StimulusSequence
from ..dut import SyntheticDut, SyntheticDutConfig
from ..efficiency.instrumentation import CountingObserver
from ..experiments import candidate_pool
from ..inference import ObservationSignatureSequence, RuleHypothesis, core_hypotheses, sequence_signature

# ---------------------------------------------------------------------------
# Prediction table: deterministic memoisation of hypothesis behaviour.


class PredictionTable:
    """Every hypothesis's observation signature on every pool stimulus, computed once."""

    def __init__(self, hypotheses: list[RuleHypothesis], pool: list[StimulusSequence]) -> None:
        self.hypotheses = list(hypotheses)
        self.pool = list(pool)
        self.signatures: list[list[ObservationSignatureSequence]] = []
        for hypothesis in self.hypotheses:
            simulator = SyntheticDut(hypothesis.to_config(), record_events=False)
            row: list[ObservationSignatureSequence] = []
            for candidate in self.pool:
                simulator.reset()
                row.append(sequence_signature(simulator.execute_sequence(candidate)))
            self.signatures.append(row)
        self.setup_predictions = len(self.hypotheses) * len(self.pool)

    def signature(self, hypothesis_index: int, candidate_index: int) -> ObservationSignatureSequence:
        return self.signatures[hypothesis_index][candidate_index]


def true_signatures(config: SyntheticDutConfig, pool: list[StimulusSequence]) -> list[ObservationSignatureSequence]:
    """What the true device does on every stimulus in the pool. Evaluator side only."""

    device = SyntheticDut(config, record_events=False)
    result: list[ObservationSignatureSequence] = []
    for candidate in pool:
        device.reset()
        result.append(sequence_signature(device.execute_sequence(candidate)))
    return result


def equivalence_class(table: PredictionTable, observations: list[ObservationSignatureSequence]) -> list[int]:
    """Hypotheses that match the true device on every stimulus in the pool.

    A singleton class means the pool identifies the device's behaviour within the hypothesis class.
    An empty class means the true device is outside the class on this pool. A class larger than one
    means the pool cannot distinguish those hypotheses, so accepting one of them as unique would be
    an overclaim.
    """

    return [
        index
        for index, row in enumerate(table.signatures)
        if all(signature == observed for signature, observed in zip(row, observations, strict=True))
    ]


# ---------------------------------------------------------------------------
# Learning phase, held fixed across approaches.


@dataclass(slots=True)
class LearningOutcome:
    survivors: list[int]
    queried: set[int]
    queries: list[int]
    stimuli: int
    resets: int
    predictions: int
    cause: str

    @property
    def survivor_count(self) -> int:
        return len(self.survivors)


def learn(
    table: PredictionTable,
    observations: list[ObservationSignatureSequence],
    order: list[int],
    observer: CountingObserver,
    max_queries: int = 12,
) -> LearningOutcome:
    """Greedy worst-case splitting, exactly as the Phase II-A learner does it.

    Unanimous candidates are never selected, because they cannot split the version space. That is the
    defect: a unanimous candidate can refute every survivor at once. The validation phase is where
    that possibility is examined.
    """

    remaining = list(range(len(table.hypotheses)))
    queried: set[int] = set()
    queries: list[int] = []
    predictions = 0
    cause = "no-split"

    while len(remaining) > 1 and len(queries) < max_queries:
        best: tuple[tuple[int, int, int, int], int, dict[ObservationSignatureSequence, list[int]]] | None = None
        for candidate_index in order:
            if candidate_index in queried:
                continue
            groups: dict[ObservationSignatureSequence, list[int]] = {}
            for hypothesis_index in remaining:
                signature = table.signature(hypothesis_index, candidate_index)
                groups.setdefault(signature, []).append(hypothesis_index)
            predictions += len(remaining)
            largest = max(len(members) for members in groups.values())
            score = (largest, -len(groups), len(table.pool[candidate_index]), candidate_index)
            if best is None or score < best[0]:
                best = (score, candidate_index, groups)
        if best is None:
            cause = "no-candidates"
            break
        score, candidate_index, groups = best
        if score[0] >= len(remaining):
            cause = "no-split"
            break
        queried.add(candidate_index)
        observer.reset()
        actual = sequence_signature(observer.execute_sequence(table.pool[candidate_index]))
        assert actual == observations[candidate_index]
        remaining = sorted(groups.get(actual, []))
        queries.append(candidate_index)

    if not remaining:
        cause = "refuted-during-learning"
    elif len(remaining) == 1:
        cause = "singleton"
    return LearningOutcome(
        survivors=remaining,
        queried=queried,
        queries=queries,
        stimuli=observer.cost.stimuli,
        resets=observer.cost.resets,
        predictions=predictions,
        cause=cause,
    )


# ---------------------------------------------------------------------------
# Validation outcomes.


@dataclass(slots=True)
class ValidationOutcome:
    approach: str
    status: str
    cause: str
    survivors: tuple[int, ...]
    accepted: int | None
    tested: tuple[int, ...]
    untested: tuple[int, ...]
    stimuli: int
    resets: int
    simulations: int
    counterexamples: int
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "approach": self.approach,
            "status": self.status,
            "cause": self.cause,
            "accepted": self.accepted,
            "survivors": list(self.survivors),
            "tested": list(self.tested),
            "untested": list(self.untested),
            "stimuli": self.stimuli,
            "resets": self.resets,
            "simulations": self.simulations,
            "counterexamples": self.counterexamples,
            "notes": list(self.notes),
        }


class ValidationSetup:
    """Mutable state shared by one validation run. The observer is fresh per approach."""

    def __init__(
        self,
        table: PredictionTable,
        observations: list[ObservationSignatureSequence],
        order: list[int],
        survivors: list[int],
        queried: set[int],
        observer: CountingObserver,
    ) -> None:
        self.table = table
        self.observations = observations
        self.order = list(order)
        self.survivors = list(survivors)
        self.queried = set(queried)
        self.observer = observer
        self.tested: list[int] = []
        self.simulations = 0
        self.counterexamples = 0

    def unqueried(self) -> list[int]:
        return [index for index in self.order if index not in self.queried]

    def test(self, candidate_index: int) -> bool:
        """Query one candidate and eliminate survivors inconsistent with the observation.

        Returns whether at least one survivor was eliminated. A singleton eliminated here is a
        counterexample; eliminating every survivor refutes the whole class.
        """

        predictions = [
            (hypothesis_index, self.table.signature(hypothesis_index, candidate_index))
            for hypothesis_index in self.survivors
        ]
        self.simulations += len(predictions)
        self.observer.reset()
        actual = sequence_signature(self.observer.execute_sequence(self.table.pool[candidate_index]))
        assert actual == self.observations[candidate_index]
        survivors = [hypothesis_index for hypothesis_index, signature in predictions if signature == actual]
        if len(survivors) < len(self.survivors):
            self.counterexamples += 1
        self.survivors = survivors
        self.tested.append(candidate_index)
        self.queried.add(candidate_index)
        return len(survivors) < len(predictions)


def _finish(setup: ValidationSetup, approach: str, cause: str, notes: list[str] | None = None) -> ValidationOutcome:
    untested = [index for index in setup.order if index not in setup.queried]
    if not setup.survivors:
        status = "refuted"
    elif len(setup.survivors) == 1:
        status = "accepted"
    else:
        status = "ambiguous"
    accepted = setup.survivors[0] if status == "accepted" else None
    return ValidationOutcome(
        approach=approach,
        status=status,
        cause=cause,
        survivors=tuple(setup.survivors),
        accepted=accepted,
        tested=tuple(setup.tested),
        untested=tuple(untested),
        stimuli=setup.observer.cost.stimuli,
        resets=setup.observer.cost.resets,
        simulations=setup.simulations,
        counterexamples=setup.counterexamples,
        notes=list(notes or []),
    )


# ---------------------------------------------------------------------------
# The six approaches.


def validate_exhaustive(setup: ValidationSetup, *, seed: int = 0) -> ValidationOutcome:
    """Test every unqueried stimulus in pool order; stop when the class is refuted."""

    for candidate_index in setup.unqueried():
        if setup.test(candidate_index) and not setup.survivors:
            return _finish(setup, "exhaustive", "refuted-by-counterexample")
    if not setup.survivors:
        return _finish(setup, "exhaustive", "refuted-by-counterexample")
    if len(setup.survivors) == 1:
        return _finish(setup, "exhaustive", "pool-exhausted")
    return _finish(setup, "exhaustive", "pool-exhausted-ambiguous")


def validate_random(setup: ValidationSetup, *, sample_size: int = 5, seed: int = 0) -> ValidationOutcome:
    """Test a fixed-size uniform sample without replacement.

    Assumes the pool is an exchangeable population of stimuli and a counterexample is a property of a
    stimulus. Under those assumptions, zero mismatches in ``k`` draws gives a one-sided 95 % upper
    bound of ``1 - 0.05 ** (1 / k)`` on the counterexample rate. It does not prove that a
    counterexample is absent, and it says nothing about stimuli outside the pool.
    """

    candidates = setup.unqueried()
    rng = random.Random(f"random:{seed}")
    rng.shuffle(candidates)
    for candidate_index in candidates[:sample_size]:
        setup.test(candidate_index)
        if not setup.survivors:
            return _finish(setup, "random", "refuted-by-counterexample")
    k = len(setup.tested)
    upper = 1.0 - 0.05 ** (1.0 / k) if k else 1.0
    return _finish(
        setup,
        "random",
        "sample-complete",
        notes=[f"k={k}; one-sided 95% upper bound on the counterexample rate is {upper:.3f}"],
    )


def validate_adaptive(setup: ValidationSetup, *, seed: int = 0) -> ValidationOutcome:
    """Search for a counterexample, most behaviourally novel stimulus first.

    Novelty is the number of declared feature tags in a candidate that no already-queried candidate
    exercised. The search remains complete over the pool: when no counterexample is found it tests
    every remaining stimulus, so it costs at least as much as exhaustive validation. Its saving comes
    only from stopping early on a refutation.
    """

    while True:
        candidates = setup.unqueried()
        if not candidates:
            break
        covered = _covered_tags(setup.table.pool, setup.queried)
        candidate_index = max(
            candidates,
            key=lambda index: (
                len(_tags(setup.table.pool[index]) - covered),
                -len(setup.table.pool[index]),
                -index,
            ),
        )
        setup.test(candidate_index)
        if not setup.survivors:
            return _finish(setup, "adaptive", "refuted-by-counterexample")
    return _finish(setup, "adaptive", "pool-exhausted")


def validate_coverage(setup: ValidationSetup, *, seed: int = 0) -> ValidationOutcome:
    """Test a greedy cover of every feature tag not already exercised.

    The guarantee is conditional on the feature model. A behaviour the model does not tag is
    invisible to coverage, however many stimuli are tested.
    """

    uncovered = _uncovered_tags(setup.table.pool, setup.queried)
    remaining = set(setup.unqueried())
    plan: list[int] = []
    while uncovered and remaining:
        candidate_index = max(
            remaining,
            key=lambda index: (
                len(_tags(setup.table.pool[index]) & uncovered),
                -len(setup.table.pool[index]),
                -index,
            ),
        )
        gained = _tags(setup.table.pool[candidate_index]) & uncovered
        if not gained:
            break
        plan.append(candidate_index)
        uncovered -= gained
        remaining.discard(candidate_index)
    for candidate_index in plan:
        setup.test(candidate_index)
        if not setup.survivors:
            return _finish(setup, "coverage", "refuted-by-counterexample")
    return _finish(
        setup,
        "coverage",
        "coverage-complete",
        notes=[f"covered {len(plan)} stimuli; {len(uncovered)} tags remained uncovered"],
    )


def validate_risk_bounded(
    setup: ValidationSetup, *, risk_threshold: float = 0.35, alpha: float = 0.05, seed: int = 0
) -> ValidationOutcome:
    """Stop when a one-sided upper confidence bound on the counterexample rate is low enough.

    The bound is ``1 - alpha ** (1 / n)`` after ``n`` clean tests, the Clopper-Pearson zero-failure
    bound. It assumes independent, exchangeable draws. Sampling without replacement from a finite pool
    is not independent, but the binomial bound is conservative for that case, so the stated risk is an
    upper bound under the model rather than a claim of universal correctness.
    """

    candidates = setup.unqueried()
    rng = random.Random(f"risk:{seed}")
    rng.shuffle(candidates)
    for candidate_index in candidates:
        setup.test(candidate_index)
        if not setup.survivors:
            return _finish(setup, "risk-bounded", "refuted-by-counterexample")
        n = len(setup.tested)
        upper = 1.0 - alpha ** (1.0 / n) if n else 1.0
        if upper <= risk_threshold and len(setup.survivors) == 1:
            return _finish(
                setup,
                "risk-bounded",
                "risk-below-threshold",
                notes=[f"n={n}; one-sided {1 - alpha:.0%} upper bound {upper:.3f} <= {risk_threshold:.2f}"],
            )
    upper = 1.0 - alpha ** (1.0 / len(setup.tested)) if setup.tested else 1.0
    return _finish(
        setup,
        "risk-bounded",
        "pool-exhausted",
        notes=[f"pool exhausted after {len(setup.tested)} tests; bound not reached ({upper:.3f})"],
    )


def validate_cost_aware(setup: ValidationSetup, *, stimulus_budget: int = 10, seed: int = 0) -> ValidationOutcome:
    """Test the cheapest stimuli first until the stimulus budget is spent.

    Selection is cost-only. After the learning phase every remaining candidate is unanimous among the
    survivors, so no candidate can split them and there is no information gain to trade against cost.
    The stopping rule bounds measurement, not error: accepting a survivor at the budget is a budgeted
    decision with no correctness or confidence guarantee.
    """

    spent = 0
    for candidate_index in sorted(setup.unqueried(), key=lambda index: (len(setup.table.pool[index]), index)):
        cost = len(setup.table.pool[candidate_index])
        if spent + cost > stimulus_budget:
            break
        spent += cost
        setup.test(candidate_index)
        if not setup.survivors:
            return _finish(setup, "cost-aware", "refuted-by-counterexample")
    return _finish(
        setup,
        "cost-aware",
        "budget-spent" if len(setup.survivors) == 1 else "budget-spent-ambiguous",
        notes=[f"budget {stimulus_budget} stimuli; spent {spent}; {len(setup.tested)} candidates tested"],
    )


# ---------------------------------------------------------------------------
# Feature model for coverage and adaptive novelty.


def _tags(candidate: StimulusSequence) -> set[str]:
    """Declared stimulus features. This is the coverage model, and its limits are the guarantee's."""

    tags: set[str] = {f"length:{min(len(candidate), 3)}"}
    flows: set[tuple[Any, ...]] = set()
    for stimulus in candidate:
        document = stimulus.to_dict()
        kind = str(document.get("kind", ""))
        if "advance" in kind:
            tags.add("control:advance-time")
            continue
        if "offload" in kind:
            tags.add("control:offload-change")
            continue
        packet = document.get("packet")
        if not isinstance(packet, dict):
            tags.add(f"control:{kind}")
            continue
        tags.add(f"protocol:{packet.get('protocol', 'unknown')}")
        frame_len = int(packet.get("frame_len", 0))
        if frame_len >= 1518:
            tags.add("frame:max")
        elif frame_len >= 1000:
            tags.add("frame:large")
        else:
            tags.add("frame:small")
        if packet.get("fragmented"):
            tags.add("flag:fragmented")
        if packet.get("vlan_tags"):
            tags.add("flag:vlan")
        if packet.get("extension_headers"):
            tags.add("flag:extension-headers")
        if packet.get("srv6"):
            tags.add("flag:srv6")
        if packet.get("vxlan"):
            tags.add("flag:vxlan")
        payload_tag = str(packet.get("payload_tag", "default"))
        if payload_tag != "default":
            tags.add(f"payload:{payload_tag}")
        flows.add(
            (
                packet.get("src_addr"),
                packet.get("dst_addr"),
                packet.get("src_port"),
                packet.get("dst_port"),
            )
        )
    if len(flows) > 1:
        tags.add("flows:multiple")
    return tags


def _covered_tags(pool: list[StimulusSequence], queried: set[int]) -> set[str]:
    covered: set[str] = set()
    for index in queried:
        covered |= _tags(pool[index])
    return covered


def _uncovered_tags(pool: list[StimulusSequence], queried: set[int]) -> set[str]:
    present: set[str] = set()
    for index in range(len(pool)):
        present |= _tags(pool[index])
    return present - _covered_tags(pool, queried)


# ---------------------------------------------------------------------------
# Scenario comparison.


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    description: str
    pool_id: str
    true_config: SyntheticDutConfig
    in_class: bool
    note: str


def _misspecified_config() -> SyntheticDutConfig:
    base = core_hypotheses()[512].to_config().to_dict()
    return SyntheticDutConfig(**{**base, "payload_dependent": True})


def scenarios() -> tuple[Scenario, ...]:
    hypotheses = core_hypotheses()
    return (
        Scenario(
            id="identifiable",
            description="In-class device the pool identifies uniquely",
            pool_id="baseline",
            true_config=hypotheses[512].to_config(),
            in_class=True,
            note="positive control: validation should accept the true hypothesis",
        ),
        Scenario(
            id="ambiguous",
            description="In-class device with two pool-equivalent hypotheses",
            pool_id="ambiguous",
            true_config=hypotheses[0].to_config(),
            in_class=True,
            note="the pool cannot separate allow_srv6; ambiguity is the correct answer",
        ),
        Scenario(
            id="misspecified",
            description="Payload-dependent drop outside the hypothesis class",
            pool_id="baseline",
            true_config=_misspecified_config(),
            in_class=False,
            note="learning narrows to a singleton that the last stimulus refutes",
        ),
        Scenario(
            id="refute-all-survivors",
            description="Misspecified device that leaves two survivors after learning",
            pool_id="ambiguous",
            true_config=_misspecified_config(),
            in_class=False,
            note="a unanimous stimulus can refute both survivors; splitting alone cannot",
        ),
    )


# ---------------------------------------------------------------------------
# The six primary approaches.


@dataclass(frozen=True, slots=True)
class ApproachSpec:
    name: str
    guarantee: str
    assumptions: tuple[str, ...]
    run: Callable[..., ValidationOutcome]


def primary_approaches() -> tuple[ApproachSpec, ...]:
    return (
        ApproachSpec(
            name="exhaustive",
            guarantee="A sole survivor is behaviourally equivalent to the true device on every stimulus in the pool.",
            assumptions=("deterministic observations", "the pool is the input space of interest"),
            run=validate_exhaustive,
        ),
        ApproachSpec(
            name="random",
            guarantee=(
                "Zero mismatches in k draws give a one-sided 95% upper bound of "
                "1-0.05**(1/k) on the counterexample rate."
            ),
            assumptions=(
                "uniform sampling from the pool",
                "exchangeable stimuli",
                "a counterexample is visible as a mismatch",
            ),
            run=validate_random,
        ),
        ApproachSpec(
            name="adaptive",
            guarantee="Complete over the pool, like exhaustive, but stops early when a counterexample is found.",
            assumptions=(
                "the feature model ranks novel behaviour usefully",
                "a counterexample is visible as a mismatch",
            ),
            run=validate_adaptive,
        ),
        ApproachSpec(
            name="coverage",
            guarantee="Every tag in the declared feature model is exercised at least once.",
            assumptions=(
                "the feature model covers the behaviours that matter",
                "a counterexample in an unmodelled category is invisible",
            ),
            run=validate_coverage,
        ),
        ApproachSpec(
            name="risk-bounded",
            guarantee="After n clean tests, a one-sided 95% upper bound on the counterexample rate is 1-0.05**(1/n).",
            assumptions=("independent exchangeable draws", "the bound is a rate, not universal correctness"),
            run=validate_risk_bounded,
        ),
        ApproachSpec(
            name="cost-aware",
            guarantee="Total stimulus cost does not exceed the declared budget.",
            assumptions=("a cost bound is the only guarantee", "acceptance at the budget carries no correctness claim"),
            run=validate_cost_aware,
        ),
    )


# ---------------------------------------------------------------------------
# One trial and the aggregate comparison.


def _setup_for(
    table: PredictionTable,
    observations: list[ObservationSignatureSequence],
    order: list[int],
    learning: LearningOutcome,
    device: SyntheticDut,
) -> ValidationSetup:
    return ValidationSetup(
        table=table,
        observations=observations,
        order=order,
        survivors=learning.survivors,
        queried=learning.queried,
        observer=CountingObserver(device),
    )


def _witnesses(
    table: PredictionTable,
    observations: list[ObservationSignatureSequence],
    survivors: list[int],
    unqueried: list[int],
) -> tuple[list[int], list[int]]:
    """Evaluator-side ground truth: candidates that could split or refute the survivors."""

    separation: list[int] = []
    refutation: list[int] = []
    for candidate_index in unqueried:
        predictions = [table.signature(hypothesis_index, candidate_index) for hypothesis_index in survivors]
        if len(set(predictions)) > 1:
            separation.append(candidate_index)
        elif predictions and predictions[0] != observations[candidate_index]:
            refutation.append(candidate_index)
    return separation, refutation


def _metric_row(
    scenario: Scenario,
    approach: ApproachSpec,
    learning: LearningOutcome,
    outcome: ValidationOutcome,
    equivalence: list[int],
    separation: list[int],
    refutation: list[int],
    order: list[int],
) -> dict[str, Any]:
    accepted = outcome.accepted
    false_acceptance = outcome.status == "accepted" and (accepted not in equivalence)
    model_class_overclaim = outcome.status == "accepted" and not scenario.in_class
    false_ambiguity = outcome.status == "ambiguous" and bool(separation or refutation)
    correct_ambiguity = outcome.status == "ambiguous" and not false_ambiguity
    return {
        "scenario": scenario.id,
        "approach": approach.name,
        "status": outcome.status,
        "cause": outcome.cause,
        "accepted": accepted,
        "accepted_correct": accepted is not None and accepted in equivalence,
        "false_acceptance": false_acceptance,
        "model_class_overclaim": model_class_overclaim,
        "false_ambiguity": false_ambiguity,
        "correct_ambiguity": correct_ambiguity,
        "counterexample_found": outcome.counterexamples > 0,
        "stimuli": outcome.stimuli,
        "resets": outcome.resets,
        "simulations": outcome.simulations,
        "tested": len(outcome.tested),
        "untested": len(outcome.untested),
        "unqueried": len(order) - len(learning.queried),
        "learning_stimuli": learning.stimuli,
        "learning_predictions": learning.predictions,
        "survivors_after_learning": learning.survivor_count,
    }


def run_trial(
    scenario: Scenario, table: PredictionTable, observations: list[ObservationSignatureSequence], seed: int
) -> dict[str, Any]:
    order = list(range(len(table.pool)))
    random.Random(f"trial:{scenario.id}:{seed}").shuffle(order)

    learning_observer = CountingObserver(SyntheticDut(scenario.true_config, record_events=False))
    learning = learn(table, observations, order, learning_observer)
    equivalence = equivalence_class(table, observations)
    unqueried = [index for index in order if index not in learning.queried]
    separation, refutation = _witnesses(table, observations, learning.survivors, unqueried)

    rows: list[dict[str, Any]] = []
    for approach in primary_approaches():
        device = SyntheticDut(scenario.true_config, record_events=False)
        setup = _setup_for(table, observations, order, learning, device)
        outcome = approach.run(setup, seed=seed)
        rows.append(_metric_row(scenario, approach, learning, outcome, equivalence, separation, refutation, order))
    return {
        "scenario": scenario.id,
        "seed": seed,
        "learning": {
            "queries": len(learning.queries),
            "survivors": learning.survivor_count,
            "cause": learning.cause,
            "stimuli": learning.stimuli,
            "resets": learning.resets,
            "predictions": learning.predictions,
        },
        "equivalence_class_size": len(equivalence),
        "unqueried": len(unqueried),
        "separation_witnesses": len(separation),
        "refutation_witnesses": len(refutation),
        "rows": rows,
    }


def _distribution(values: list[float]) -> dict[str, float]:
    if not values:
        return {"mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0}
    return {
        "mean": round(statistics.fmean(values), 3),
        "median": round(statistics.median(values), 3),
        "min": round(min(values), 3),
        "max": round(max(values), 3),
    }


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    trials = len(rows)
    statuses: dict[str, int] = {}
    for row in rows:
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1

    def rate(key: str) -> float:
        return round(sum(1 for row in rows if row[key]) / trials, 4) if trials else 0.0

    return {
        "trials": trials,
        "status_counts": statuses,
        "accepted_rate": round(statuses.get("accepted", 0) / trials, 4),
        "refuted_rate": round(statuses.get("refuted", 0) / trials, 4),
        "ambiguous_rate": round(statuses.get("ambiguous", 0) / trials, 4),
        "accepted_correct_rate": rate("accepted_correct"),
        "false_acceptance_rate": rate("false_acceptance"),
        "model_class_overclaim_rate": rate("model_class_overclaim"),
        "false_ambiguity_rate": rate("false_ambiguity"),
        "correct_ambiguity_rate": rate("correct_ambiguity"),
        "counterexample_discovery_rate": rate("counterexample_found"),
        "stimuli": _distribution([row["stimuli"] for row in rows]),
        "resets": _distribution([row["resets"] for row in rows]),
        "simulations": _distribution([row["simulations"] for row in rows]),
        "tested": _distribution([row["tested"] for row in rows]),
        "untested": _distribution([row["untested"] for row in rows]),
    }


def compare(trials: int = 20) -> dict[str, Any]:
    """Run every scenario and approach over paired trials."""

    approach_specs = primary_approaches()
    scenario_specs = scenarios()
    pool_cache: dict[str, PredictionTable] = {}
    observations_cache: dict[str, list[ObservationSignatureSequence]] = {}

    trial_rows: list[dict[str, Any]] = []
    per_scenario_approach: dict[str, dict[str, Any]] = {}
    learning_summary: dict[str, Any] = {}
    setup_predictions = 0

    for scenario in scenario_specs:
        if scenario.pool_id not in pool_cache:
            pool = candidate_pool(scenario.pool_id)
            table = PredictionTable(core_hypotheses(), pool)
            pool_cache[scenario.pool_id] = table
            setup_predictions += table.setup_predictions
        if scenario.id not in observations_cache:
            observations_cache[scenario.id] = true_signatures(scenario.true_config, pool_cache[scenario.pool_id].pool)
        table = pool_cache[scenario.pool_id]
        observations = observations_cache[scenario.id]
        scenario_trials = [run_trial(scenario, table, observations, seed) for seed in range(trials)]
        trial_rows.extend(scenario_trials)
        per_scenario_approach[scenario.id] = {}
        for spec in approach_specs:
            rows = [row for trial in scenario_trials for row in trial["rows"] if row["approach"] == spec.name]
            per_scenario_approach[scenario.id][spec.name] = _aggregate(rows)
        learning_summary[scenario.id] = {
            "queries": _distribution([trial["learning"]["queries"] for trial in scenario_trials]),
            "survivors": _distribution([trial["learning"]["survivors"] for trial in scenario_trials]),
            "stimuli": _distribution([trial["learning"]["stimuli"] for trial in scenario_trials]),
            "resets": _distribution([trial["learning"]["resets"] for trial in scenario_trials]),
            "predictions": _distribution([trial["learning"]["predictions"] for trial in scenario_trials]),
            "equivalence_class_size": scenario_trials[0]["equivalence_class_size"] if scenario_trials else 0,
            "unqueried": _distribution([trial["unqueried"] for trial in scenario_trials]),
            "refutation_witnesses": _distribution([trial["refutation_witnesses"] for trial in scenario_trials]),
        }

    return {
        "schema_version": "0.1.0",
        "scenario_count": len(scenario_specs),
        "trial_count": trials,
        "setup_predictions": setup_predictions,
        "scenarios": [
            {
                "id": scenario.id,
                "description": scenario.description,
                "pool_id": scenario.pool_id,
                "in_class": scenario.in_class,
                "note": scenario.note,
            }
            for scenario in scenario_specs
        ],
        "approaches": {
            spec.name: {"guarantee": spec.guarantee, "assumptions": list(spec.assumptions)} for spec in approach_specs
        },
        "learning": learning_summary,
        "per_scenario_approach": per_scenario_approach,
        "trials": [
            {
                "scenario": trial["scenario"],
                "seed": trial["seed"],
                "learning": trial["learning"],
                "equivalence_class_size": trial["equivalence_class_size"],
                "unqueried": trial["unqueried"],
                "separation_witnesses": trial["separation_witnesses"],
                "refutation_witnesses": trial["refutation_witnesses"],
                "rows": trial["rows"],
            }
            for trial in trial_rows
        ],
    }


def _sensitivity_row(rows: list[dict[str, Any]]) -> dict[str, Any]:
    trials = len(rows)
    return {
        "trials": trials,
        "false_acceptance_rate": round(sum(1 for row in rows if row["false_acceptance"]) / trials, 4),
        "mean_stimuli": round(statistics.fmean(row["stimuli"] for row in rows), 3),
        "mean_tested": round(statistics.fmean(row["tested"] for row in rows), 3),
        "refuted_rate": round(sum(1 for row in rows if row["refuted"]) / trials, 4),
    }


def sensitivity(trials: int = 20) -> dict[str, Any]:
    """Cost/error trade-offs inside the risk and cost approaches.

    These are not extra approaches: they are the same stopping rules at different settings, and they
    exist to show that the trade-off between measurement and residual risk is a dial, not a property
    of a method name.
    """

    table = PredictionTable(core_hypotheses(), candidate_pool("baseline"))
    scenario = next(item for item in scenarios() if item.id == "misspecified")
    observations = true_signatures(scenario.true_config, table.pool)
    results: dict[str, Any] = {"risk": {}, "cost": {}}

    def run_seed(seed: int) -> tuple[LearningOutcome, list[int]]:
        order = list(range(len(table.pool)))
        random.Random(f"sensitivity:{seed}").shuffle(order)
        learning = learn(
            table,
            observations,
            order,
            CountingObserver(SyntheticDut(scenario.true_config, record_events=False)),
        )
        return learning, order

    for threshold in (0.5, 0.35, 0.2):
        rows = []
        for seed in range(trials):
            learning, order = run_seed(seed)
            setup = ValidationSetup(
                table=table,
                observations=observations,
                order=order,
                survivors=learning.survivors,
                queried=learning.queried,
                observer=CountingObserver(SyntheticDut(scenario.true_config, record_events=False)),
            )
            outcome = validate_risk_bounded(setup, risk_threshold=threshold, seed=seed)
            rows.append(
                {
                    "false_acceptance": outcome.status == "accepted",
                    "refuted": outcome.status == "refuted",
                    "stimuli": outcome.stimuli,
                    "tested": len(outcome.tested),
                }
            )
        results["risk"][str(threshold)] = _sensitivity_row(rows)

    for budget in (10, 12, 14):
        rows = []
        for seed in range(trials):
            learning, order = run_seed(seed)
            setup = ValidationSetup(
                table=table,
                observations=observations,
                order=order,
                survivors=learning.survivors,
                queried=learning.queried,
                observer=CountingObserver(SyntheticDut(scenario.true_config, record_events=False)),
            )
            outcome = validate_cost_aware(setup, stimulus_budget=budget)
            rows.append(
                {
                    "false_acceptance": outcome.status == "accepted",
                    "refuted": outcome.status == "refuted",
                    "stimuli": outcome.stimuli,
                    "tested": len(outcome.tested),
                }
            )
        results["cost"][str(budget)] = _sensitivity_row(rows)
    return results


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(compare(), indent=2))
