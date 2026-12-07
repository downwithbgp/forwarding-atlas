"""Latent processing-regime inference from observable timing.

The question this package answers is deliberately narrow: **do the observations fall into statistically
distinguishable groups?** It does not answer "was this packet hardware-accelerated". A faster group is a
*faster group*; calling it hardware requires evidence this package does not have and cannot produce.

Three commitments follow from that:

* **Regimes are labelled statistically** (``regime-0``, ``regime-1``), never ``fast``/``slow``/``hardware``.
  The labels carry no mechanism semantics, so no downstream reader can mistake a cluster for an
  architectural finding.
* **The number of regimes is estimated, not assumed.** Methods select among one to four components and
  can return one.
* **Inconclusive is a first-class result.** When methods disagree, or when no method finds structure
  that survives its own model-selection penalty, the answer is ``inconclusive`` rather than a forced
  partition.

Methods are simple and interpretable by design: binary segmentation with a BIC-style penalty, a
one-dimensional Gaussian mixture with BIC model selection, a permutation test for two-sample separation,
and a sequential likelihood-ratio test. Nothing here needs a dependency beyond the standard library.
"""

from __future__ import annotations

import math
import random
import statistics
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# Small numerical helpers (standard library only).


def _normal_logpdf(value: float, mean: float, variance: float) -> float:
    if variance <= 0:
        variance = 1e-9
    return -0.5 * (math.log(2 * math.pi * variance) + (value - mean) ** 2 / variance)


def _mean(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def _variance(values: Sequence[float]) -> float:
    return statistics.pvariance(values) if len(values) > 1 else 0.0


def _sse(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    m = _mean(values)
    return sum((value - m) ** 2 for value in values)


# ---------------------------------------------------------------------------
# Method 1: binary segmentation with a BIC-style penalty.


def _best_split(values: Sequence[float], minimum_segment: int) -> tuple[int, float] | None:
    """Split point minimising within-segment SSE, if a split is admissible at all."""

    n = len(values)
    if n < 2 * minimum_segment:
        return None
    total = _sse(values)
    best: tuple[int, float] | None = None
    for split in range(minimum_segment, n - minimum_segment + 1):
        left = _sse(values[:split])
        right = _sse(values[split:])
        reduction = total - (left + right)
        if best is None or reduction > best[1]:
            best = (split, reduction)
    return best


def change_point_regimes(
    values: Sequence[float],
    *,
    minimum_segment: int = 4,
    penalty: float = 0.5,
    max_regimes: int = 4,
) -> dict[str, Any]:
    """Binary segmentation. A split is accepted only if it beats a BIC-style complexity penalty.

    The penalty is ``penalty * variance * log(n)`` per additional segment, which grows with sample size
    so that a large series does not accumulate spurious change points merely by being long.
    """

    series = [float(value) for value in values]
    n = len(series)
    if n < 2 * minimum_segment:
        return {"regimes": 1, "labels": [0] * n, "splits": [], "method": "change-point"}

    global_variance = _variance(series) or 1.0
    threshold = penalty * global_variance * math.log(n)

    segments: list[tuple[int, int]] = [(0, n)]
    splits: list[int] = []
    while len(segments) < max_regimes:
        best: tuple[float, int, int, int] | None = None
        for index, (start, end) in enumerate(segments):
            candidate = _best_split(series[start:end], minimum_segment)
            if candidate is None:
                continue
            offset, reduction = candidate
            if best is None or reduction > best[0]:
                best = (reduction, index, start + offset, end)
        if best is None or best[0] <= threshold:
            break
        reduction, index, split, end = best
        start = segments[index][0]
        segments[index] = (start, split)
        segments.insert(index + 1, (split, end))
        splits.append(split)
        threshold = penalty * global_variance * math.log(n)

    labels = [0] * n
    for regime, (start, end) in enumerate(sorted(segments)):
        for position in range(start, end):
            labels[position] = regime
    return {"regimes": len(segments), "labels": labels, "splits": sorted(splits), "method": "change-point"}


# ---------------------------------------------------------------------------
# Method 2: one-dimensional Gaussian mixture with BIC.


def _em_gaussian_mixture(
    series: Sequence[float], components: int, *, seed: int = 0, iterations: int = 120
) -> dict[str, Any]:
    """Expectation-maximisation for a 1-D Gaussian mixture, deterministic given ``seed``."""

    n = len(series)
    rng = random.Random(seed)
    ordered = sorted(series)
    # Initialise means at quantiles and variances at the global variance: deterministic and stable.
    means = [ordered[min(n - 1, int((index + 0.5) / components * n))] for index in range(components)]
    global_variance = _variance(series) or 1.0
    variances = [global_variance] * components
    weights = [1.0 / components] * components
    responsibilities = [[1.0 / components] * components for _ in range(n)]

    for _ in range(iterations):
        # E-step
        for i, value in enumerate(series):
            logs = [
                math.log(max(weights[j], 1e-12)) + _normal_logpdf(value, means[j], variances[j])
                for j in range(components)
            ]
            peak = max(logs)
            exps = [math.exp(item - peak) for item in logs]
            total = sum(exps) or 1.0
            responsibilities[i] = [item / total for item in exps]
        # M-step
        for j in range(components):
            weight_sum = sum(row[j] for row in responsibilities)
            if weight_sum <= 1e-12:
                means[j] = ordered[rng.randrange(n)]
                variances[j] = global_variance
                weights[j] = 1e-6
                continue
            means[j] = sum(row[j] * value for row, value in zip(responsibilities, series, strict=True)) / weight_sum
            variances[j] = (
                sum(row[j] * (value - means[j]) ** 2 for row, value in zip(responsibilities, series, strict=True))
                / weight_sum
            )
            variances[j] = max(variances[j], 1e-6)
            weights[j] = weight_sum / n

    log_likelihood = 0.0
    for value in series:
        mixture = sum(weights[j] * math.exp(_normal_logpdf(value, means[j], variances[j])) for j in range(components))
        log_likelihood += math.log(max(mixture, 1e-300))
    # Free parameters: means, variances, and mixing weights minus one.
    parameter_count = 3 * components - 1
    bic = -2.0 * log_likelihood + parameter_count * math.log(max(n, 2))
    labels = [max(range(components), key=lambda j: responsibilities[i][j]) for i in range(n)]
    return {
        "components": components,
        "means": means,
        "variances": variances,
        "weights": weights,
        "labels": labels,
        "log_likelihood": log_likelihood,
        "bic": bic,
    }


def mixture_regimes(values: Sequence[float], *, max_components: int = 4, seed: int = 0) -> dict[str, Any]:
    """Select the number of components by BIC; one component means "no structure found"."""

    series = [float(value) for value in values]
    if len(series) < 6:
        return {"regimes": 1, "labels": [0] * len(series), "method": "gaussian-mixture", "bic": None}
    fits = [_em_gaussian_mixture(series, k, seed=seed) for k in range(1, max_components + 1)]
    best = min(fits, key=lambda fit: fit["bic"])
    # Canonicalise labels by component mean so the numbering is stable across runs.
    order = sorted(range(best["components"]), key=lambda j: best["means"][j])
    remap = {original: canonical for canonical, original in enumerate(order)}
    labels = [remap[label] for label in best["labels"]]
    return {
        "regimes": best["components"],
        "labels": labels,
        "method": "gaussian-mixture",
        "bic": best["bic"],
        "component_means": [best["means"][j] for j in order],
        "component_weights": [best["weights"][j] for j in order],
    }


# ---------------------------------------------------------------------------
# Method 3: permutation test for separation between two groups.


def permutation_separation(
    left: Sequence[float], right: Sequence[float], *, trials: int = 400, seed: int = 0
) -> dict[str, Any]:
    """Two-sample test of a difference in location, by permutation of group labels.

    Non-parametric on purpose: timing distributions are skewed and clipped at zero, so a t-test's
    normality assumption is not available.
    """

    a = [float(value) for value in left]
    b = [float(value) for value in right]
    if len(a) < 2 or len(b) < 2:
        return {"separated": False, "p_value": 1.0, "observed_difference": 0.0, "method": "permutation"}
    observed = abs(_mean(a) - _mean(b))
    pooled = a + b
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        rng.shuffle(pooled)
        statistic = abs(_mean(pooled[: len(a)]) - _mean(pooled[len(a) :]))
        if statistic >= observed:
            hits += 1
    p_value = (hits + 1) / (trials + 1)
    return {
        "separated": p_value < 0.01,
        "p_value": p_value,
        "observed_difference": observed,
        "method": "permutation",
    }


# ---------------------------------------------------------------------------
# Method 4: sequential likelihood-ratio test.


def sequential_test(
    reference_mean: float,
    reference_std: float,
    values: Sequence[float],
    *,
    shift_std: float = 0.5,
    threshold_std: float = 5.0,
) -> dict[str, Any]:
    """Two-sided CUSUM change detector against a reference distribution.

    Wald's sequential ratio test answers "which of two known distributions is this from", which is the
    wrong question here: applied to a series that starts in control, it correctly settles on the null
    immediately and never reports the later shift. What a streaming change detector needs is a statistic
    that *accumulates* evidence of drift and resets when the drift reverses. CUSUM does that.

    ``shift_std`` is the size of the shift to detect, in reference standard deviations, and sets the
    slack. ``threshold_std`` is the alarm threshold in the same units. Larger threshold, fewer alarms.
    """

    if reference_std <= 0:
        return {"declared_change_at": None, "method": "cusum", "note": "degenerate reference scale"}

    slack = shift_std * reference_std / 2.0
    threshold = threshold_std * reference_std
    upper = 0.0
    lower = 0.0
    for index, value in enumerate(values):
        deviation = value - reference_mean
        upper = max(0.0, upper + deviation - slack)
        lower = max(0.0, lower - deviation - slack)
        if upper > threshold:
            return {
                "declared_change_at": index,
                "direction": "increase",
                "statistic": upper,
                "threshold": threshold,
                "method": "cusum",
            }
        if lower > threshold:
            return {
                "declared_change_at": index,
                "direction": "decrease",
                "statistic": lower,
                "threshold": threshold,
                "method": "cusum",
            }
    return {
        "declared_change_at": None,
        "statistic": max(upper, lower),
        "threshold": threshold,
        "method": "cusum",
    }


# ---------------------------------------------------------------------------
# Consensus.


@dataclass(frozen=True)
class RegimeInference:
    """The result of regime inference. Carries no architectural meaning by construction."""

    verdict: str  # "one-regime" | "multiple-regimes" | "inconclusive"
    regime_count: int | None
    labels: tuple[int, ...] = ()
    methods: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "regime_count": self.regime_count,
            "labels": list(self.labels),
            "methods": self.methods,
            "notes": list(self.notes),
            "architectural_claim": "none: a regime is a statistical grouping, not a hardware component",
        }


def infer_regimes(values: Sequence[float], *, max_regimes: int = 4, seed: int = 0) -> RegimeInference:
    """Run both structural methods and return a consensus that can be inconclusive.

    Agreement on one regime, or on the same count, is reported as a verdict. Disagreement is reported as
    ``inconclusive`` — which is the honest answer when two reasonable methods read the same series
    differently, and is far more useful than picking the more flattering one.
    """

    series = [float(value) for value in values]
    if len(series) < 6:
        return RegimeInference(
            verdict="inconclusive",
            regime_count=None,
            methods={"note": "series too short for structural inference"},
            notes=[f"{len(series)} observations is below the minimum for a structural test"],
        )

    change = change_point_regimes(series, max_regimes=max_regimes)
    mixture = mixture_regimes(series, max_components=max_regimes, seed=seed)
    methods = {"change_point": change, "mixture": mixture}

    # A permutation test is only meaningful if a grouping was proposed at all.
    if change["regimes"] > 1 or mixture["regimes"] > 1:
        labels = change["labels"] if change["regimes"] > 1 else mixture["labels"]
        groups: dict[int, list[float]] = {}
        for label, value in zip(labels, series, strict=True):
            groups.setdefault(label, []).append(value)
        ordered = [groups[key] for key in sorted(groups)]
        if len(ordered) == 2:
            methods["permutation"] = permutation_separation(ordered[0], ordered[1], seed=seed)
        else:
            methods["permutation"] = {
                "note": "permutation test implemented for two groups; skipped",
                "group_count": len(ordered),
            }

    if change["regimes"] == mixture["regimes"] == 1:
        return RegimeInference(
            verdict="one-regime",
            regime_count=1,
            labels=tuple([0] * len(series)),
            methods=methods,
            notes=["both structural methods find no partition that beats their own penalty"],
        )

    if change["regimes"] == mixture["regimes"]:
        return RegimeInference(
            verdict="multiple-regimes",
            regime_count=change["regimes"],
            labels=tuple(change["labels"]),
            methods=methods,
            notes=[
                "both structural methods agree on the count",
                "the labels are statistical groupings; no mechanism is attributed",
            ],
        )

    return RegimeInference(
        verdict="inconclusive",
        regime_count=None,
        methods=methods,
        notes=[
            f"methods disagree on the count (change-point {change['regimes']}, mixture {mixture['regimes']})",
            "reporting a single partition here would mean choosing the more flattering method",
        ],
    )
