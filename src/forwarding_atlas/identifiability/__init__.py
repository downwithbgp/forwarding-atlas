"""Formal identifiability experiments.

The question is not "what is inside the device" but "which of two possible devices could these
observations have come from". This package fixes the experiment precisely enough to answer that, and
evaluates device pairs under declared interfaces.
"""

from __future__ import annotations

from .interface import (
    Distinguishability,
    ExperimentalInterface,
    find_distinction,
    observation_signature,
    sequence_signature,
)
from .pairs import (
    AbsoluteLifetimeDut,
    CountdownExpiryDut,
    IdentifiabilityPair,
    IdleOnlyDut,
    TimestampExpiryDut,
    pairs,
)

__all__ = [
    "AbsoluteLifetimeDut",
    "CountdownExpiryDut",
    "Distinguishability",
    "ExperimentalInterface",
    "IdentifiabilityPair",
    "IdleOnlyDut",
    "TimestampExpiryDut",
    "find_distinction",
    "observation_signature",
    "pairs",
    "sequence_signature",
]
