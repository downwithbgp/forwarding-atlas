"""Phase II-C: versioned, layered inference with explicit uncertainty.

The contract separates observable change detection from transition shape, behavioural inference,
source attribution and architectural attribution. No level may upgrade an abstention into a change
claim, and architecture is always refused in this version.
"""

from .contract import (
    CONTRACT_VERSION,
    BehaviourStatus,
    Effect,
    LayeredInference,
    Level1,
    Level1Status,
    Level2,
    Level3,
    Level4,
    Level5,
    Shape,
    SourceAttribution,
)
from .detector import InferenceConfig, infer_layered
from .protocol import DEFAULT_PROTOCOL, AcceptanceProtocol

__all__ = [
    "CONTRACT_VERSION",
    "AcceptanceProtocol",
    "BehaviourStatus",
    "DEFAULT_PROTOCOL",
    "Effect",
    "InferenceConfig",
    "LayeredInference",
    "Level1",
    "Level1Status",
    "Level2",
    "Level3",
    "Level4",
    "Level5",
    "Shape",
    "SourceAttribution",
    "infer_layered",
]
