"""Robust, dependence-aware statistics for Phase II-C.

The unit is the independent trial or a contiguous block. Nothing here treats individual packets as
exchangeable.
"""

from __future__ import annotations

import math
import random
import statistics
from collections.abc import Sequence


def median(values: Sequence[float]) -> float:
    return float(statistics.median(values)) if values else 0.0


def mad(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    centre = median(values)
    return float(statistics.median([abs(value - centre) for value in values]))


def block_length(n: int) -> int:
    """A stated, simple block rule: roughly the cube root, clipped to a useful range."""

    return max(4, min(24, round(n ** (1.0 / 3.0))))


def max_split_stat(values: Sequence[float], minimum_segment: int) -> tuple[int, float] | None:
    n = len(values)
    if n < 2 * minimum_segment:
        return None
    best: tuple[int, float] | None = None
    for split in range(minimum_segment, n - minimum_segment + 1):
        statistic = abs(median(values[split:]) - median(values[:split]))
        if best is None or statistic > best[1]:
            best = (split, statistic)
    return best


def block_permutation_max_p(
    values: Sequence[float],
    minimum_segment: int,
    *,
    block_size: int,
    trials: int = 200,
    seed: int = 0,
) -> tuple[int, float, float] | None:
    """Calibrate the best median split by shuffling contiguous blocks.

    The permutation preserves within-block order and dependence; it does not preserve dependence
    between blocks. That residual risk is reported with the result.
    """

    observed = max_split_stat(values, minimum_segment)
    if observed is None:
        return None
    n = len(values)
    blocks = [list(values[index : index + block_size]) for index in range(0, n, block_size)]
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        shuffled = blocks[:]
        rng.shuffle(shuffled)
        permuted = [value for block in shuffled for value in block][:n]
        if len(permuted) < n:
            continue
        candidate = max_split_stat(permuted, minimum_segment)
        if candidate is not None and candidate[1] >= observed[1]:
            hits += 1
    return observed[0], observed[1], (hits + 1) / (trials + 1)


def _block_resample(values: Sequence[float], block_size: int, rng: random.Random) -> list[float]:
    n = len(values)
    if n == 0:
        return []
    starts = max(1, n - block_size + 1)
    sample: list[float] = []
    while len(sample) < n:
        start = rng.randrange(starts)
        sample.extend(values[start : start + block_size])
    return sample[:n]


def bootstrap_median_difference_ci(
    left: Sequence[float],
    right: Sequence[float],
    *,
    block_size: int,
    resamples: int = 200,
    seed: int = 0,
) -> tuple[float, float] | None:
    if len(left) < 2 or len(right) < 2:
        return None
    rng = random.Random(seed)
    differences = []
    for _ in range(resamples):
        a = _block_resample(left, block_size, rng)
        b = _block_resample(right, block_size, rng)
        differences.append(median(b) - median(a))
    differences.sort()
    low = differences[int(0.025 * resamples)]
    high = differences[int(0.975 * resamples) - 1]
    return low, high


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total <= 0:
        return 0.0, 1.0
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)
