from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import foe_codec  # noqa: E402


def test_format_sizes_and_metadata():
    assert foe_codec.HNAT_SDK_V1_64.size == 64
    assert foe_codec.MTK_V1_80.size == 80
    metadata = {item["name"]: item for item in foe_codec.format_metadata()}
    assert set(metadata) == {
        "hnat-sdk-v1-64",
        "mtk-v1-80",
        "mtk-v1-80-ipv6-3t",
        "mtk-v1-80-ipv6-5t",
        "mtk-v1-80-ipv6-6rd",
    }


@pytest.mark.parametrize(
    "format_name,size",
    [
        ("hnat-sdk-v1-64", 64),
        ("mtk-v1-80", 80),
        ("mtk-v1-80-ipv6-3t", 80),
        ("mtk-v1-80-ipv6-5t", 80),
        ("mtk-v1-80-ipv6-6rd", 80),
    ],
)
def test_random_roundtrip_preserves_every_byte(format_name, size):
    rng = random.Random(20261207)
    for _ in range(100):
        raw = rng.randbytes(size)
        assert foe_codec.roundtrip(format_name, raw)


def test_unknown_bits_are_preserved():
    raw = bytearray(80)
    raw[77] |= 0x10  # bit 620: outside every known V1 field
    decoded = foe_codec.decode("mtk-v1-80", bytes(raw))
    encoded = foe_codec.encode("mtk-v1-80", decoded["fields"], base=bytes(raw))
    assert encoded == bytes(raw)


def test_vendor_bind_fields_roundtrip():
    fields = {
        "state": 2,
        "packet_type": 0,
        "orig_src_ip": 0x01020304,
        "orig_dest_ip": 0x05060708,
        "orig_src_port": 1234,
        "orig_dest_port": 80,
        "new_src_ip": 0x0A000001,
        "new_dest_ip": 0x0A000002,
        "new_src_port": 4321,
        "new_dest_port": 443,
        "qid": 1,
        "fqos": 1,
        "destination_port": 1,
        "port_account_group": 5,
        "dscp": 46,
    }
    raw = foe_codec.encode("hnat-sdk-v1-64", fields)
    decoded = foe_codec.decode("hnat-sdk-v1-64", raw)
    assert decoded["view"] == "bind"
    assert decoded["packet_type"] == "ipv4_hnapt"
    for name, value in fields.items():
        assert decoded["fields"][name] == value


def test_vendor_unbind_view_roundtrip():
    fields = {"state": 1, "timestamp_unbind": 0x5A, "packet_count_unbind": 42, "prebind_unbind": 1}
    raw = foe_codec.encode("hnat-sdk-v1-64", fields)
    decoded = foe_codec.decode("hnat-sdk-v1-64", raw)
    assert decoded["view"] == "unbind"
    for name, value in fields.items():
        assert decoded["fields"][name] == value


def test_upstream_v1_ipv4_fields_roundtrip():
    fields = {
        "state": 2,
        "packet_type": 0,
        "timestamp": 0x1234,
        "orig_src_ip": 0x0A000001,
        "orig_dest_ip": 0x0A000002,
        "qid": 3,
        "dscp": 46,
    }
    raw = foe_codec.encode("mtk-v1-80", fields)
    decoded = foe_codec.decode("mtk-v1-80", raw)
    assert decoded["packet_type"] == "ipv4_hnapt"
    assert decoded["body_supported"] is True
    for name, value in fields.items():
        assert decoded["fields"][name] == value


def test_v1_non_ipv4_body_is_not_reinterpreted_as_ipv4():
    raw = foe_codec.encode("mtk-v1-80", {"state": 2, "packet_type": 4})
    decoded = foe_codec.decode("mtk-v1-80", raw)
    assert decoded["packet_type"] == "ipv6_3t"
    assert decoded["body_supported"] is False
    assert "orig_src_ip" not in decoded["fields"]


def test_v1_non_ipv4_body_field_is_rejected():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode("mtk-v1-80", {"packet_type": 4, "orig_src_ip": 0x20010DB8})


def test_out_of_range_field_is_rejected():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode("hnat-sdk-v1-64", {"qid": 16})


def test_wrong_length_is_rejected():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.decode("hnat-sdk-v1-64", bytes(63))


def test_view_mismatch_is_rejected():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode("hnat-sdk-v1-64", {"timestamp_bind": 1}, view="unbind")


def test_cli_decode_outputs_json():
    raw = foe_codec.encode("hnat-sdk-v1-64", {"state": 2, "packet_type": 0, "qid": 1})
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools/foe_codec.py"),
            "decode",
            "--format",
            "hnat-sdk-v1-64",
            "--hex",
            raw.hex(),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    decoded = json.loads(result.stdout)
    assert decoded["format"] == "hnat-sdk-v1-64"
    assert decoded["fields"]["qid"] == 1


def test_codec_has_no_hardware_backend():
    source = (ROOT / "tools/foe_codec.py").read_text(encoding="utf-8")
    assert "/dev/mem" not in source
    assert "/dev/kmem" not in source
    assert "mmap" not in source
    assert "open(" not in source


def test_v1_ipv6_ib2_fields_are_kept():
    raw = foe_codec.encode("mtk-v1-80-ipv6-3t", {"state": 2, "packet_type": 4, "qid": 1, "dscp": 46})
    decoded = foe_codec.decode("mtk-v1-80-ipv6-3t", raw)
    assert decoded["body_supported"] is True
    assert decoded["fields"]["qid"] == 1
    assert decoded["fields"]["dscp"] == 46
    assert "orig_src_ip" not in decoded["fields"]


def test_v1_ipv6_3t_fields_roundtrip():
    fields = {
        "state": 2,
        "packet_type": 4,
        "src_ip_0": 0x20010DB8,
        "src_ip_3": 1,
        "dest_ip_0": 0x20010DB8,
        "dest_ip_3": 2,
        "protocol": 50,
        "protocol_pad": 0xA5A5A5,
        "qid": 2,
        "dscp": 46,
    }
    raw = foe_codec.encode("mtk-v1-80-ipv6-3t", fields)
    decoded = foe_codec.decode("mtk-v1-80-ipv6-3t", raw)
    assert decoded["packet_type"] == "ipv6_3t"
    assert decoded["body_supported"] is True
    for name, value in fields.items():
        assert decoded["fields"][name] == value


def test_v1_ipv6_5t_fields_roundtrip():
    fields = {
        "state": 2,
        "packet_type": 5,
        "src_ip_0": 0x20010DB8,
        "src_ip_3": 1,
        "dest_ip_0": 0x20010DB8,
        "dest_ip_3": 2,
        "dest_port": 443,
        "src_port": 12345,
        "qid": 3,
        "dscp": 46,
    }
    raw = foe_codec.encode("mtk-v1-80-ipv6-5t", fields)
    decoded = foe_codec.decode("mtk-v1-80-ipv6-5t", raw)
    assert decoded["packet_type"] == "ipv6_5t"
    assert decoded["body_supported"] is True
    for name, value in fields.items():
        assert decoded["fields"][name] == value


def test_v1_ipv6_6rd_fields_roundtrip():
    fields = {
        "state": 2,
        "packet_type": 7,
        "src_ip_0": 0x20010DB8,
        "dest_ip_0": 0x20010DB8,
        "dest_port": 443,
        "src_port": 12345,
        "tunnel_src_ip": 0x0A000001,
        "tunnel_dest_ip": 0x0A000002,
        "hdr_csum": 0xBEEF,
        "tunnel_dscp": 46,
        "tunnel_ttl": 64,
        "flag": 1,
        "pad": 0,
        "per_flow_6rd_id": 7,
        "pad2": 0,
        "qid": 1,
    }
    raw = foe_codec.encode("mtk-v1-80-ipv6-6rd", fields)
    decoded = foe_codec.decode("mtk-v1-80-ipv6-6rd", raw)
    assert decoded["packet_type"] == "ipv6_6rd"
    assert decoded["body_supported"] is True
    for name, value in fields.items():
        assert decoded["fields"][name] == value


def test_v1_ipv6_5t_port_order_and_offsets():
    raw = foe_codec.encode(
        "mtk-v1-80-ipv6-5t",
        {
            "state": 2,
            "packet_type": 5,
            "src_ip_0": 0x20010DB8,
            "src_ip_3": 1,
            "dest_ip_0": 0x20010DB8,
            "dest_ip_3": 2,
            "dest_port": 443,
            "src_port": 12345,
            "qid": 3,
            "etype": 0x86DD,
        },
    )
    assert raw[4:8] == (0x20010DB8).to_bytes(4, "little")
    assert raw[16:20] == (1).to_bytes(4, "little")
    assert raw[20:24] == (0x20010DB8).to_bytes(4, "little")
    assert raw[32:36] == (2).to_bytes(4, "little")
    assert raw[36:38] == (443).to_bytes(2, "little")
    assert raw[38:40] == (12345).to_bytes(2, "little")
    assert raw[56] & 0x0F == 3
    assert raw[62:64] == (0x86DD).to_bytes(2, "little")
    assert raw[60:62] == b"\x00\x00"


def test_v1_ipv6_3t_protocol_and_pad():
    raw = foe_codec.encode(
        "mtk-v1-80-ipv6-3t",
        {"state": 2, "packet_type": 4, "protocol": 6, "protocol_pad": 0xA5A5A5},
    )
    assert raw[36] == 6
    assert raw[37:40] == b"\xa5\xa5\xa5"


def test_v1_ipv6_wrong_packet_type_is_rejected():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode(
            "mtk-v1-80-ipv6-5t",
            {"packet_type": 4, "dest_port": 443},
        )


def test_v1_ipv6_3t_rejects_ports():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode(
            "mtk-v1-80-ipv6-3t",
            {"packet_type": 4, "dest_port": 443},
        )


def test_reserved_field_cannot_be_changed():
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode("mtk-v1-80-ipv6-5t", {"packet_type": 5, "_rsv0": 1})
    with pytest.raises(foe_codec.CodecError):
        foe_codec.encode("mtk-v1-80", {"packet_type": 0, "reserved_0": 1})
