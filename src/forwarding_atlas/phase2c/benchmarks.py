"""Benchmark learners for Phase II-C."""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence

from ..oracle_free import PhysicalObservation
from ..phase2b.linux_surrogate import predict as frozen_predict
from .attribution import AttributionContext, attribute_source
from .contract import (
    BehaviourStatus,
    LayeredInference,
    Level1,
    Level1Status,
    Level2,
    Level3,
    Level4,
    Level5,
    Shape,
)
from .stats import median


def _make(
    status: Level1Status,
    *,
    shape: Shape = Shape.NOT_APPLICABLE,
    change_index: int | None = None,
    notes: tuple[str, ...] = (),
) -> LayeredInference:
    return LayeredInference(
        level1=Level1(status, change_index=change_index, notes=notes),
        level2=Level2(shape=shape),
        level3=Level3(status=BehaviourStatus.NOT_APPLICABLE),
        level4=Level4(source=attribute_source(AttributionContext()).source),
        level5=Level5(),
    )


class AlwaysInconclusive:
    def predict(self, observations: Sequence[PhysicalObservation], context: AttributionContext | None = None):
        return _make(Level1Status.INSUFFICIENT_EVIDENCE, notes=("always-inconclusive baseline",))


class AlwaysChange:
    def predict(self, observations: Sequence[PhysicalObservation], context: AttributionContext | None = None):
        return _make(Level1Status.CHANGE_DETECTED, shape=Shape.UNRESOLVED, notes=("always-change baseline",))


class SimpleMedianDetector:
    def __init__(self, threshold_ns: float = 20_000.0) -> None:
        self.threshold_ns = threshold_ns

    def predict(self, observations: Sequence[PhysicalObservation], context: AttributionContext | None = None):
        latencies = [
            float(observation.latency_ns)
            for observation in observations
            if observation.delivered and observation.latency_ns is not None
        ]
        if len(latencies) < 24:
            return _make(Level1Status.INSUFFICIENT_EVIDENCE)
        split = len(latencies) // 2
        effect = median(latencies[split:]) - median(latencies[:split])
        if abs(effect) >= self.threshold_ns:
            return _make(Level1Status.CHANGE_DETECTED, shape=Shape.ABRUPT_STEP, change_index=split)
        return _make(Level1Status.NO_CHANGE_DETECTED)


class FrozenPhase2B:
    def predict(self, observations: Sequence[PhysicalObservation], context: AttributionContext | None = None):
        result = frozen_predict(observations)
        if result.verdict == "multiple-regimes":
            return _make(Level1Status.CHANGE_DETECTED, shape=Shape.UNRESOLVED)
        if result.verdict == "one-regime":
            return _make(Level1Status.NO_CHANGE_DETECTED)
        return _make(Level1Status.INSUFFICIENT_EVIDENCE, notes=(result.verdict,))


def _prefix_sums(values: Sequence[float]) -> tuple[list[float], list[float]]:
    prefix = [0.0]
    prefix_sq = [0.0]
    for value in values:
        prefix.append(prefix[-1] + value)
        prefix_sq.append(prefix_sq[-1] + value * value)
    return prefix, prefix_sq


def _cost(prefix: Sequence[float], prefix_sq: Sequence[float], start: int, end: int) -> float:
    count = end - start
    if count <= 0:
        return 0.0
    total = prefix[end] - prefix[start]
    total_sq = prefix_sq[end] - prefix_sq[start]
    return total_sq - total * total / count


def pelt_changes(values: Sequence[float], *, min_size: int = 8) -> list[int]:
    """PELT mean-change segmentation with a BIC-style penalty. Comparator only."""

    n = len(values)
    if n < 2 * min_size:
        return []
    variance = statistics.pvariance(values) or 1.0
    penalty = 2.0 * math.log(max(n, 2)) * variance
    prefix, prefix_sq = _prefix_sums(values)
    best = [math.inf] * (n + 1)
    best[0] = -penalty
    last = [0] * (n + 1)
    candidates = [0]
    for end in range(min_size, n + 1):
        chosen = min(
            (tau for tau in candidates if end - tau >= min_size),
            key=lambda tau: best[tau] + _cost(prefix, prefix_sq, tau, end),
            default=None,
        )
        if chosen is None:
            continue
        best[end] = best[chosen] + _cost(prefix, prefix_sq, chosen, end) + penalty
        last[end] = chosen
        candidates = [tau for tau in candidates if best[tau] + _cost(prefix, prefix_sq, tau, end) <= best[end]]
        candidates.append(end)
    changes: list[int] = []
    end = n
    while end > 0:
        start = last[end]
        if start > 0:
            changes.append(start)
        end = start
    return sorted(changes)


class PeltMeanChange:
    def predict(self, observations: Sequence[PhysicalObservation], context: AttributionContext | None = None):
        latencies = [
            float(observation.latency_ns)
            for observation in observations
            if observation.delivered and observation.latency_ns is not None
        ]
        if len(latencies) < 24:
            return _make(Level1Status.INSUFFICIENT_EVIDENCE)
        changes = pelt_changes(latencies)
        if changes:
            return _make(
                Level1Status.CHANGE_DETECTED,
                shape=Shape.UNRESOLVED,
                change_index=changes[0],
                notes=(f"PELT found {len(changes)} change(s)",),
            )
        return _make(Level1Status.NO_CHANGE_DETECTED)
