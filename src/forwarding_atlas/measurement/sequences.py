"""Sequence-number accounting for off-device measurement.

The harness sends payloads of ``(sequence number, send timestamp)`` and records which ones arrive.
Everything in this module is pure: it takes the two record lists and derives loss, duplication,
reordering and delay statistics. Keeping it free of sockets is deliberate — the arithmetic is the part
that must be testable without privileges or network access.
"""

from __future__ import annotations

import statistics
import struct
from collections.abc import Sequence
from typing import Any

PAYLOAD = struct.Struct("!QQ")
PAYLOAD_SIZE = PAYLOAD.size


def build_payload(sequence: int, send_ns: int) -> bytes:
    return PAYLOAD.pack(sequence, send_ns)


def parse_payload(data: bytes) -> tuple[int, int] | None:
    """Return ``(sequence, send_ns)``, or ``None`` for anything that is not one of our probes."""

    if len(data) < PAYLOAD_SIZE:
        return None
    return PAYLOAD.unpack_from(data)


def describe(values: Sequence[float]) -> dict[str, float]:
    """Distribution summary. Every reported statistic is over observed values only."""

    if not values:
        return {"count": 0}
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "min": float(ordered[0]),
        "median": float(statistics.median(ordered)),
        "mean": float(statistics.fmean(ordered)),
        "p95": float(ordered[min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))]),
        "max": float(ordered[-1]),
        "stdev": float(statistics.stdev(ordered)) if len(ordered) > 1 else 0.0,
    }


def analyze(
    sent: Sequence[tuple[int, int]],
    received: Sequence[tuple[int, int, int]],
    *,
    duration_seconds: float,
) -> dict[str, Any]:
    """Compare what was sent with what arrived.

    ``sent`` is ``[(sequence, send_ns)]`` in send order.
    ``received`` is ``[(sequence, send_ns, receive_ns)]`` in arrival order.

    Loss is computed on sequence numbers, not on counts, so a duplicated packet cannot hide a lost
    one. Reordering counts arrival-order inversions, which is stricter than "out of order relative to
    the maximum sequence seen": a packet that arrives late by one position is still reordered.
    """

    sent_sequences = [sequence for sequence, _ in sent]
    received_sequences = [sequence for sequence, _, _ in received]
    received_set = set(received_sequences)

    lost = [sequence for sequence in sent_sequences if sequence not in received_set]
    duplicated = len(received_sequences) - len(received_set)

    inversions = 0
    highest = -1
    for sequence in received_sequences:
        if sequence < highest:
            inversions += 1
        else:
            highest = sequence

    send_time = {sequence: send_ns for sequence, send_ns in sent}
    one_way_ns = [receive_ns - send_time[sequence] for sequence, _, receive_ns in received if sequence in send_time]
    inter_arrival_ns = [received[index][2] - received[index - 1][2] for index in range(1, len(received))]
    send_gaps_ns = [sent[index][1] - sent[index - 1][1] for index in range(1, len(sent))]

    window = duration_seconds if duration_seconds > 0 else 1.0
    # Rate over the *observed* span, not the nominal send window. Under a rate limiter the arrivals
    # are spread far beyond the offered window, and dividing by the nominal window would report the
    # offered rate as if it had been achieved.
    observed_span_ns = (received[-1][2] - received[0][2]) if len(received) > 1 else 0
    observed_span_seconds = observed_span_ns / 1e9
    return {
        "sent": len(sent_sequences),
        "received": len(received_sequences),
        "lost": len(lost),
        "lost_sequences_sample": lost[:10],
        "duplicated": duplicated,
        "reordered": inversions,
        "delivered_ratio": round(len(received_set) / len(sent_sequences), 6) if sent_sequences else 0.0,
        "loss_ratio": round(len(lost) / len(sent_sequences), 6) if sent_sequences else 0.0,
        "reorder_ratio": round(inversions / len(received_sequences), 6) if received_sequences else 0.0,
        "one_way_ns": describe(one_way_ns),
        "inter_arrival_ns": describe(inter_arrival_ns),
        "send_interval_ns": describe(send_gaps_ns),
        "achieved_rate_pps": round(len(sent_sequences) / window, 3),
        "received_rate_pps": round(len(received_sequences) / window, 3),
        "observed_span_seconds": round(observed_span_seconds, 6),
        "observed_rate_pps": (
            round((len(received_sequences) - 1) / observed_span_seconds, 3) if observed_span_seconds > 0 else 0.0
        ),
    }
