"""Frozen configuration and prospective acceptance protocol for Phase II-C."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InferenceConfig:
    alpha: float = 0.01
    min_segment: int = 12
    min_delivered: int = 24
    max_loss_fraction: float = 0.50
    min_relative_effect: float = 0.15
    min_effect_ns: float = 5_000.0
    max_changes: int = 4
    permutation_trials: int = 200
    bootstrap_resamples: int = 200
    block_length: int | None = None


@dataclass(frozen=True, slots=True)
class AcceptanceProtocol:
    version: str = "phase2c-v1"
    sensitivity_target: float = 0.90
    false_positive_target: float = 0.05
    minimum_positive_trials: int = 20
    minimum_negative_trials: int = 60
    note: str = "Engineering targets, not established scientific thresholds."


DEFAULT_PROTOCOL = InferenceConfig()
ACCEPTANCE_PROTOCOL = AcceptanceProtocol()
