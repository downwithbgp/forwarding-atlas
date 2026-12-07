#!/usr/bin/env python3
"""Offline IPv6 forwarding-intent validator.

This tool converts an IPv6-only forwarding intent into a source-derived V1 FOE entry report. It has
no MMIO, DMA, module or write backend: the report is data, not a hardware action. It rejects IPv4,
NAT/NAPT and unknown/unsafe requests rather than silently falling back to software.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any

import foe_codec

ALLOWED_TOP_LEVEL = {
    "schema_version",
    "platform",
    "entry_format",
    "entry_layout",
    "claim_scope",
    "packet",
    "match",
    "egress",
    "state",
    "l2",
}
ALLOWED_PACKET = {
    "family",
    "src",
    "dst",
    "next_header",
    "src_port",
    "dst_port",
    "flow_label",
    "traffic_class",
    "hop_limit",
}
FORMAT_FOR_MATCH = {
    "3tuple": "mtk-v1-80-ipv6-3t",
    "5tuple": "mtk-v1-80-ipv6-5t",
}
PACKET_TYPE_FOR_MATCH = {"3tuple": 4, "5tuple": 5}
ENTRY_TYPE_FOR_MATCH = {
    "3tuple": "MTK_PPE_PKT_TYPE_IPV6_ROUTE_3T",
    "5tuple": "MTK_PPE_PKT_TYPE_IPV6_ROUTE_5T",
}
CLAIM_SCOPES = {"upstream-generic", "upstream-mt7621"}
LIFECYCLES = {"reactive_first_packet", "proactive_proposed"}
MAC_RE = re.compile(r"^[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}$")
HARDWARE_ACCESS_NOTE = "offline only: no hardware write backend is implemented"


def _invalid(reason: str) -> dict[str, Any]:
    return {
        "status": "invalid",
        "reasons": [reason],
        "no_hardware_write": True,
        "note": HARDWARE_ACCESS_NOTE,
    }


def _unsupported(reason: str) -> dict[str, Any]:
    return {
        "status": "unsupported",
        "reasons": [reason],
        "no_hardware_write": True,
        "note": HARDWARE_ACCESS_NOTE,
    }


def _contains_forbidden_key(value: Any) -> str | None:
    if isinstance(value, dict):
        for key in value:
            lowered = str(key).lower()
            for token in ("ipv4", "nat", "napt", "translate"):
                if token in lowered:
                    return str(key)
            found = _contains_forbidden_key(value[key])
            if found:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _contains_forbidden_key(item)
            if found:
                return found
    return None


def _parse_mac(value: Any, field: str) -> bytes:
    if not isinstance(value, str) or not MAC_RE.fullmatch(value):
        raise ValueError(f"{field}: expected a colon-separated MAC address")
    return bytes.fromhex(value.replace(":", ""))


def _ipv6(value: Any, field: str) -> ipaddress.IPv6Address:
    if not isinstance(value, str):
        raise ValueError(f"{field}: expected an IPv6 address string")
    try:
        address = ipaddress.IPv6Address(value)
    except ValueError as exc:
        raise ValueError(f"{field}: not an IPv6 address: {value!r}") from exc
    if address.ipv4_mapped is not None or "." in value:
        raise ValueError(f"{field}: IPv4-mapped/compatible IPv6 addresses are out of scope")
    return address


def _words(address: ipaddress.IPv6Address) -> list[int]:
    value = int(address)
    return [(value >> (96 - 32 * index)) & 0xFFFFFFFF for index in range(4)]


def _validate(intent: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Return (normalized, status, reason). Exactly one of normalized/status is set."""
    forbidden = _contains_forbidden_key(intent)
    if forbidden:
        return None, "invalid", f"IPv4/NAT operation is out of scope: {forbidden}"
    if set(intent) - ALLOWED_TOP_LEVEL:
        return None, "invalid", f"unknown top-level key(s): {sorted(set(intent) - ALLOWED_TOP_LEVEL)}"
    missing = ALLOWED_TOP_LEVEL - set(intent)
    if missing:
        return None, "invalid", f"missing top-level key(s): {sorted(missing)}"
    if intent["schema_version"] != 1:
        return None, "invalid", "schema_version must be 1"
    if intent["platform"] != "MT7621":
        return None, "invalid", "platform must be MT7621"
    if intent["entry_layout"] != "upstream-v1":
        return None, "invalid", "entry_layout must be upstream-v1"
    if intent["claim_scope"] not in CLAIM_SCOPES:
        return None, "invalid", "claim_scope must be upstream-generic or upstream-mt7621"
    match = intent["match"]
    if match not in FORMAT_FOR_MATCH:
        return None, "invalid", "match must be 3tuple or 5tuple"
    if intent["entry_format"] != FORMAT_FOR_MATCH[match]:
        return None, "invalid", "entry_format does not match the selected match mode"

    packet = intent["packet"]
    if not isinstance(packet, dict):
        return None, "invalid", "packet must be an object"
    if set(packet) - ALLOWED_PACKET:
        return None, "invalid", f"unknown packet key(s): {sorted(set(packet) - ALLOWED_PACKET)}"
    if packet.get("family") != "ipv6":
        return None, "invalid", "packet.family must be ipv6"
    src = _ipv6(packet.get("src"), "packet.src")
    dst = _ipv6(packet.get("dst"), "packet.dst")
    next_header = packet.get("next_header")
    if type(next_header) is not int or not 0 <= next_header <= 255:
        return None, "invalid", "packet.next_header must be an integer 0..255"
    for name, default, maximum in (
        ("flow_label", 0, 0xFFFFF),
        ("traffic_class", 0, 0xFF),
        ("hop_limit", 64, 0xFF),
    ):
        value = packet.get(name, default)
        if type(value) is not int or not 0 <= value <= maximum:
            return None, "invalid", f"packet.{name} must be an integer 0..{maximum}"

    if match == "3tuple":
        if "src_port" in packet or "dst_port" in packet:
            return None, "invalid", "3tuple intent must not carry transport ports"
        src_port = dst_port = None
    else:
        if next_header not in (6, 17):
            return None, "unsupported", "5tuple offload requires TCP or UDP"
        src_port = packet.get("src_port")
        dst_port = packet.get("dst_port")
        if type(src_port) is not int or not 0 <= src_port <= 65535:
            return None, "invalid", "5tuple intent requires src_port 0..65535"
        if type(dst_port) is not int or not 0 <= dst_port <= 65535:
            return None, "invalid", "5tuple intent requires dst_port 0..65535"

    state = intent["state"]
    if not isinstance(state, dict) or set(state) != {"kind", "static", "lifecycle"}:
        return None, "invalid", "state must contain kind, static and lifecycle"
    if state["kind"] != "bind":
        return None, "invalid", "state.kind must be bind"
    if not isinstance(state["static"], bool):
        return None, "invalid", "state.static must be a boolean"
    if state["lifecycle"] not in LIFECYCLES:
        return None, "invalid", "state.lifecycle is not recognized"
    if state["static"] and state["lifecycle"] != "proactive_proposed":
        return None, "invalid", "static state requires lifecycle proactive_proposed"

    egress = intent["egress"]
    if not isinstance(egress, dict) or "kind" not in egress:
        return None, "invalid", "egress must contain kind"
    egress_kind = egress["kind"]
    if egress_kind not in {"gmac", "dsa", "cpu"}:
        return None, "unsupported", f"egress kind is not representable: {egress_kind!r}"
    if set(egress) - {"kind", "index", "index_provenance"}:
        return None, "invalid", "unknown egress key(s)"
    index = egress.get("index")
    if egress_kind == "gmac" and (type(index) is not int or index not in (0, 1, 2)):
        return None, "invalid", "gmac egress requires index 0..2"
    if egress_kind == "dsa" and (type(index) is not int or index not in range(7)):
        return None, "invalid", "dsa egress requires index 0..6"
    if egress_kind == "cpu" and "index" in egress:
        return None, "invalid", "cpu egress must not carry an index"

    l2 = intent["l2"]
    if not isinstance(l2, dict) or set(l2) != {"src_mac", "dst_mac"}:
        return None, "invalid", "l2 must contain src_mac and dst_mac"
    src_mac = _parse_mac(l2["src_mac"], "l2.src_mac")
    dst_mac = _parse_mac(l2["dst_mac"], "l2.dst_mac")
    if dst_mac[0] & 1:
        return None, "invalid", "l2.dst_mac must be unicast for this intent"

    normalized = {
        "src": src,
        "dst": dst,
        "next_header": next_header,
        "src_port": src_port,
        "dst_port": dst_port,
        "match": match,
        "entry_format": intent["entry_format"],
        "claim_scope": intent["claim_scope"],
        "state": state,
        "egress": egress,
        "src_mac": src_mac,
        "dst_mac": dst_mac,
    }
    return normalized, None, None


def evaluate_intent(intent: dict[str, Any]) -> dict[str, Any]:
    """Validate an IPv6 intent and return a deterministic report. Never writes hardware."""
    if not isinstance(intent, dict):
        return _invalid("intent must be an object")
    try:
        normalized, status, reason = _validate(intent)
    except ValueError as exc:
        return _invalid(str(exc))
    if status == "invalid":
        return _invalid(reason or "invalid intent")
    if status == "unsupported":
        return _unsupported(reason or "unsupported intent")
    assert normalized is not None

    match = normalized["match"]
    packet_type = PACKET_TYPE_FOR_MATCH[match]
    src_words = _words(normalized["src"])
    dst_words = _words(normalized["dst"])
    fields: dict[str, int] = {
        "state": 2,
        "packet_type": packet_type,
        "ttl": 1,
        "cache": 1,
        "udp": int(normalized["next_header"] == 17),
    }
    for index, value in enumerate(src_words):
        fields[f"src_ip_{index}"] = value
    for index, value in enumerate(dst_words):
        fields[f"dest_ip_{index}"] = value
    if match == "3tuple":
        fields["protocol"] = normalized["next_header"]
        fields["protocol_pad"] = 0xA5A5A5
    else:
        fields["dest_port"] = normalized["dst_port"]
        fields["src_port"] = normalized["src_port"]

    fields.update(
        {
            "qid": 0,
            "pse_qos": 0,
            "destination_port": 0,
            "multicast": 0,
            "mib_count": 0,
            "port_meter_group": 0x3F,
            "port_account_group": 0x1F,
            "dscp": 0,
            "vlan1": 0,
            "etype": 0x86DD,
            "dest_mac_hi": int.from_bytes(normalized["dst_mac"][:4], "big"),
            "vlan2": 0,
            "dest_mac_lo": int.from_bytes(normalized["dst_mac"][4:], "big"),
            "src_mac_hi": int.from_bytes(normalized["src_mac"][:4], "big"),
            "pppoe_id": 0,
            "src_mac_lo": int.from_bytes(normalized["src_mac"][4:], "big"),
        }
    )

    fmt = foe_codec.get_format(normalized["entry_format"])
    raw = foe_codec.encode(normalized["entry_format"], fields)
    encoding = []
    for name, value in fields.items():
        field = fmt.field(name)
        encoding.append(
            {
                "field": name,
                "byte_offset": field.byte_offset,
                "width": field.width,
                "value": value,
            }
        )

    match_fields = [f"src_ip_{index}" for index in range(4)] + [f"dest_ip_{index}" for index in range(4)]
    if match == "3tuple":
        match_fields.append("protocol")
    else:
        match_fields.extend(["dest_port", "src_port"])
        match_fields.append("udp")

    return {
        "status": "representable",
        "reasons": ["source-derived V1 entry representation; no hardware write is performed"],
        "no_hardware_write": True,
        "note": HARDWARE_ACCESS_NOTE,
        "platform": "MT7621",
        "entry_format": normalized["entry_format"],
        "entry_type": ENTRY_TYPE_FOR_MATCH[match],
        "entry_size": len(raw),
        "entry_bytes_hex": raw.hex(),
        "timestamp_refresh_required": True,
        "match": match,
        "match_fields": match_fields,
        "ignored_fields": [
            "flow_label",
            "traffic_class",
            "hop_limit",
            "vlan1",
            "vlan2",
            "pppoe_id",
        ],
        "packet": {
            "family": "ipv6",
            "src": str(normalized["src"]),
            "dst": str(normalized["dst"]),
            "next_header": normalized["next_header"],
            "src_port": normalized["src_port"],
            "dst_port": normalized["dst_port"],
        },
        "field_encoding": encoding,
        "egress": {
            **normalized["egress"],
            "encoding": "unresolved: destination-port mapping is source-derived and not verified",
        },
        "state": normalized["state"],
        "evidence_scope": {
            "format": "upstream-generic",
            "claim_scope": normalized["claim_scope"],
            "mt7621_selection": (
                "upstream-mt7621" if normalized["claim_scope"] == "upstream-mt7621" else "not_asserted"
            ),
            "silicon": "UNKNOWN",
        },
        "resource_dependencies": [
            "FOE table slot",
            "boundary reservations 12/25/38/51/76/89/102 per 128-entry block",
            "PPE cache clear after a hardware write",
            "hash bucket/probe behavior",
        ],
        "invalidation_events": [
            "route change",
            "next-hop change",
            "neighbour change",
            "interface down or index change",
            "firewall/policy update",
            "provider failure or BGP withdrawal",
        ],
        "unresolved": [
            "MT7621 parser acceptance of the IPv6 flow bits",
            "actual MT7621/EdgeOS entry and table size",
            "egress destination-port encoding",
            "cache coherence of a proactive write",
        ],
        "unsupported_operations": [
            "IPv6 NAT/mangling",
            "prefix/wildcard matching",
            "flow-label match",
            "traffic-class match",
            "SRv6 SRH processing",
            "VXLAN VNI or inner-frame processing",
        ],
        "verification_requirements": [
            "R1 IPv6 path discrimination with independent execution evidence",
            "R3 proactive-entry test on a recoverable platform only",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline IPv6 forwarding-intent validator")
    parser.add_argument("--intent", required=True, help="JSON intent file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        payload = sys.stdin.read() if args.intent == "-" else Path(args.intent).read_text(encoding="utf-8")
        intent = json.loads(payload)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps(_invalid(f"cannot read intent: {exc}"), indent=2, sort_keys=True))
        return 1
    result = evaluate_intent(intent)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "representable" else 1


if __name__ == "__main__":
    sys.exit(main())
