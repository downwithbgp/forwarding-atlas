from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import ipv6_intent  # noqa: E402


def _intent() -> dict:
    return {
        "schema_version": 1,
        "platform": "MT7621",
        "entry_format": "mtk-v1-80-ipv6-5t",
        "entry_layout": "upstream-v1",
        "claim_scope": "upstream-mt7621",
        "packet": {
            "family": "ipv6",
            "src": "2001:db8:1::1",
            "dst": "2001:db8:2::1",
            "next_header": 6,
            "src_port": 12345,
            "dst_port": 443,
            "flow_label": 0,
            "traffic_class": 0,
            "hop_limit": 64,
        },
        "match": "5tuple",
        "egress": {
            "kind": "gmac",
            "index": 1,
            "index_provenance": "source-derived; port numbering not verified",
        },
        "state": {"kind": "bind", "static": False, "lifecycle": "reactive_first_packet"},
        "l2": {"src_mac": "02:00:00:00:00:01", "dst_mac": "02:00:00:00:00:02"},
    }


def test_5tuple_intent_is_representable():
    result = ipv6_intent.evaluate_intent(_intent())
    assert result["status"] == "representable"
    assert result["entry_type"] == "MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T"
    assert result["no_hardware_write"] is True
    assert result["evidence_scope"]["silicon"] == "UNKNOWN"
    assert len(bytes.fromhex(result["entry_bytes_hex"])) == 80
    encoding = {item["field"]: item for item in result["field_encoding"]}
    assert encoding["dest_port"]["byte_offset"] == 36
    assert encoding["src_port"]["byte_offset"] == 38
    assert "dest_port" in result["match_fields"]
    assert "flow_label" in result["ignored_fields"]


def test_3tuple_intent_is_representable():
    intent = _intent()
    intent["match"] = "3tuple"
    intent["entry_format"] = "mtk-v1-80-ipv6-3t"
    intent["packet"] = {
        "family": "ipv6",
        "src": "2001:db8:1::1",
        "dst": "2001:db8:2::1",
        "next_header": 50,
    }
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "representable"
    assert result["entry_type"] == "MTK_PPE_PKT_TYPE_IPV6_ROUTE_3T"
    encoding = {item["field"]: item for item in result["field_encoding"]}
    assert encoding["protocol"]["byte_offset"] == 36
    assert encoding["protocol_pad"]["byte_offset"] == 37
    assert "protocol" in result["match_fields"]


def test_ipv4_source_is_rejected():
    intent = _intent()
    intent["packet"]["src"] = "192.0.2.1"
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "invalid"


def test_nat_operation_is_rejected():
    intent = _intent()
    intent["nat"] = True
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "invalid"
    assert "IPv4/NAT" in result["reasons"][0]


def test_5tuple_requires_tcp_or_udp():
    intent = _intent()
    intent["packet"]["next_header"] = 58
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "unsupported"


def test_3tuple_rejects_ports():
    intent = _intent()
    intent["match"] = "3tuple"
    intent["entry_format"] = "mtk-v1-80-ipv6-3t"
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "invalid"


def test_static_requires_proactive_lifecycle():
    intent = _intent()
    intent["state"]["static"] = True
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "invalid"
    assert "proactive_proposed" in result["reasons"][0]


def test_unknown_egress_is_unsupported():
    intent = _intent()
    intent["egress"] = {"kind": "wdma"}
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "unsupported"


def test_flow_label_is_ignored_not_matched():
    intent = _intent()
    intent["packet"]["flow_label"] = 12345
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "representable"
    assert "flow_label" in result["ignored_fields"]
    assert "flow_label" not in result["match_fields"]


def test_result_is_deterministic():
    first = ipv6_intent.evaluate_intent(copy.deepcopy(_intent()))
    second = ipv6_intent.evaluate_intent(copy.deepcopy(_intent()))
    assert first == second


def test_no_hardware_backend():
    source = (ROOT / "tools/ipv6_intent.py").read_text(encoding="utf-8")
    assert "/dev/mem" not in source
    assert "/dev/kmem" not in source
    assert "mmap" not in source
    assert "subprocess" not in source
    assert "os.system" not in source
    assert "open(" not in source


def test_ipv4_mapped_address_is_rejected():
    intent = _intent()
    intent["packet"]["src"] = "::ffff:192.0.2.1"
    result = ipv6_intent.evaluate_intent(intent)
    assert result["status"] == "invalid"


def test_boolean_integer_fields_are_rejected():
    intent = _intent()
    intent["packet"]["next_header"] = True
    assert ipv6_intent.evaluate_intent(intent)["status"] == "invalid"
    intent = _intent()
    intent["packet"]["src_port"] = True
    assert ipv6_intent.evaluate_intent(intent)["status"] == "invalid"


def test_claim_scope_is_echoed():
    result = ipv6_intent.evaluate_intent(_intent())
    assert result["evidence_scope"]["claim_scope"] == "upstream-mt7621"
    assert result["evidence_scope"]["mt7621_selection"] == "upstream-mt7621"


def test_timestamp_requires_refresh():
    result = ipv6_intent.evaluate_intent(_intent())
    assert result["timestamp_refresh_required"] is True
