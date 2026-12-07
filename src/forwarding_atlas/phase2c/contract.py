"""Versioned Level 1-5 result types for Phase II-C."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

CONTRACT_VERSION = "phase2c-v1"


class Level1Status(StrEnum):
    CHANGE_DETECTED = "change_detected"
    NO_CHANGE_DETECTED = "no_change_detected"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    INVALID_OBSERVATION_CONDITIONS = "invalid_observation_conditions"


class Shape(StrEnum):
    ABRUPT_STEP = "abrupt_step"
    GRADUAL_TREND = "gradual_trend"
    TRANSIENT = "transient"
    DISTRIBUTIONAL = "distributional"
    RECURRING = "recurring"
    MULTIPLE = "multiple"
    UNRESOLVED = "unresolved"
    NOT_APPLICABLE = "not_applicable"


class BehaviourStatus(StrEnum):
    RECURRING = "recurring"
    NOT_RECURRING = "not_recurring"
    UNRESOLVED = "unresolved"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NOT_APPLICABLE = "not_applicable"


class SourceAttribution(StrEnum):
    DUT = "dut"
    APPARATUS = "apparatus"
    INTERACTION = "interaction"
    ENVIRONMENT = "environment"
    UNRESOLVED = "unresolved"
    NOT_APPLICABLE = "not_applicable"


@dataclass(frozen=True, slots=True)
class Effect:
    median_shift_ns: float
    relative_shift: float
    ci_low_ns: float | None = None
    ci_high_ns: float | None = None
    method: str = "median-shift"


@dataclass(frozen=True, slots=True)
class Level1:
    status: Level1Status
    change_index: int | None = None
    effect: Effect | None = None
    p_value: float | None = None
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Level2:
    shape: Shape
    change_indices: tuple[int, ...] = ()
    slope_ns_per_observation: float | None = None
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Level3:
    status: BehaviourStatus
    repeats: int = 0
    persistence: float | None = None
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Level4:
    source: SourceAttribution
    basis: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Level5:
    licensed: bool = False
    reason: str = "statistical segmentation cannot identify a physical component"


@dataclass(frozen=True, slots=True)
class LayeredInference:
    level1: Level1
    level2: Level2
    level3: Level3
    level4: Level4
    level5: Level5 = field(default_factory=Level5)
    version: str = CONTRACT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "level1": {
                "status": self.level1.status.value,
                "change_index": self.level1.change_index,
                "effect": None
                if self.level1.effect is None
                else {
                    "median_shift_ns": self.level1.effect.median_shift_ns,
                    "relative_shift": self.level1.effect.relative_shift,
                    "ci_low_ns": self.level1.effect.ci_low_ns,
                    "ci_high_ns": self.level1.effect.ci_high_ns,
                    "method": self.level1.effect.method,
                },
                "p_value": self.level1.p_value,
                "notes": list(self.level1.notes),
            },
            "level2": {
                "shape": self.level2.shape.value,
                "change_indices": list(self.level2.change_indices),
                "slope_ns_per_observation": self.level2.slope_ns_per_observation,
                "notes": list(self.level2.notes),
            },
            "level3": {
                "status": self.level3.status.value,
                "repeats": self.level3.repeats,
                "persistence": self.level3.persistence,
                "notes": list(self.level3.notes),
            },
            "level4": {"source": self.level4.source.value, "basis": list(self.level4.basis)},
            "level5": {"licensed": self.level5.licensed, "reason": self.level5.reason},
        }


def not_applicable_level2(reason: str = "Level 1 did not detect a change") -> Level2:
    return Level2(shape=Shape.NOT_APPLICABLE, notes=(reason,))


def not_applicable_level3(reason: str = "Level 1 did not detect a change") -> Level3:
    return Level3(status=BehaviourStatus.NOT_APPLICABLE, notes=(reason,))
