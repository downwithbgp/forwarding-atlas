"""A reference stimulus universe, used only to classify an ambiguity.

This is **not** a pool the learner queries. It answers one narrow question after a search has
already stopped: do the surviving hypotheses differ on *any* stimulus in a universe strictly larger
than the tested pool? If they do, the search stopped because the pool did not cover the difference —
a statement about the experiment. If they do not, equivalence remains possible but unproven; this
module never converts "no witness found" into "proven equivalent".

The universe is deliberately broader along the axes the Phase II-A pool under-covered: more distinct
flows (to expose capacity and eviction), longer sequences (to expose history), larger time steps (to
expose timer interactions), and control-plane transitions interleaved with packets.
"""

from __future__ import annotations

import itertools
from typing import Any

from ..core import (
    AdvanceTime,
    Direction,
    FlushFlows,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    Stimulus,
    StimulusSequence,
)


def _packet(index: int, **overrides: Any) -> Packet:
    values: dict[str, Any] = {
        "src_addr": f"2001:db8:7a10::{index}",
        "dst_addr": f"2001:db8:7b10::{index}",
        "src_port": 51000 + index,
        "dst_port": 52000 + index,
        "frame_len": 256,
    }
    values.update(overrides)
    return Packet(**values)


def _seq(*items: Stimulus | Packet) -> StimulusSequence:
    return tuple(SendPacket(item) if isinstance(item, Packet) else item for item in items)


def reference_universe() -> tuple[StimulusSequence, ...]:
    """A superset stimulus set for ambiguity classification.

    Everything in this set is a *valid* experiment; nothing here is queried by default. The set
    includes patterns the designed pool omits: five-flow sequences, repeated flows separated by
    control operations, and long idle gaps.
    """

    flows = [_packet(index) for index in range(1, 7)]
    blocked = _packet(1, payload_tag="blocked")
    reverse = _packet(1, direction=Direction.REVERSE)
    icmp = _packet(9, protocol=Protocol.ICMPV6, src_port=0, dst_port=0)
    big = _packet(4, frame_len=1400)
    maxlen = _packet(5, frame_len=1518)
    vlan = _packet(1, vlan_tags=(200,))
    srv6 = _packet(1, srv6=True)
    vxlan = _packet(1, vxlan=True)
    fragmented = _packet(1, fragmented=True)
    ext = _packet(1, extension_headers=("hop_by_hop",))

    universe: list[StimulusSequence] = []

    # Repetition per flow, up to the depth at which warm-up differs.
    for flow in flows:
        for depth in (2, 3, 4, 6):
            universe.append(tuple(SendPacket(flow) for _ in range(depth)))

    # Capacity and eviction: every ordered triple of distinct flows, then revisit the first.
    for a, b, c in itertools.permutations(flows[:4], 3):
        universe.append(_seq(a, b, c, a))
        universe.append(_seq(a, b, c, a, a))
        universe.append(_seq(a, b, c, b, b))

    # History: intervening packets between two packets of one flow.
    for other in (blocked, icmp, big, maxlen, vlan, srv6, vxlan, fragmented, ext, reverse):
        universe.append(_seq(flows[0], flows[0], other))
        universe.append(_seq(flows[0], other, flows[0], flows[0]))

    # Directional establishment.
    universe.append(_seq(flows[0], reverse, flows[0]))
    universe.append(_seq(flows[0], reverse, reverse, flows[0]))

    # Time: idle gaps around and beyond the plausible timer boundaries.
    for ticks in (1, 2, 3, 4, 5, 6, 8):
        universe.append(_seq(flows[0], flows[0], AdvanceTime(ticks), flows[0]))
        universe.append(_seq(flows[0], flows[0], AdvanceTime(ticks), flows[0], AdvanceTime(ticks), flows[0]))

    # Repeated small steps, which exercise absolute-vs-idle timer differences.
    universe.append(
        _seq(
            flows[0],
            flows[0],
            AdvanceTime(2),
            flows[0],
            AdvanceTime(2),
            flows[0],
            AdvanceTime(2),
            flows[0],
        )
    )

    # Control-plane transitions interleaved with traffic.
    universe.append(_seq(flows[0], flows[0], SetOffload(False), SetOffload(True), flows[0]))
    universe.append(_seq(flows[0], flows[0], FlushFlows(), flows[0], flows[0]))
    universe.append(_seq(flows[0], SetOffload(False), flows[0], SetOffload(True), flows[0]))

    # Deduplicate while preserving order, so classification is reproducible.
    from ..manifest import canonical_json

    seen: set[str] = set()
    unique: list[StimulusSequence] = []
    for sequence in universe:
        key = canonical_json([item.to_dict() for item in sequence])
        if key in seen:
            continue
        seen.add(key)
        unique.append(sequence)
    return tuple(unique)


def universe_metadata() -> dict[str, Any]:
    return {
        "description": ("reference stimulus universe for ambiguity classification; never queried by the learner"),
        "sequence_count": len(reference_universe()),
        "axes": ["flow count", "repetition depth", "intervening stimuli", "timer gaps", "control plane"],
    }
