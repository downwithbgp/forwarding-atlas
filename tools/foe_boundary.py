#!/usr/bin/env python3
"""Purely offline arithmetic for the MT7621 FOE 1 KiB boundary reservation.

No hardware access, no FOE read and no table write. The tool enumerates which 80-byte entries cross
a 1 KiB boundary for a given table base alignment, and compares the result with the upstream
MT7621 skip list. It is a geometry check, not a silicon-errata claim.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

MT7621_FOE_ENTRIES = 16384
MT7621_FOE_ENTRY_SIZE = 80
FOE_BOUNDARY = 1024
FOE_BLOCK = 128
SOURCE_SKIP_LIST = (12, 25, 38, 51, 76, 89, 102)


def entry_byte_range(index: int, *, stride: int = MT7621_FOE_ENTRY_SIZE, base_offset: int = 0) -> tuple[int, int]:
    """Return the inclusive byte range of one entry."""

    if index < 0:
        raise ValueError("index must be non-negative")
    if stride <= 0:
        raise ValueError("stride must be positive")
    start = index * stride + base_offset
    return start, start + stride - 1


def crosses_boundary(
    index: int,
    *,
    stride: int = MT7621_FOE_ENTRY_SIZE,
    boundary: int = FOE_BOUNDARY,
    base_offset: int = 0,
) -> bool:
    """Whether an entry spans two boundaries."""

    if boundary <= 0:
        raise ValueError("boundary must be positive")
    start, end = entry_byte_range(index, stride=stride, base_offset=base_offset)
    return start // boundary != end // boundary


def boundary_crossings(
    entries: int,
    *,
    stride: int = MT7621_FOE_ENTRY_SIZE,
    boundary: int = FOE_BOUNDARY,
    base_offset: int = 0,
) -> tuple[int, ...]:
    """Enumerate all crossing entry indices in ``[0, entries)``."""

    if entries < 0:
        raise ValueError("entries must be non-negative")
    return tuple(
        index
        for index in range(entries)
        if crosses_boundary(index, stride=stride, boundary=boundary, base_offset=base_offset)
    )


def per_block_crossings(
    block: int = FOE_BLOCK,
    *,
    stride: int = MT7621_FOE_ENTRY_SIZE,
    boundary: int = FOE_BOUNDARY,
    base_offset: int = 0,
) -> tuple[int, ...]:
    """Enumerate crossings in one block, relative to the block start."""

    return boundary_crossings(block, stride=stride, boundary=boundary, base_offset=base_offset)


def base_offsets_reproducing_source(
    *,
    block: int = FOE_BLOCK,
    stride: int = MT7621_FOE_ENTRY_SIZE,
    boundary: int = FOE_BOUNDARY,
) -> tuple[int, ...]:
    """Return every base offset whose per-block crossings equal the source skip list.

    An empty result means no fixed table-base alignment can produce the upstream list under the
    contiguous-entry model.
    """

    target = SOURCE_SKIP_LIST
    return tuple(
        offset
        for offset in range(boundary)
        if per_block_crossings(block, stride=stride, boundary=boundary, base_offset=offset) == target
    )


@dataclass(frozen=True)
class BoundaryReport:
    """A reproducible comparison of computed crossings and the source reservation."""

    stride: int
    boundary: int
    base_offset: int
    entries: int
    block: int
    computed_per_block: tuple[int, ...]
    source_per_block: tuple[int, ...]
    missing_per_block: tuple[int, ...]
    extra_per_block: tuple[int, ...]
    computed_reserved: int
    source_reserved: int
    usable_if_computed: int
    usable_if_source: int
    entry_115_range: tuple[int, int]
    entry_115_crosses: bool
    offsets_reproducing_source: tuple[int, ...]

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def build_report(
    *,
    entries: int = MT7621_FOE_ENTRIES,
    stride: int = MT7621_FOE_ENTRY_SIZE,
    boundary: int = FOE_BOUNDARY,
    block: int = FOE_BLOCK,
    base_offset: int = 0,
) -> BoundaryReport:
    """Build the full comparison report for the source geometry."""

    computed = per_block_crossings(block, stride=stride, boundary=boundary, base_offset=base_offset)
    source = SOURCE_SKIP_LIST
    computed_set = set(computed)
    source_set = set(source)
    return BoundaryReport(
        stride=stride,
        boundary=boundary,
        base_offset=base_offset,
        entries=entries,
        block=block,
        computed_per_block=computed,
        source_per_block=source,
        missing_per_block=tuple(index for index in computed if index not in source_set),
        extra_per_block=tuple(index for index in source if index not in computed_set),
        computed_reserved=len(computed) * (entries // block),
        source_reserved=len(source) * (entries // block),
        usable_if_computed=entries - len(computed) * (entries // block),
        usable_if_source=entries - len(source) * (entries // block),
        entry_115_range=entry_byte_range(115, stride=stride, base_offset=base_offset),
        entry_115_crosses=crosses_boundary(115, stride=stride, boundary=boundary, base_offset=base_offset),
        offsets_reproducing_source=base_offsets_reproducing_source(block=block, stride=stride, boundary=boundary),
    )


def maintainer_question() -> str:
    """A concise question for the driver maintainer; it does not assert a bug."""

    return (
        "The MT7621 FOE init code marks entries 12, 25, 38, 51, 76, 89 and 102 per 128 static as "
        "crossing a 1024-byte boundary. With 80-byte entries and a 1 KiB-aligned base, entry 115 "
        "(bytes 9200-9279) also crosses 9216. No fixed base offset reproduces the source list; the "
        "vendor two-way hash path can use odd second slots, while current upstream writes the exact "
        "hash entry. Is 115 intentionally excluded, or should it be reserved too? I have not run a "
        "hardware experiment and I am not asserting a bug; I am trying to establish the original "
        "hardware constraint before proposing a change."
    )


if __name__ == "__main__":
    print(json.dumps(build_report().as_dict(), indent=2))
