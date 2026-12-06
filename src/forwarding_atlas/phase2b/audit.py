"""Evaluation-side audit of an ambiguity: was the search limited by the stimulus pool?

The learner reports *that* it stopped ambiguous. It cannot, by itself, say whether the cause is the
device or the experiment, because it is only allowed to query its declared pool. This audit answers
that question from outside, with an explicit and separately-accounted observation cost.

Two witnesses are distinguished:

``separation``
    The surviving hypotheses differ from each other on some stimulus outside the pool. The class is
    adequate; the pool simply lacked a discriminating stimulus. Cost: **zero device observations** —
    the witness is found by simulation.

``refutation``
    The survivors are unanimous on some stimulus outside the pool, and the device disagrees. The class
    is inadequate, and the pool failed to reveal it. Cost: **device observations**, because the claim
    is about the device, not about the hypotheses. This is why the audit is not part of the learner:
    the search must not silently spend observations beyond its declared pool.

If neither witness exists, the audit returns ``unresolved`` and does **not** upgrade that to
"equivalent". Failing to find a witness is not a proof, and this module never reports it as one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..core import Outcome, StimulusSequence
from ..dut import SyntheticDut
from ..inference import RuleHypothesis, _prediction_groups, prediction_sequence_compatible


@dataclass
class AmbiguityAudit:
    verdict: str  # "separation-witness" | "refutation-witness" | "unresolved"
    survivors: int
    candidates_examined: int = 0
    device_observations: int = 0
    witness: dict[str, Any] | None = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "survivors": self.survivors,
            "candidates_examined": self.candidates_examined,
            "device_observations": self.device_observations,
            "witness": self.witness,
            "notes": list(self.notes),
        }


def audit_ambiguity(
    survivors: list[RuleHypothesis],
    dut: Any,
    universe: tuple[StimulusSequence, ...],
    *,
    max_device_probes: int = 40,
) -> AmbiguityAudit:
    """Look for a separation witness first (free), then a refutation witness (costly, bounded).

    Order matters: a separation witness costs no device observations and settles the question, so it is
    always tried first. Only if the survivors are unanimous everywhere in the universe does the audit
    spend device observations looking for a refutation.
    """

    if len(survivors) < 2:
        return AmbiguityAudit("unresolved", len(survivors), notes=["fewer than two survivors"])

    simulators = [SyntheticDut(item.to_config(), record_events=False) for item in survivors]

    unanimous: list[tuple[int, StimulusSequence, Any]] = []
    examined = 0
    for index, candidate in enumerate(universe):
        examined += 1
        groups = _prediction_groups(survivors, simulators, candidate)
        if len(groups) > 1:
            return AmbiguityAudit(
                "separation-witness",
                len(survivors),
                candidates_examined=examined,
                witness={
                    "kind": "separation",
                    "candidate_index": index,
                    "group_count": len(groups),
                    "largest_group": max(len(indices) for _, indices in groups.values()),
                    "stimuli": [item.to_dict() for item in candidate],
                },
            )
        unanimous.append((index, candidate, next(iter(groups.values()))[0]))

    # No separation witness: the survivors agree on everything in the universe. Now ask the device.
    observations = 0
    for index, candidate, predicted in unanimous[:max_device_probes]:
        dut.reset()
        actual = dut.execute_sequence(candidate)
        observations += len(actual)
        if not prediction_sequence_compatible(predicted, actual):
            return AmbiguityAudit(
                "refutation-witness",
                len(survivors),
                candidates_examined=examined,
                device_observations=observations,
                witness={
                    "kind": "refutation",
                    "candidate_index": index,
                    "stimuli": [item.to_dict() for item in candidate],
                    "unknown_observations": sum(1 for item in actual if item.outcome is Outcome.UNKNOWN),
                },
                notes=[
                    "the whole surviving class is refuted by a stimulus outside the queried pool: the "
                    "ambiguity was caused by the pool's coverage, not by the device being ambiguous"
                ],
            )

    notes = []
    if len(unanimous) > max_device_probes:
        notes.append(
            f"device probe budget exhausted after {max_device_probes} unanimous candidates; "
            f"{len(unanimous) - max_device_probes} candidates were not tested against the device"
        )
    notes.append(
        "survivors agree on every stimulus in the reference universe; equivalence remains possible "
        "but is not established"
    )
    return AmbiguityAudit(
        "unresolved",
        len(survivors),
        candidates_examined=examined,
        device_observations=observations,
        notes=notes,
    )


def classify_cause(result_cause: str, audit: AmbiguityAudit | None) -> str:
    """Combine the learner's cause with the audit verdict into the final eight-way taxonomy."""

    if result_cause == "identified":
        return "identified"
    if result_cause == "model-class-inconsistency":
        return "model-class-inconsistency"
    if result_cause == "budget-exhausted":
        return "budget-exhausted"
    if result_cause == "measurement-uncertainty":
        return "measurement-uncertainty"
    if result_cause == "selector-failure":
        return "selector-failure"
    if result_cause == "genuine-observational-ambiguity":
        return "genuine-observational-ambiguity"
    # result_cause is "ambiguity-unresolved": let the audit decide.
    if audit is None:
        return "ambiguity-unresolved"
    if audit.verdict == "separation-witness":
        return "insufficient-experimental-coverage"
    if audit.verdict == "refutation-witness":
        return "insufficient-experimental-coverage"
    return "ambiguity-unresolved"
