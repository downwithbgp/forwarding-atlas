"""Level 1-2 inference: robust change detection and transition shape."""

from __future__ import annotations

from collections.abc import Sequence

from ..oracle_free import PhysicalObservation
from .attribution import AttributionContext, assess_behaviour, attribute_source
from .contract import (
    Effect,
    LayeredInference,
    Level1,
    Level1Status,
    Level2,
    Level5,
    Shape,
    not_applicable_level2,
    not_applicable_level3,
)
from .protocol import DEFAULT_PROTOCOL, InferenceConfig
from .stats import (
    block_length,
    block_permutation_max_p,
    bootstrap_median_difference_ci,
    mad,
    median,
)


def _latencies(observations: Sequence[PhysicalObservation]) -> list[float]:
    return [
        float(observation.latency_ns)
        for observation in observations
        if observation.delivered and observation.latency_ns is not None
    ]


def _segment_indices(
    values: Sequence[float],
    start: int,
    end: int,
    config: InferenceConfig,
    depth: int,
    seed: int,
) -> list[int]:
    length = end - start
    if length < 2 * config.min_segment or depth >= config.max_changes:
        return []
    block = config.block_length or block_length(length)
    result = block_permutation_max_p(
        values[start:end],
        config.min_segment,
        block_size=block,
        trials=config.permutation_trials,
        seed=seed + depth * 17,
    )
    if result is None:
        return []
    local_split, _, p_value = result
    split = start + local_split
    left = values[start:split]
    right = values[split:end]
    effect = median(right) - median(left)
    if p_value > config.alpha / (depth + 1):
        return []
    if abs(effect) < max(config.min_effect_ns, config.min_relative_effect * max(median(left), 1.0)):
        return []
    return (
        _segment_indices(values, start, split, config, depth + 1, seed + 1)
        + [split]
        + _segment_indices(values, split, end, config, depth + 1, seed + 2)
    )


def _scale_change(values: Sequence[float], config: InferenceConfig) -> int | None:
    """A robust scale-ratio scan. This is a descriptive contrast, not a calibrated p-value."""

    n = len(values)
    minimum_side = max(config.min_segment, 20)
    if n < 2 * minimum_side:
        return None
    best: tuple[int, float] | None = None
    for split in range(minimum_side, n - minimum_side + 1):
        left = mad(values[:split])
        right = mad(values[split:])
        ratio = max(right / max(left, 1.0), left / max(right, 1.0))
        if best is None or ratio > best[1]:
            best = (split, ratio)
    if best is not None and best[1] >= 2.5:
        return best[0]
    return None


def _transient_change(values: Sequence[float], config: InferenceConfig) -> int | None:
    """Find a middle segment that departs from similar outer baselines.

    This is deliberately separate from the step scan: a transient leaves both the first and last
    windows near baseline, so a single median split sees little or no shift.
    """

    n = len(values)
    if n < 3 * config.min_segment:
        return None
    best: tuple[int, float] | None = None
    step = max(1, config.min_segment // 3)
    for start in range(config.min_segment, n - 2 * config.min_segment + 1, step):
        left = median(values[:start])
        for end in range(start + config.min_segment, n - config.min_segment + 1, step):
            right = median(values[end:])
            middle = median(values[start:end])
            effect = middle - (left + right) / 2.0
            threshold = max(config.min_effect_ns, 0.30 * max(left, 1.0))
            if (
                abs(effect) > threshold
                and abs(right - left) < 0.50 * abs(effect)
                and (best is None or abs(effect) > best[1])
            ):
                best = (start, abs(effect))
    return best[0] if best is not None else None


def _loss_change(delivered: Sequence[bool], config: InferenceConfig) -> int | None:
    n = len(delivered)
    if n < 2 * config.min_segment:
        return None
    best: tuple[int, float] | None = None
    for split in range(config.min_segment, n - config.min_segment + 1):
        left_loss = sum(1 for value in delivered[:split] if not value) / split
        right_loss = sum(1 for value in delivered[split:] if not value) / (n - split)
        difference = abs(right_loss - left_loss)
        if best is None or difference > best[1]:
            best = (split, difference)
    if best is not None and best[1] >= 0.20:
        return best[0]
    return None


def _alternating(levels: Sequence[float]) -> bool:
    if len(levels) < 3:
        return False
    signs = [1 if levels[index + 1] > levels[index] else -1 for index in range(len(levels) - 1)]
    return all(signs[index] != signs[index - 1] for index in range(1, len(signs)))


def _classify_shape(
    values: Sequence[float], changes: Sequence[int], config: InferenceConfig, loss_only: bool
) -> tuple[Shape, float | None]:
    if loss_only:
        return Shape.DISTRIBUTIONAL, None
    if not changes:
        return Shape.NOT_APPLICABLE, None
    if len(values) >= 6 * config.min_segment:
        boundaries = [len(values) * index // 6 for index in range(7)]
        block_medians = [median(values[boundaries[index] : boundaries[index + 1]]) for index in range(6)]
        if max(block_medians) - min(block_medians) > max(config.min_effect_ns, 0.15 * max(median(values), 1.0)):
            signs = [
                1 if block_medians[index + 1] > block_medians[index] else -1 for index in range(len(block_medians) - 1)
            ]
            if sum(1 for index in range(1, len(signs)) if signs[index] != signs[index - 1]) >= len(signs) - 1:
                return Shape.RECURRING, None
    if len(changes) > 1:
        boundaries = [0, *changes, len(values)]
        levels = [median(values[boundaries[index] : boundaries[index + 1]]) for index in range(len(boundaries) - 1)]
        trend_like = False
        for index in range(len(levels) - 1):
            segment = values[boundaries[index] : boundaries[index + 1]]
            if len(segment) >= 6:
                third = max(3, len(segment) // 3)
                early, late = median(segment[:third]), median(segment[-third:])
                if abs(late - early) > max(config.min_effect_ns, 0.20 * abs(levels[index + 1] - levels[index])):
                    trend_like = True
                    break
        monotone = all(levels[index + 1] >= levels[index] for index in range(len(levels) - 1)) or all(
            levels[index + 1] <= levels[index] for index in range(len(levels) - 1)
        )
        if trend_like and monotone:
            return Shape.GRADUAL_TREND, (levels[-1] - levels[0]) / max(1, len(values) - len(values) // 3)
        if (
            len(levels) >= 3
            and abs(levels[-1] - levels[0]) < 0.30 * max(abs(level) for level in levels)
            and max(levels) - min(levels) > config.min_effect_ns
        ):
            return Shape.TRANSIENT, None
        if _alternating(levels):
            return Shape.RECURRING, None
        return Shape.MULTIPLE, None

    change = changes[0]
    pre, post = values[:change], values[change:]
    if len(pre) < 3 or len(post) < 6:
        return Shape.UNRESOLVED, None
    effect = median(post) - median(pre)
    if mad(post) > 2.0 * max(mad(pre), 1.0) and abs(effect) < 0.50 * max(median(pre), 1.0):
        return Shape.DISTRIBUTIONAL, None
    third = max(3, len(post) // 3)
    early, late = median(post[:third]), median(post[-third:])
    slope = (late - early) / max(1, len(post) - third)
    if abs(late - early) > max(config.min_effect_ns, 0.4 * abs(effect)) and (late - early) * effect > 0:
        return Shape.GRADUAL_TREND, slope
    half = len(post) // 2
    if half >= 3:
        first_half, second_half = median(post[:half]), median(post[half:])
        if abs(second_half - median(pre)) < max(config.min_effect_ns, 0.5 * abs(effect)) and abs(
            first_half - median(pre)
        ) > max(config.min_effect_ns, 0.5 * abs(effect)):
            return Shape.TRANSIENT, None
    if abs(effect) < max(config.min_effect_ns, config.min_relative_effect * max(median(pre), 1.0)) and mad(
        post
    ) > 1.5 * max(mad(pre), 1.0):
        return Shape.DISTRIBUTIONAL, None
    return Shape.ABRUPT_STEP, None


def infer_layered(
    observations: Sequence[PhysicalObservation],
    *,
    config: InferenceConfig = DEFAULT_PROTOCOL,
    context: AttributionContext | None = None,
    repeats: Sequence[Level1Status] | None = None,
) -> LayeredInference:
    """Infer Levels 1-5 from the observable alphabet only."""

    delivered = [observation.delivered for observation in observations]
    latencies = _latencies(observations)
    loss_fraction = (sum(1 for value in delivered if not value) / len(delivered)) if delivered else 0.0

    if not observations or not any(delivered):
        return LayeredInference(
            level1=Level1(
                Level1Status.INVALID_OBSERVATION_CONDITIONS,
                notes=("no delivered observations",),
            ),
            level2=not_applicable_level2(),
            level3=not_applicable_level3(),
            level4=attribute_source(context),
            level5=Level5(),
        )
    if len(latencies) < config.min_delivered:
        return LayeredInference(
            level1=Level1(
                Level1Status.INSUFFICIENT_EVIDENCE,
                notes=(f"{len(latencies)} delivered observations is below {config.min_delivered}",),
            ),
            level2=not_applicable_level2(),
            level3=not_applicable_level3(),
            level4=attribute_source(context),
            level5=Level5(),
        )
    sequences = [observation.sequence for observation in observations]
    if sequences != sorted(sequences):
        return LayeredInference(
            level1=Level1(
                Level1Status.INVALID_OBSERVATION_CONDITIONS,
                notes=("observation sequence is not ordered",),
            ),
            level2=not_applicable_level2(),
            level3=not_applicable_level3(),
            level4=attribute_source(context),
            level5=Level5(),
        )

    block = config.block_length or block_length(len(latencies))
    transient_split = _transient_change(latencies, config)
    transient_only = transient_split is not None
    changes = (
        [transient_split]
        if transient_split is not None
        else _segment_indices(latencies, 0, len(latencies), config, 0, 0)
    )
    loss_only = False
    if not changes:
        loss_split = _loss_change(delivered, config)
        if loss_split is not None:
            changes = [loss_split]
            loss_only = True
        else:
            scale_split = _scale_change(latencies, config)
            if scale_split is not None:
                changes = [scale_split]

    if not changes:
        notes = ()
        if loss_fraction > config.max_loss_fraction:
            notes = ("loss fraction exceeds the configured maximum; result is conditional",)
        return LayeredInference(
            level1=Level1(Level1Status.NO_CHANGE_DETECTED, notes=notes),
            level2=not_applicable_level2(),
            level3=not_applicable_level3(),
            level4=attribute_source(context),
            level5=Level5(),
        )

    change = changes[0]
    left, right = latencies[:change], latencies[change:]
    effect = median(right) - median(left)
    relative = abs(effect) / max(median(left), 1.0)
    ci = bootstrap_median_difference_ci(
        left,
        right,
        block_size=block,
        resamples=config.bootstrap_resamples,
        seed=7,
    )
    permutation = block_permutation_max_p(
        latencies,
        config.min_segment,
        block_size=block,
        trials=config.permutation_trials,
        seed=11,
    )
    p_value = permutation[2] if permutation is not None else None
    shape, slope = _classify_shape(latencies, changes, config, loss_only)
    if transient_only:
        shape, slope = Shape.TRANSIENT, None
    level1 = Level1(
        Level1Status.CHANGE_DETECTED,
        change_index=change,
        effect=Effect(
            median_shift_ns=effect,
            relative_shift=relative,
            ci_low_ns=None if ci is None else ci[0],
            ci_high_ns=None if ci is None else ci[1],
        ),
        p_value=p_value,
        notes=(
            f"block permutation p={p_value:.4f}" if p_value is not None else "p-value unavailable",
            f"loss fraction {loss_fraction:.3f}",
        ),
    )
    level2 = Level2(
        shape=shape,
        change_indices=tuple(changes),
        slope_ns_per_observation=slope,
        notes=("shape labels carry no mechanism semantics",),
    )
    return LayeredInference(
        level1=level1,
        level2=level2,
        level3=assess_behaviour(repeats),
        level4=attribute_source(context),
        level5=Level5(),
    )
