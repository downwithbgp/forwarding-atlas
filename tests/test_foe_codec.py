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
    assert set(metadata) == {"hnat-sdk-v1-64", "mtk-v1-80"}


@pytest.mark.parametrize("format_name,size", [("hnat-sdk-v1-64", 64), ("mtk-v1-80", 80)])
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
    raw = foe_codec.encode("mtk-v1-80", {"state": 2, "packet_type": 4, "qid": 1, "dscp": 46})
    decoded = foe_codec.decode("mtk-v1-80", raw)
    assert decoded["body_supported"] is False
    assert decoded["fields"]["qid"] == 1
    assert decoded["fields"]["dscp"] == 46
    assert "orig_src_ip" not in decoded["fields"]
