"""Deterministic synthetic flow hash.

This is **not** the MT7621 hash. It is a small, explicit FNV-1a variant used only by the synthetic
DUT and the hypothesis models so that collision experiments are reproducible across Python runs.
"""

from __future__ import annotations

from typing import Any

FNV_OFFSET_BASIS = 2166136261
FNV_PRIME = 16777619
_SEPARATOR = 0x7C


def flow_hash(key: tuple[Any, ...], buckets: int) -> int:
    if buckets < 1:
        raise ValueError("buckets must be at least 1")
    value = FNV_OFFSET_BASIS
    for item in key:
        for byte in str(item).encode("utf-8"):
            value ^= byte
            value = (value * FNV_PRIME) & 0xFFFFFFFF
        value ^= _SEPARATOR
        value = (value * FNV_PRIME) & 0xFFFFFFFF
    # Avalanche the low bits so that similar keys do not all land in the same bucket.
    value ^= value >> 16
    value = (value * 0x85EBCA6B) & 0xFFFFFFFF
    value ^= value >> 13
    value = (value * 0xC2B2AE35) & 0xFFFFFFFF
    value ^= value >> 16
    return value % buckets
