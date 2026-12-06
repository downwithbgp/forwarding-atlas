"""Behavioural tests for the independently authored blind devices.

Each test pins the property that makes one device distinguishable from a plain single-table flow
cache, using only the externally visible observations.
"""

from __future__ import annotations

from collections.abc import Sequence

from forwarding_atlas.core import (
    AdvanceTime,
    LatencyBucket,
    Observation,
    Outcome,
    Packet,
    SendPacket,
    Stimulus,
)
from forwarding_atlas.independent.blind_duts import (
    AbsoluteDecayDut,
    LenientWarmupDut,
    PortParityDut,
    TrafficClassGatedDut,
)


def _send(packet: Packet) -> SendPacket:
    return SendPacket(packet=packet)


def _outcomes(observations: Sequence[Observation]) -> list[Outcome]:
    return [observation.outcome for observation in observations]


def _forwarded(observations: Sequence[Observation]) -> list[Observation]:
    return [observation for observation in observations if observation.outcome is not Outcome.NO_OUTPUT]


def test_traffic_class_above_threshold_never_accelerates() -> None:
    dut = TrafficClassGatedDut()
    marked = Packet(traffic_class=200, src_port=21001, dst_port=22001)

    observations = dut.execute_sequence(tuple(_send(marked) for _ in range(6)))

    assert _outcomes(observations) == [Outcome.FORWARDED_SOFTWARE] * 6
    assert all(observation.latency_bucket is LatencyBucket.HIGH for observation in observations)
    assert all(observation.egress_port == marked.egress_port for observation in observations)
    assert all(observation.observer_id == "blind-dut" for observation in observations)
    assert all(observation.note == "" for observation in observations)

    # Identical repetition, only the traffic class differs: the gate, not the repetition, decides.
    dut.reset()
    at_gate = Packet(traffic_class=32, src_port=21001, dst_port=22001)
    gated_observations = dut.execute_sequence(tuple(_send(at_gate) for _ in range(3)))

    assert _outcomes(gated_observations) == [
        Outcome.FORWARDED_SOFTWARE,
        Outcome.FORWARDED_HARDWARE,
        Outcome.FORWARDED_HARDWARE,
    ]
    assert gated_observations[1].latency_bucket is LatencyBucket.LOW


def test_warmup_third_packet_is_software_and_fourth_is_hardware() -> None:
    dut = LenientWarmupDut()
    packet = Packet(src_port=21002, dst_port=22002)

    observations = dut.execute_sequence(tuple(_send(packet) for _ in range(5)))

    assert _outcomes(observations) == [
        Outcome.FORWARDED_SOFTWARE,
        Outcome.FORWARDED_SOFTWARE,
        Outcome.FORWARDED_SOFTWARE,
        Outcome.FORWARDED_HARDWARE,
        Outcome.FORWARDED_HARDWARE,
    ]
    assert [observation.latency_bucket for observation in observations] == [
        LatencyBucket.HIGH,
        LatencyBucket.HIGH,
        LatencyBucket.HIGH,
        LatencyBucket.LOW,
        LatencyBucket.LOW,
    ]


def test_continuously_active_flow_decays_after_six_ticks() -> None:
    dut = AbsoluteDecayDut()
    packet = Packet(src_port=21003, dst_port=22003)
    sequence: tuple[Stimulus, ...] = (
        _send(packet),
        AdvanceTime(ticks=2),
        _send(packet),
        AdvanceTime(ticks=2),
        _send(packet),
        AdvanceTime(ticks=2),
        _send(packet),
    )

    observations = dut.execute_sequence(sequence)
    forwarded = _forwarded(observations)

    # Every gap is 2 ticks, below the 3-tick idle timer, so only the age bound can explain the drop.
    assert len(forwarded) == 4
    assert _outcomes(forwarded) == [
        Outcome.FORWARDED_SOFTWARE,
        Outcome.FORWARDED_HARDWARE,
        Outcome.FORWARDED_HARDWARE,
        Outcome.FORWARDED_SOFTWARE,
    ]
    assert _outcomes(observations[1::2]) == [Outcome.NO_OUTPUT] * 3
    assert all(observation.latency_bucket is LatencyBucket.NONE for observation in observations[1::2])


def test_odd_source_port_flow_never_accelerates() -> None:
    dut = PortParityDut()
    odd = Packet(src_port=21001, dst_port=22004)

    observations = dut.execute_sequence(tuple(_send(odd) for _ in range(6)))

    assert _outcomes(observations) == [Outcome.FORWARDED_SOFTWARE] * 6
    assert all(observation.latency_bucket is LatencyBucket.HIGH for observation in observations)

    # A sibling flow that differs only in the parity of its source port does accelerate.
    dut.reset()
    even = Packet(src_port=21002, dst_port=22004)
    even_observations = dut.execute_sequence(tuple(_send(even) for _ in range(3)))

    assert _outcomes(even_observations) == [
        Outcome.FORWARDED_SOFTWARE,
        Outcome.FORWARDED_HARDWARE,
        Outcome.FORWARDED_HARDWARE,
    ]
