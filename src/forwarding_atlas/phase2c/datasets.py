"""Synthetic development scenarios for Phase II-C.

The generators are explicit and seeded. Development scenarios are visible to the development process;
the confirmatory specification is created after the freeze and is not used for tuning.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from ..oracle_free import PhysicalObservation
from .attribution import AttributionContext
from .contract import Level1Status, Shape

BASE_NS = 180_000.0


@dataclass(frozen=True, slots=True)
class ScenarioSpec:
    id: str
    kind: str
    n: int = 120
    seed: int = 0
    effect: float = 0.50
    change_at: int | None = None
    noise: float = 0.15
    loss_before: float = 0.0
    loss_after: float = 0.0
    context: AttributionContext = field(default_factory=AttributionContext)
    expected_status: Level1Status = Level1Status.CHANGE_DETECTED
    expected_shape: Shape = Shape.UNRESOLVED
    note: str = ""


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    observations: tuple[PhysicalObservation, ...]
    context: AttributionContext
    expected_status: Level1Status
    expected_shape: Shape
    kind: str
    note: str = ""


def _draw(rng: random.Random, median_ns: float, sigma: float) -> int:
    return max(1, int(rng.lognormvariate(math.log(median_ns), sigma)))


def generate(spec: ScenarioSpec) -> Scenario:
    rng = random.Random(spec.seed)
    n = spec.n
    change = spec.change_at if spec.change_at is not None else n // 2
    latencies: list[int] = []
    delivered: list[bool] = [True] * n

    for index in range(n):
        factor = 1.0
        sigma = spec.noise
        if spec.kind == "step":
            factor = 1.0 + spec.effect if index >= change else 1.0
        elif spec.kind == "trend":
            factor = 1.0 + spec.effect * index / max(1, n - 1)
        elif spec.kind == "transient":
            end = min(n, change + max(1, n // 3))
            factor = 1.0 + spec.effect if change <= index < end else 1.0
        elif spec.kind == "distributional":
            sigma = spec.noise * (3.0 if index >= change else 1.0)
        elif spec.kind == "recurring":
            block = max(1, n // 6)
            factor = 1.0 + spec.effect if (index // block) % 2 else 1.0
        elif spec.kind == "multiple":
            block = max(1, n // 3)
            factor = 1.0 + spec.effect * (index // block)
        elif spec.kind == "correlated":
            target = math.log(BASE_NS * (1.0 + spec.effect if index >= change else 1.0))
            state = math.log(BASE_NS) if not latencies else math.log(latencies[-1])
            next_state = 0.7 * state + 0.3 * target + rng.gauss(0.0, spec.noise)
            latencies.append(max(1, int(math.exp(next_state))))
            continue
        elif spec.kind == "loss_step":
            delivered[index] = rng.random() > (spec.loss_after if index >= change else spec.loss_before)
        latencies.append(_draw(rng, BASE_NS * factor, sigma))

    if spec.kind == "invalid":
        delivered = [False] * n
    observations = tuple(
        PhysicalObservation(
            delivered=delivered[index],
            egress_port=2 if delivered[index] else None,
            payload_tag="probe",
            latency_ns=latencies[index] if delivered[index] else None,
            sequence=index,
        )
        for index in range(n)
    )
    return Scenario(
        id=spec.id,
        observations=observations,
        context=spec.context,
        expected_status=spec.expected_status,
        expected_shape=spec.expected_shape,
        kind=spec.kind,
        note=spec.note,
    )


def development_specs() -> list[ScenarioSpec]:
    specs: list[ScenarioSpec] = []
    for seed in range(4):
        specs.append(
            ScenarioSpec(
                f"stable-{seed}",
                "stable",
                seed=seed,
                expected_status=Level1Status.NO_CHANGE_DETECTED,
                expected_shape=Shape.NOT_APPLICABLE,
            )
        )
    for seed in (10, 11, 12, 13):
        specs.append(
            ScenarioSpec(
                f"step-{seed}",
                "step",
                seed=seed,
                effect=0.50,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.ABRUPT_STEP,
            )
        )
    for seed in (20, 21, 22):
        specs.append(
            ScenarioSpec(
                f"trend-{seed}",
                "trend",
                seed=seed,
                effect=0.50,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.GRADUAL_TREND,
            )
        )
    for seed in (30, 31):
        specs.append(
            ScenarioSpec(
                f"transient-{seed}",
                "transient",
                seed=seed,
                effect=0.60,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.TRANSIENT,
            )
        )
    for seed in (40, 41):
        specs.append(
            ScenarioSpec(
                f"distributional-{seed}",
                "distributional",
                seed=seed,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.DISTRIBUTIONAL,
            )
        )
    for seed in (50, 51):
        specs.append(
            ScenarioSpec(
                f"recurring-{seed}",
                "recurring",
                seed=seed,
                effect=0.40,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.RECURRING,
            )
        )
    for seed in (60, 61):
        specs.append(
            ScenarioSpec(
                f"multiple-{seed}",
                "multiple",
                seed=seed,
                effect=0.30,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.MULTIPLE,
            )
        )
    for seed in (70, 71):
        specs.append(
            ScenarioSpec(
                f"correlated-{seed}",
                "correlated",
                seed=seed,
                effect=0.60,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.ABRUPT_STEP,
            )
        )
    for seed in (80, 81):
        specs.append(
            ScenarioSpec(
                f"loss-step-{seed}",
                "loss_step",
                seed=seed,
                loss_after=0.40,
                expected_status=Level1Status.CHANGE_DETECTED,
                expected_shape=Shape.DISTRIBUTIONAL,
            )
        )
    specs.append(
        ScenarioSpec(
            "insufficient",
            "stable",
            n=10,
            seed=90,
            expected_status=Level1Status.INSUFFICIENT_EVIDENCE,
            expected_shape=Shape.NOT_APPLICABLE,
        )
    )
    specs.append(
        ScenarioSpec(
            "invalid",
            "invalid",
            n=40,
            seed=91,
            expected_status=Level1Status.INVALID_OBSERVATION_CONDITIONS,
            expected_shape=Shape.NOT_APPLICABLE,
        )
    )
    return specs


def development_scenarios() -> list[Scenario]:
    return [generate(spec) for spec in development_specs()]


def apparatus_only_spec(seed: int = 100) -> ScenarioSpec:
    return ScenarioSpec(
        f"apparatus-only-{seed}",
        "step",
        seed=seed,
        context=AttributionContext(apparatus_controlled=False, apparatus_changed=True),
        expected_status=Level1Status.CHANGE_DETECTED,
        expected_shape=Shape.ABRUPT_STEP,
        note="the change belongs to the apparatus; a DUT attribution is unsupported",
    )
