from __future__ import annotations

import pytest

from forwarding_atlas.core import (
    AdvanceTime,
    Direction,
    FlushFlows,
    LatencyBucket,
    Observation,
    Outcome,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    observations_compatible,
    sequence_from_dicts,
    sequence_to_dicts,
    stimulus_from_dict,
)


def test_packet_roundtrip():
    packet = Packet(
        frame_len=512,
        protocol=Protocol.TCP,
        src_addr="2001:db8:1::1",
        dst_addr="2001:db8:2::2",
        src_port=1234,
        dst_port=443,
        flow_label=7,
        traffic_class=46,
        hop_limit=32,
        extension_headers=("destination_options",),
        vlan_tags=(100,),
        payload_tag="test",
    )
    assert Packet.from_dict(packet.to_dict()) == packet


def test_packet_is_ipv6_only():
    with pytest.raises(ValueError, match="IPv6"):
        Packet(src_addr="192.0.2.1", dst_addr="2001:db8::1")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"frame_len": 10},
        {"frame_len": 9001},
        {"flow_label": 0x100000},
        {"traffic_class": 256},
        {"hop_limit": 256},
        {"extension_headers": ("unknown",)},
        {"vlan_tags": (1, 2, 3)},
        {"payload_tag": ""},
    ],
)
def test_packet_rejects_invalid_values(kwargs):
    with pytest.raises(ValueError):
        Packet(**kwargs)


def test_flow_key_ignores_non_key_fields():
    base = Packet()
    variant = Packet(flow_label=7, vlan_tags=(100,), srv6=True, payload_tag="other")
    assert base.flow_key() == variant.flow_key()


def test_stimulus_roundtrip():
    packet = Packet()
    stimuli = [
        SendPacket(packet),
        AdvanceTime(3),
        SetOffload(False),
        FlushFlows(),
    ]
    for stimulus in stimuli:
        assert stimulus_from_dict(stimulus.to_dict()) == stimulus


def test_sequence_roundtrip():
    sequence = (SendPacket(Packet()), AdvanceTime(2), FlushFlows())
    raw = sequence_to_dicts(sequence)
    assert sequence_from_dicts(raw) == sequence


def test_observation_roundtrip():
    observation = Observation(
        outcome=Outcome.FORWARDED_HARDWARE,
        egress_port=2,
        latency_bucket=LatencyBucket.LOW,
        note="test",
    )
    assert Observation.from_dict(observation.to_dict()) == observation


def test_unknown_is_compatible_with_any_prediction():
    predicted = Observation(Outcome.FORWARDED_HARDWARE, egress_port=2, latency_bucket=LatencyBucket.LOW)
    actual = Observation(Outcome.UNKNOWN, latency_bucket=LatencyBucket.UNKNOWN)
    assert observations_compatible(predicted, actual)


def test_known_observation_requires_exact_match():
    predicted = Observation(Outcome.FORWARDED_HARDWARE, egress_port=2, latency_bucket=LatencyBucket.LOW)
    actual = Observation(Outcome.FORWARDED_SOFTWARE, egress_port=2, latency_bucket=LatencyBucket.HIGH)
    assert not observations_compatible(predicted, actual)


def test_direction_and_protocol_enums_accept_strings():
    packet = Packet(protocol="tcp", direction="reverse")
    assert packet.protocol is Protocol.TCP
    assert packet.direction is Direction.REVERSE
