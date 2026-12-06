"""Quarantined oracle labels.

Labels exist because evaluation needs them: without knowing the device's regime, an inference result
cannot be scored. They must therefore live *somewhere*, and the only safe design is to put them in an
object the learner never receives.

This is enforced structurally rather than by convention:

* the observer returned to inference captures only two closures and references no log;
* :class:`OracleLabelLog` is passed to the renderer and to the evaluator, and to nothing else;
* a test asserts the observer's ``vars()`` contains exactly those two callables. The closures still
  reference the log in order to append records, so this is an API-level quarantine, not a security
  boundary; the residual closure risk is documented in the test.

A label log is a *write-only* channel from the renderer's perspective. Nothing in the inference path
can read it, so "do not look at the label" is not a rule anyone has to follow correctly.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class LabelRecord:
    """One device decision, recorded outside the observation channel."""

    sequence: int
    delivered: bool
    regime: str
    egress_port: int | None


@dataclass(slots=True)
class OracleLabelLog:
    """Evaluation-only record of what the device actually did. Never passed to inference."""

    records: list[LabelRecord] = field(default_factory=list)

    def append(self, record: LabelRecord) -> None:
        self.records.append(record)

    def reset(self) -> None:
        self.records.clear()

    def regimes(self) -> tuple[str, ...]:
        """The regime actually serving each stimulus, in order. Evaluation only."""

        return tuple(item.regime for item in self.records)

    def summary(self) -> dict[str, Any]:
        """Aggregate by regime, for scoring a classification against the truth."""

        counts: dict[str, int] = {}
        for item in self.records:
            counts[item.regime] = counts.get(item.regime, 0) + 1
        return {
            "observations": len(self.records),
            "regime_counts": dict(sorted(counts.items())),
            "distinct_regimes": sorted(counts),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary(),
            "records": [
                {
                    "sequence": item.sequence,
                    "delivered": item.delivered,
                    "regime": item.regime,
                    "egress_port": item.egress_port,
                }
                for item in self.records
            ],
        }
