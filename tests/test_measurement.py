from __future__ import annotations

import os

import pytest

from forwarding_atlas.measurement.sequences import (
    PAYLOAD_SIZE,
    analyze,
    build_payload,
    describe,
    parse_payload,
)


def test_payload_roundtrip():
    payload = build_payload(42, 1_234_567_890)
    assert len(payload) == PAYLOAD_SIZE
    assert parse_payload(payload) == (42, 1_234_567_890)


def test_payload_rejects_short_input():
    assert parse_payload(b"\x00" * (PAYLOAD_SIZE - 1)) is None


def test_analyze_counts_loss_by_sequence_number():
    sent = [(0, 100), (1, 200), (2, 300), (3, 400)]
    received = [(0, 100, 150), (2, 300, 360), (3, 400, 470)]
    report = analyze(sent, received, duration_seconds=0.004)
    assert report["sent"] == 4
    assert report["received"] == 3
    assert report["lost"] == 1
    assert report["lost_sequences_sample"] == [1]
    assert report["loss_ratio"] == 0.25
    assert report["duplicated"] == 0


def test_duplicate_cannot_hide_a_lost_packet():
    """Counts and sequence numbers disagree here; the sequence numbers are the truth."""

    sent = [(0, 100), (1, 200), (2, 300)]
    received = [(0, 100, 120), (0, 100, 130), (2, 300, 340)]
    report = analyze(sent, received, duration_seconds=0.003)
    assert report["received"] == 3
    assert report["lost"] == 1
    assert report["duplicated"] == 1
    assert report["lost_sequences_sample"] == [1]


def test_reordering_counts_arrival_inversions():
    sent = [(0, 100), (1, 200), (2, 300), (3, 400)]
    received = [(0, 100, 110), (2, 300, 320), (1, 200, 330), (3, 400, 440)]
    report = analyze(sent, received, duration_seconds=0.004)
    assert report["reordered"] == 1
    assert report["lost"] == 0


def test_in_order_arrivals_report_no_reordering():
    sent = [(0, 100), (1, 200), (2, 300)]
    received = [(0, 100, 110), (1, 200, 220), (2, 300, 330)]
    assert analyze(sent, received, duration_seconds=0.003)["reordered"] == 0


def test_one_way_delay_uses_send_and_receive_timestamps():
    sent = [(0, 1_000), (1, 2_000)]
    received = [(0, 1_000, 1_500), (1, 2_000, 2_250)]
    report = analyze(sent, received, duration_seconds=0.002)
    assert report["one_way_ns"]["count"] == 2
    # Sequence 0 took 500 ns, sequence 1 took 250 ns.
    assert report["one_way_ns"]["min"] == 250.0
    assert report["one_way_ns"]["max"] == 500.0


def test_unknown_sequence_in_received_is_ignored_for_delay():
    sent = [(0, 1_000)]
    received = [(7, 9_999, 10_500)]
    report = analyze(sent, received, duration_seconds=0.001)
    assert report["one_way_ns"]["count"] == 0
    assert report["lost"] == 1


def test_describe_handles_empty_and_single_values():
    assert describe([]) == {"count": 0}
    single = describe([5.0])
    assert single["count"] == 1
    assert single["median"] == 5.0
    assert single["stdev"] == 0.0


def test_describe_percentiles_are_ordered():
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    summary = describe(values)
    assert summary["min"] <= summary["p95"] <= summary["max"]
    assert summary["min"] == 1.0
    assert summary["max"] == 5.0


def test_empty_run_does_not_divide_by_zero():
    report = analyze([], [], duration_seconds=0.0)
    assert report["sent"] == 0
    assert report["loss_ratio"] == 0.0
    assert report["delivered_ratio"] == 0.0


# ---------------------------------------------------------------------------
# Privileged integration test. Opt in with FORWARDING_ATLAS_NETNS=1.
# This is generic-Linux virtual-Ethernet evidence: it says nothing about physical
# Ethernet, the ER-X or Raspberry Pi hardware, and must not be reported as such.


@pytest.mark.netns
def test_namespace_harness_delivers_probes_and_cleans_up():
    if not os.environ.get("FORWARDING_ATLAS_NETNS"):
        pytest.skip("set FORWARDING_ATLAS_NETNS=1 to run the namespace measurement harness")

    from forwarding_atlas.measurement.harness import MeasurementHarness

    harness = MeasurementHarness()
    names = harness.layout.all
    with harness:
        report = harness.run_trial(count=40, interval_ms=5.0, timeout_s=5.0)
    # Delivery is the point: a harness that cannot carry its own probes measures nothing.
    assert report["sent"] == 40
    assert report["received"] == 40
    assert report["lost"] == 0
    # A veth pair on one kernel must not show multi-millisecond one-way delay. A large value here
    # means neighbour discovery or scheduling crept into the measured path.
    median = report["one_way_ns"]["median"]
    assert median is not None
    assert median < 50_000_000, f"implausible one-way delay on veth: {median} ns"

    import subprocess

    listing = subprocess.run(["sudo", "-n", "ip", "netns", "list"], capture_output=True, text=True, check=False).stdout
    for name in names:
        assert name not in listing, f"harness left namespace {name} behind"
