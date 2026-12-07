"""Versioned correction of the stimulus-selection defect in :class:`RuleLearner`.

**The defect.** The Phase I/II-A selector scores a candidate by the size of its largest prediction
group and stops when no candidate can *split* the version space. That stopping rule assumes the only
useful thing a stimulus can do is separate surviving hypotheses from each other. It ignores a second
use: a stimulus on which *every* survivor agrees can still **refute them all at once**, if the device
turns out not to behave as they collectively predict.

When the survivors are already unanimous on every remaining candidate, the selector sees
``splittable = False`` and declares ``ambiguous`` — having never asked whether the hypothesis class is
adequate. A stimulus that refutes the entire class is in the pool, unqueried, and invisible to a rule
that only rewards splitting.

**The correction.** After the splitting phase stalls, run a *refutation phase*: query unqueried
candidates whose prediction is unanimous across survivors. Each probe either confirms all survivors
(no information about which is right, but the class survives) or refutes all of them (the class is
wrong). This is the set-valued analogue of the singleton validation pass the learner already performs,
generalised from one hypothesis to the whole surviving set.

**What is deliberately left alone.** :class:`RuleLearner` is not modified. Historical results carry its
fingerprint, and changing it would silently invalidate them. The correction is a separate learner with
its own fingerprint, evaluated against the same frozen cases and published as a comparative result.

**Termination causes.** The corrected learner reports *why* it stopped, using a taxonomy that keeps
eight termination causes apart (seven non-identified) that a bare ``ambiguous`` status conflates.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .core import ObservationSequence, Outcome, StimulusSequence
from .dut import SyntheticDut
from .inference import (
    GroupMap,
    QueryRecord,
    RuleHypothesis,
    _prediction_groups,
    prediction_sequence_compatible,
)


class TerminationCause(StrEnum):
    """Why a search stopped. Every value is a distinct scientific situation."""

    IDENTIFIED = "identified"
    MODEL_CLASS_INCONSISTENCY = "model-class-inconsistency"
    GENUINE_AMBIGUITY = "genuine-observational-ambiguity"
    AMBIGUITY_UNRESOLVED = "ambiguity-unresolved"
    INSUFFICIENT_COVERAGE = "insufficient-experimental-coverage"
    BUDGET_EXHAUSTED = "budget-exhausted"
    SELECTOR_FAILURE = "selector-failure"
    MEASUREMENT_UNCERTAINTY = "measurement-uncertainty"


@dataclass(slots=True)
class ProbeRecord:
    """One refutation probe: a candidate on which the survivors were unanimous."""

    candidate_index: int
    stimuli: StimulusSequence
    predicted: ObservationSequence
    actual: ObservationSequence
    refuted: bool
    unknown_count: int


@dataclass(slots=True)
class CorrectedResult:
    status: str
    cause: TerminationCause
    hypotheses: list[RuleHypothesis]
    queries: list[QueryRecord]
    probes: list[ProbeRecord]
    initial_hypothesis_count: int
    unknown_observations: int
    validation_checks: int = 0
    coverage_witness: dict[str, Any] | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def identified(self) -> RuleHypothesis | None:
        if self.status == "identified" and len(self.hypotheses) == 1:
            return self.hypotheses[0]
        return None

    @property
    def final_hypothesis_count(self) -> int:
        return len(self.hypotheses)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "cause": self.cause.value,
            "initial_hypothesis_count": self.initial_hypothesis_count,
            "final_hypothesis_count": len(self.hypotheses),
            "unknown_observations": self.unknown_observations,
            "validation_checks": self.validation_checks,
            "learning_queries": sum(1 for item in self.queries if item.phase == "learning"),
            "validation_queries": sum(1 for item in self.queries if item.phase == "validation"),
            "refutation_probes": len(self.probes),
            "probes": [
                {
                    "candidate_index": probe.candidate_index,
                    "refuted": probe.refuted,
                    "unknown_count": probe.unknown_count,
                }
                for probe in self.probes
            ],
            "coverage_witness": self.coverage_witness,
            "notes": list(self.notes),
            "hypotheses": [item.to_dict() for item in self.hypotheses],
            "queries": [item.to_dict() for item in self.queries],
        }


class CorrectedLearner:
    """Version-space learner with a refutation phase and an explicit termination cause.

    ``reference_pool`` is an optional, *larger* stimulus universe used only for post-hoc
    classification of an ambiguity. It is never queried. If the surviving hypotheses are separable by
    something in the reference pool but not by anything in the queried pool, the ambiguity is a
    coverage limitation of the pool rather than a property of the device. That distinction is a claim
    about the learner's own stimulus set, and it is only sound if the reference pool is at least as
    expressive as the pool — which the caller must ensure.
    """

    def __init__(
        self,
        candidate_pool: Sequence[StimulusSequence],
        hypotheses: Iterable[RuleHypothesis] | None = None,
        max_queries: int = 12,
        *,
        reference_pool: Sequence[StimulusSequence] | None = None,
        max_refutation_probes: int | None = None,
        equivalence_proof: str | None = None,
        refutation_repeats: int = 1,
    ) -> None:
        from .inference import all_hypotheses

        if not candidate_pool:
            raise ValueError("candidate_pool must not be empty")
        if max_queries < 1:
            raise ValueError("max_queries must be at least 1")
        self.candidate_pool = list(candidate_pool)
        self.hypotheses = list(hypotheses) if hypotheses is not None else all_hypotheses()
        if not self.hypotheses:
            raise ValueError("hypotheses must not be empty")
        self.max_queries = max_queries
        self.reference_pool = list(reference_pool) if reference_pool is not None else None
        self.max_refutation_probes = max_refutation_probes
        # A caller may assert that the surviving hypotheses are *proven* observationally equivalent
        # under the tested interface (for example from an exhaustive search with an argument). Without
        # such an assertion, failing to find a witness is reported as unresolved, never as proof.
        self.equivalence_proof = equivalence_proof
        # How many independent mismatch observations are required before refuting the whole class.
        # One is correct for a deterministic device and is what the Phase II-A cases assume. Under a
        # noisy or nondeterministic device a single mismatch may be a measurement artefact, so callers
        # evaluating such devices should raise this; the comparative evaluation reports both settings.
        if refutation_repeats < 1:
            raise ValueError("refutation_repeats must be at least 1")
        self.refutation_repeats = refutation_repeats

    # -- internals --------------------------------------------------------

    def _simulators(self, hypotheses: Sequence[RuleHypothesis]) -> list[SyntheticDut]:
        return [SyntheticDut(item.to_config(), record_events=False) for item in hypotheses]

    def _split_candidate(
        self,
        hypotheses: Sequence[RuleHypothesis],
        simulators: Sequence[SyntheticDut],
        queried: set[int],
    ) -> tuple[int, GroupMap] | None:
        """Best splitting candidate, by the Phase I rule: minimise the largest group."""

        best: tuple[tuple[int, int, int, int], int, GroupMap] | None = None
        for index, candidate in enumerate(self.candidate_pool):
            if index in queried:
                continue
            groups = _prediction_groups(hypotheses, simulators, candidate)
            largest = max(len(indices) for _, indices in groups.values())
            if largest >= len(hypotheses):
                # Unanimous: cannot split. Handled by the refutation phase.
                continue
            score = (largest, -len(groups), len(candidate), index)
            if best is None or score < best[0]:
                best = (score, index, groups)
        if best is None:
            return None
        return best[1], best[2]

    def _probe_order(
        self,
        hypotheses: Sequence[RuleHypothesis],
        simulators: Sequence[SyntheticDut],
        queried: set[int],
    ) -> list[tuple[int, ObservationSequence]]:
        """Unqueried candidates with a unanimous prediction, cheapest first.

        A unanimous candidate is the only kind that can refute the whole surviving set, because a
        split candidate would be handled by the splitting phase. Ordering by sequence length keeps
        the probe cost per attempt as low as the pool allows.
        """

        probes: list[tuple[int, ObservationSequence]] = []
        for index, candidate in enumerate(self.candidate_pool):
            if index in queried:
                continue
            groups = _prediction_groups(hypotheses, simulators, candidate)
            if len(groups) == 1:
                prediction, indices = next(iter(groups.values()))
                if len(indices) == len(hypotheses):
                    probes.append((index, prediction))
        probes.sort(key=lambda item: (len(self.candidate_pool[item[0]]), item[0]))
        return probes

    def _separates(
        self, hypotheses: Sequence[RuleHypothesis], candidates: Sequence[StimulusSequence]
    ) -> dict[str, Any] | None:
        """Return a witness if some candidate in ``candidates`` splits ``hypotheses``."""

        simulators = self._simulators(hypotheses)
        for index, candidate in enumerate(candidates):
            groups = _prediction_groups(hypotheses, simulators, candidate)
            if len(groups) > 1:
                return {
                    "candidate_index": index,
                    "group_count": len(groups),
                    "largest_group": max(len(indices) for _, indices in groups.values()),
                    "stimuli": [item.to_dict() for item in candidate],
                }
        return None

    @staticmethod
    def _validate(
        hypothesis: RuleHypothesis,
        queried: set[int],
        pool: Sequence[StimulusSequence],
        observer: Any,
    ) -> tuple[bool, list[QueryRecord], int]:
        """Confirm a singleton against every unqueried candidate, as the Phase I learner does."""

        simulator = SyntheticDut(hypothesis.to_config(), record_events=False)
        records: list[QueryRecord] = []
        unknown_total = 0
        for index, candidate in enumerate(pool):
            if index in queried:
                continue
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

    # -- the search -------------------------------------------------------

    def run(self, observer: Any) -> CorrectedResult:
        remaining = list(self.hypotheses)
        simulators = self._simulators(remaining)
        queries: list[QueryRecord] = []
        probes: list[ProbeRecord] = []
        unknown_total = 0
        validation_checks = 0
        queried: set[int] = set()
        notes: list[str] = []

        def finish(status: str, cause: TerminationCause, coverage: dict[str, Any] | None = None) -> CorrectedResult:
            return CorrectedResult(
                status=status,
                cause=cause,
                hypotheses=remaining,
                queries=queries,
                probes=probes,
                initial_hypothesis_count=len(self.hypotheses),
                unknown_observations=unknown_total,
                validation_checks=validation_checks,
                coverage_witness=coverage,
                notes=list(notes),
            )

        while True:
            if not remaining:
                return finish("inconsistent", TerminationCause.MODEL_CLASS_INCONSISTENCY)

            if len(remaining) == 1:
                valid, records, unknown = self._validate(remaining[0], queried, self.candidate_pool, observer)
                queries.extend(records)
                unknown_total += unknown
                validation_checks += len(records)
                if valid:
                    return finish("identified", TerminationCause.IDENTIFIED)
                remaining = []
                return finish("inconsistent", TerminationCause.MODEL_CLASS_INCONSISTENCY)

            if len(queries) >= self.max_queries:
                cause = (
                    TerminationCause.MEASUREMENT_UNCERTAINTY if unknown_total > 0 else TerminationCause.BUDGET_EXHAUSTED
                )
                return finish("budget-exhausted", cause)

            choice = self._split_candidate(remaining, simulators, queried)
            if choice is not None:
                index, groups = choice
                queried.add(index)
                candidate = self.candidate_pool[index]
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
                continue

            # -- refutation phase ---------------------------------------------------------
            # No candidate can split the survivors. Before calling this ambiguity, ask whether the
            # class is adequate at all: probe unanimous candidates, where a mismatch refutes every
            # survivor at once.
            pending = self._probe_order(remaining, simulators, queried)
            if not pending:
                return self._classify_ambiguity(remaining, queried, finish)

            budget = (
                len(pending) if self.max_refutation_probes is None else min(len(pending), self.max_refutation_probes)
            )
            refuted_all = False
            for index, predicted in pending[:budget]:
                if len(queries) >= self.max_queries:
                    notes.append("refutation phase truncated by the learning-query budget")
                    break
                queried.add(index)
                candidate = self.candidate_pool[index]
                observer.reset()
                actual = observer.execute_sequence(candidate)
                unknown_count = sum(1 for item in actual if item.outcome is Outcome.UNKNOWN)
                unknown_total += unknown_count
                compatible = prediction_sequence_compatible(predicted, actual)
                probes.append(
                    ProbeRecord(
                        candidate_index=index,
                        stimuli=candidate,
                        predicted=predicted,
                        actual=actual,
                        refuted=not compatible,
                        unknown_count=unknown_count,
                    )
                )
                queries.append(
                    QueryRecord(
                        candidate_index=index,
                        stimuli=candidate,
                        actual=actual,
                        remaining_before=len(remaining),
                        remaining_after=0 if not compatible else len(remaining),
                        unknown_count=unknown_count,
                        phase="refutation",
                    )
                )
                if not compatible:
                    mismatches = 1
                    # Re-query the same candidate: only a repeatable mismatch refutes the class.
                    while mismatches < self.refutation_repeats:
                        observer.reset()
                        repeat = observer.execute_sequence(candidate)
                        unknown_total += sum(1 for item in repeat if item.outcome is Outcome.UNKNOWN)
                        if prediction_sequence_compatible(predicted, repeat):
                            break
                        mismatches += 1
                    if mismatches >= self.refutation_repeats:
                        remaining = []
                        refuted_all = True
                        break
            if refuted_all:
                return finish("inconsistent", TerminationCause.MODEL_CLASS_INCONSISTENCY)

            return self._classify_ambiguity(remaining, queried, finish)

    def _classify_ambiguity(self, remaining: list[RuleHypothesis], queried: set[int], finish: Any) -> CorrectedResult:
        """Decide whether the survivors are equivalent, or merely under-covered by this pool."""

        if len(remaining) == 1:
            # Cannot happen: a singleton goes through validation. Guard anyway.
            return finish("ambiguous", TerminationCause.GENUINE_AMBIGUITY)

        universe = self.reference_pool if self.reference_pool is not None else self.candidate_pool
        witness = self._separates(remaining, universe)
        if witness is not None:
            # A separating stimulus exists outside what was queried: the pool, not the device, is why
            # the search stopped.
            return finish("ambiguous", TerminationCause.INSUFFICIENT_COVERAGE, witness)

        if self.equivalence_proof:
            notes = [f"equivalence asserted: {self.equivalence_proof}"]
            result = finish("ambiguous", TerminationCause.GENUINE_AMBIGUITY)
            result.notes.extend(notes)
            return result

        # No witness was found in the reference universe, and no proof of equivalence was supplied.
        # Failing to find a witness is not a proof that none exists, so the honest verdict is that the
        # question is unresolved with the stimuli available.
        result = finish("ambiguous", TerminationCause.AMBIGUITY_UNRESOLVED)
        result.notes.append(
            "no separating stimulus found in the reference universe and no equivalence proof was "
            "supplied; equivalence is neither demonstrated nor excluded"
        )
        return result


def learner_fingerprint() -> str:
    """Fingerprint the corrected learner's source, so a result names the learner that produced it."""

    from pathlib import Path

    from .manifest import stable_hash

    package = Path(__file__).resolve().parent
    sources = {
        name: (package / name).read_text(encoding="utf-8")
        for name in ("core.py", "dut.py", "inference.py", "corrected.py")
    }
    return stable_hash(sources)
