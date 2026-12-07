#!/usr/bin/env python3
"""Offline codec for documented MediaTek FOE entry formats.

This is a research/representation tool. It performs no hardware access, has no MMIO or DMA
backend, and cannot write a FOE table. Formats are named by provenance, not by a silicon claim:

- ``hnat-sdk-v1-64``: local vendor/OpenWrt 4.14.54 IPv4 HNAPT/HNAT layout.
- ``mtk-v1-80``: upstream Linux V1 union; the IPv4 variant occupies the first 64 bytes of an
  80-byte entry.
- ``mtk-v1-80-ipv6-3t``: upstream V1 IPv6 3-tuple route body.
- ``mtk-v1-80-ipv6-5t``: upstream V1 IPv6 5-tuple route body.
- ``mtk-v1-80-ipv6-6rd``: upstream V1 IPv6 6RD transformation body.

The decoder preserves the original bytes, so unknown/reserved bits survive a decode/encode
round trip. A field update only changes the bits named by that field.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from dataclasses import dataclass

HARDWARE_ACCESS_NOTE = "offline only: no hardware access is implemented"


class CodecError(ValueError):
    """Raised for malformed input, unknown fields or out-of-range values."""


@dataclass(frozen=True)
class Field:
    """A little-endian bitfield within an entry."""

    name: str
    bit_offset: int
    width: int
    description: str = ""
    view: str | None = None
    reserved: bool = False

    @property
    def byte_offset(self) -> int:
        return self.bit_offset // 8

    @property
    def mask(self) -> int:
        return (1 << self.width) - 1


@dataclass(frozen=True)
class FoeFormat:
    name: str
    size: int
    fields: tuple[Field, ...]
    packet_types: dict[int, str]
    body_packet_types: frozenset[int] = frozenset({0, 1})

    def __post_init__(self) -> None:
        if self.size <= 0:
            raise CodecError("entry size must be positive")
        names: set[str] = set()
        for field in self.fields:
            if field.width <= 0:
                raise CodecError(f"{field.name}: width must be positive")
            if field.bit_offset < 0 or field.bit_offset + field.width > self.size * 8:
                raise CodecError(f"{field.name}: field exceeds the entry")
            if field.name in names:
                raise CodecError(f"duplicate field {field.name}")
            if field.view not in (None, "bind", "unbind"):
                raise CodecError(f"{field.name}: invalid view {field.view}")
            names.add(field.name)

    def field(self, name: str) -> Field:
        for field in self.fields:
            if field.name == name:
                return field
        raise CodecError(f"unknown field {name} in {self.name}")

    def fields_for_view(self, view: str | None) -> list[Field]:
        return [field for field in self.fields if field.view in (None, view)]


def _f(
    name: str,
    bit_offset: int,
    width: int,
    description: str,
    view: str | None = None,
    reserved: bool = False,
) -> Field:
    return Field(
        name=name,
        bit_offset=bit_offset,
        width=width,
        description=description,
        view=view,
        reserved=reserved,
    )


_HNAT_FIELDS = (
    _f("timestamp_unbind", 0, 8, "Unbind timestamp", "unbind"),
    _f("packet_count_unbind", 8, 16, "Unbind packet count", "unbind"),
    _f("prebind_unbind", 24, 1, "Prebind flag", "unbind"),
    _f("timestamp_bind", 0, 15, "Bind timestamp", "bind"),
    _f("keepalive_bind", 15, 1, "Keepalive", "bind"),
    _f("vlan_layer_bind", 16, 3, "VLAN layer count", "bind"),
    _f("pppoe_bind", 19, 1, "Egress PPPoE session", "bind"),
    _f("vpm_bind", 20, 2, "VLAN/remark mode (RALINK build uses two bits)", "bind"),
    _f("cache_bind", 22, 1, "Cacheable", "bind"),
    _f("remove_tunnel_bind", 23, 1, "Remove tunnel IP header", "bind"),
    _f("ttl_bind", 24, 1, "TTL handling", "bind"),
    _f("packet_type", 25, 3, "Packet type"),
    _f("state", 28, 2, "FOE state"),
    _f("udp", 30, 1, "UDP flow"),
    _f("static", 31, 1, "Static entry"),
    _f("qid", 128, 4, "Queue ID"),
    _f("fqos", 132, 1, "Force PSE QoS"),
    _f("destination_port", 133, 3, "Destination: 0 PSE, 1 GSW, 2 GMAC, 4 PPE, 5 QDMA, 7 DROP"),
    _f("multicast", 136, 1, "Multicast to CPU"),
    _f("pcpl", 137, 1, "OSBN"),
    _f("meter_length", 138, 1, "Pre/post packet length in meter"),
    _f("account_length", 139, 1, "Pre/post packet length in accounting"),
    _f("port_meter_group", 140, 6, "Port meter group"),
    _f("port_account_group", 146, 6, "Port accounting group"),
    _f("dscp", 152, 8, "DSCP value"),
    _f("orig_src_ip", 32, 32, "Original source IPv4 (host-order integer)"),
    _f("orig_dest_ip", 64, 32, "Original destination IPv4"),
    _f("orig_dest_port", 96, 16, "Original destination port"),
    _f("orig_src_port", 112, 16, "Original source port"),
    _f("new_src_ip", 160, 32, "Translated source IPv4"),
    _f("new_dest_ip", 192, 32, "Translated destination IPv4"),
    _f("new_dest_port", 224, 16, "Translated destination port"),
    _f("new_src_port", 240, 16, "Translated source port"),
    _f("reserved_1", 256, 32, "Reserved", reserved=True),
    _f("reserved_2", 288, 32, "Reserved", reserved=True),
    _f("reserved_3", 320, 26, "Reserved", reserved=True),
    _f("action_destination", 346, 6, "Action destination"),
    _f("vlan1", 352, 16, "First VLAN"),
    _f("etype", 368, 16, "Ethertype"),
    _f("dest_mac_hi", 384, 32, "Destination MAC high 32 bits (byte-swapped)"),
    _f("vlan2", 416, 16, "Second VLAN"),
    _f("dest_mac_lo", 432, 16, "Destination MAC low 16 bits (byte-swapped)"),
    _f("src_mac_hi", 448, 32, "Source MAC high 32 bits (byte-swapped)"),
    _f("pppoe_id", 480, 16, "PPPoE session ID"),
    _f("src_mac_lo", 496, 16, "Source MAC low 16 bits (byte-swapped)"),
)

_MTK_V1_FIELDS = (
    _f("timestamp", 0, 15, "Bind timestamp"),
    _f("keepalive", 15, 1, "Keepalive"),
    _f("vlan_layer", 16, 3, "VLAN layer count"),
    _f("pppoe", 19, 1, "Egress PPPoE session"),
    _f("vlan_tag", 20, 1, "VLAN tag"),
    _f("packet_sample", 21, 1, "Packet sampling"),
    _f("cache", 22, 1, "Cacheable"),
    _f("tunnel_decap", 23, 1, "Remove tunnel IP header"),
    _f("ttl", 24, 1, "TTL handling"),
    _f("packet_type", 25, 3, "Packet type"),
    _f("state", 28, 2, "FOE state"),
    _f("udp", 30, 1, "UDP flow"),
    _f("static", 31, 1, "Static entry"),
    _f("qid", 128, 4, "Queue ID"),
    _f("pse_qos", 132, 1, "Force PSE QoS"),
    _f("destination_port", 133, 3, "Destination port"),
    _f("multicast", 136, 1, "Multicast"),
    _f("mib_count", 138, 1, "MIB/accounting enable"),
    _f("port_meter_group", 140, 6, "Port meter group"),
    _f("port_account_group", 146, 6, "Port accounting group"),
    _f("dscp", 152, 8, "DSCP value"),
    _f("orig_src_ip", 32, 32, "Original source IPv4"),
    _f("orig_dest_ip", 64, 32, "Original destination IPv4"),
    _f("orig_dest_port", 96, 16, "Original destination port"),
    _f("orig_src_port", 112, 16, "Original source port"),
    _f("new_src_ip", 160, 32, "Translated source IPv4"),
    _f("new_dest_ip", 192, 32, "Translated destination IPv4"),
    _f("new_dest_port", 224, 16, "Translated destination port"),
    _f("new_src_port", 240, 16, "Translated source port"),
    _f("entry_timestamp", 256, 16, "Entry timestamp"),
    _f("reserved_0", 272, 48, "Reserved", reserved=True),
    _f("udf_tsid", 320, 32, "UDF/TSID"),
    _f("vlan1", 352, 16, "First VLAN"),
    _f("etype", 368, 16, "Ethertype"),
    _f("dest_mac_hi", 384, 32, "Destination MAC high 32 bits"),
    _f("vlan2", 416, 16, "Second VLAN"),
    _f("dest_mac_lo", 432, 16, "Destination MAC low 16 bits"),
    _f("src_mac_hi", 448, 32, "Source MAC high 32 bits"),
    _f("pppoe_id", 480, 16, "PPPoE session ID"),
    _f("src_mac_lo", 496, 16, "Source MAC low 16 bits"),
)

_IPV6_IB1_FIELDS = (
    _f("timestamp", 0, 15, "Bind timestamp"),
    _f("keepalive", 15, 1, "Keepalive"),
    _f("vlan_layer", 16, 3, "VLAN layer count"),
    _f("pppoe", 19, 1, "Egress PPPoE session"),
    _f("vlan_tag", 20, 1, "VLAN tag"),
    _f("packet_sample", 21, 1, "Packet sampling"),
    _f("cache", 22, 1, "Cacheable"),
    _f("tunnel_decap", 23, 1, "Remove tunnel IP header"),
    _f("ttl", 24, 1, "TTL/hop-limit handling"),
    _f("packet_type", 25, 3, "Packet type"),
    _f("state", 28, 2, "FOE state"),
    _f("udp", 30, 1, "UDP flow"),
    _f("static", 31, 1, "Static entry"),
)

_IPV6_ADDRESS_FIELDS = (
    _f("src_ip_0", 32, 32, "IPv6 source word 0"),
    _f("src_ip_1", 64, 32, "IPv6 source word 1"),
    _f("src_ip_2", 96, 32, "IPv6 source word 2"),
    _f("src_ip_3", 128, 32, "IPv6 source word 3"),
    _f("dest_ip_0", 160, 32, "IPv6 destination word 0"),
    _f("dest_ip_1", 192, 32, "IPv6 destination word 1"),
    _f("dest_ip_2", 224, 32, "IPv6 destination word 2"),
    _f("dest_ip_3", 256, 32, "IPv6 destination word 3"),
)

_IPV6_3T_BODY_FIELDS = (
    _f("protocol", 288, 8, "IPv6 next-header protocol"),
    _f("protocol_pad", 296, 24, "0xa5a5a5 padding"),
)

_IPV6_5T_BODY_FIELDS = (
    _f("dest_port", 288, 16, "Destination port"),
    _f("src_port", 304, 16, "Source port"),
)

_IPV6_6RD_BODY_FIELDS = (
    _f("dest_port", 288, 16, "Destination port"),
    _f("src_port", 304, 16, "Source port"),
    _f("tunnel_src_ip", 320, 32, "IPv4 tunnel source"),
    _f("tunnel_dest_ip", 352, 32, "IPv4 tunnel destination"),
    _f("hdr_csum", 384, 16, "Tunnel header checksum"),
    _f("tunnel_dscp", 400, 8, "Tunnel DSCP"),
    _f("tunnel_ttl", 408, 8, "Tunnel TTL"),
    _f("flag", 416, 8, "6RD flags"),
    _f("pad", 424, 8, "Padding", reserved=True),
    _f("per_flow_6rd_id", 432, 8, "Per-flow 6RD ID"),
    _f("pad2", 440, 8, "Padding", reserved=True),
)

_IPV6_RSV_UDF_FIELDS = (
    _f("_rsv0", 320, 32, "Reserved", reserved=True),
    _f("_rsv1", 352, 32, "Reserved", reserved=True),
    _f("_rsv2", 384, 32, "Reserved", reserved=True),
    _f("udf", 416, 32, "UDF"),
)

_IPV6_IB2_FIELDS = (
    _f("qid", 448, 4, "Queue ID"),
    _f("pse_qos", 452, 1, "Force PSE QoS"),
    _f("destination_port", 453, 3, "Destination port"),
    _f("multicast", 456, 1, "Multicast"),
    _f("mib_count", 458, 1, "MIB/accounting enable"),
    _f("port_meter_group", 460, 6, "Port meter group"),
    _f("port_account_group", 466, 6, "Port accounting group"),
    _f("dscp", 472, 8, "DSCP value"),
)

_IPV6_L2_FIELDS = (
    _f("vlan1", 480, 16, "First VLAN"),
    _f("etype", 496, 16, "Ethertype"),
    _f("dest_mac_hi", 512, 32, "Destination MAC high 32 bits"),
    _f("vlan2", 544, 16, "Second VLAN"),
    _f("dest_mac_lo", 560, 16, "Destination MAC low 16 bits"),
    _f("src_mac_hi", 576, 32, "Source MAC high 32 bits"),
    _f("pppoe_id", 608, 16, "PPPoE session ID"),
    _f("src_mac_lo", 624, 16, "Source MAC low 16 bits"),
)

HNAT_SDK_V1_64 = FoeFormat(
    name="hnat-sdk-v1-64",
    size=64,
    fields=_HNAT_FIELDS,
    packet_types={
        0: "ipv4_hnapt",
        1: "ipv4_hnat",
        2: "ipv6_1t_name_only",
        3: "ipv4_dslite",
        4: "ipv6_3t",
        5: "ipv6_5t",
        7: "ipv6_6rd",
    },
    body_packet_types=frozenset({0, 1}),
)

MTK_V1_80 = FoeFormat(
    name="mtk-v1-80",
    size=80,
    fields=_MTK_V1_FIELDS,
    packet_types={
        0: "ipv4_hnapt",
        1: "ipv4_route",
        2: "bridge_software_only",
        3: "ipv4_dslite",
        4: "ipv6_3t",
        5: "ipv6_5t",
        7: "ipv6_6rd",
    },
    body_packet_types=frozenset({0}),
)

MTK_V1_80_IPV6_3T = FoeFormat(
    name="mtk-v1-80-ipv6-3t",
    size=80,
    fields=(
        _IPV6_IB1_FIELDS
        + _IPV6_ADDRESS_FIELDS
        + _IPV6_3T_BODY_FIELDS
        + _IPV6_RSV_UDF_FIELDS
        + _IPV6_IB2_FIELDS
        + _IPV6_L2_FIELDS
    ),
    packet_types={4: "ipv6_3t"},
    body_packet_types=frozenset({4}),
)

MTK_V1_80_IPV6_5T = FoeFormat(
    name="mtk-v1-80-ipv6-5t",
    size=80,
    fields=(
        _IPV6_IB1_FIELDS
        + _IPV6_ADDRESS_FIELDS
        + _IPV6_5T_BODY_FIELDS
        + _IPV6_RSV_UDF_FIELDS
        + _IPV6_IB2_FIELDS
        + _IPV6_L2_FIELDS
    ),
    packet_types={5: "ipv6_5t"},
    body_packet_types=frozenset({5}),
)

MTK_V1_80_IPV6_6RD = FoeFormat(
    name="mtk-v1-80-ipv6-6rd",
    size=80,
    fields=(_IPV6_IB1_FIELDS + _IPV6_ADDRESS_FIELDS + _IPV6_6RD_BODY_FIELDS + _IPV6_IB2_FIELDS + _IPV6_L2_FIELDS),
    packet_types={7: "ipv6_6rd"},
    body_packet_types=frozenset({7}),
)

FORMATS: dict[str, FoeFormat] = {
    fmt.name: fmt
    for fmt in (
        HNAT_SDK_V1_64,
        MTK_V1_80,
        MTK_V1_80_IPV6_3T,
        MTK_V1_80_IPV6_5T,
        MTK_V1_80_IPV6_6RD,
    )
}

# IB1 and IB2 are common to every packet type. Everything else is format/type-specific body data.
COMMON_FIELD_NAMES = {
    "timestamp_unbind",
    "packet_count_unbind",
    "prebind_unbind",
    "timestamp_bind",
    "keepalive_bind",
    "vlan_layer_bind",
    "pppoe_bind",
    "vpm_bind",
    "cache_bind",
    "remove_tunnel_bind",
    "ttl_bind",
    "packet_type",
    "state",
    "udp",
    "static",
    "qid",
    "fqos",
    "destination_port",
    "multicast",
    "pcpl",
    "meter_length",
    "account_length",
    "port_meter_group",
    "port_account_group",
    "dscp",
    "timestamp",
    "keepalive",
    "vlan_layer",
    "pppoe",
    "vlan_tag",
    "packet_sample",
    "cache",
    "tunnel_decap",
    "ttl",
    "pse_qos",
    "mib_count",
}


def get_format(name: str) -> FoeFormat:
    try:
        return FORMATS[name]
    except KeyError as exc:
        raise CodecError(f"unknown format {name}") from exc


def _extract(raw: bytes, field: Field) -> int:
    return (int.from_bytes(raw, "little") >> field.bit_offset) & field.mask


def _insert(raw: bytes, field: Field, value: int) -> bytes:
    if not 0 <= value <= field.mask:
        raise CodecError(f"{field.name}: value {value} does not fit in {field.width} bits")
    bits = int.from_bytes(raw, "little")
    bits = (bits & ~(field.mask << field.bit_offset)) | (value << field.bit_offset)
    return bits.to_bytes(len(raw), "little")


def select_view(fmt: FoeFormat, raw: bytes, requested: str = "auto") -> str | None:
    """Return the information-block view for a format.

    The vendor layout has distinct bind and unbind fields. The view is selected from the state
    bits when ``auto`` is used; the upstream V1 layout has one view and returns ``None``.
    """

    if requested not in ("auto", "bind", "unbind"):
        raise CodecError(f"invalid view {requested}")
    if not any(field.view for field in fmt.fields):
        return None
    if requested != "auto":
        return requested
    state = (int.from_bytes(raw, "little") >> 28) & 0b11
    return "unbind" if state == 1 else "bind"


def decode(format_name: str, data: bytes, view: str = "auto") -> dict:
    """Decode an entry into a field map while preserving the original bytes.

    Only the IPv4 HNAPT/HNAT and the V1 IPv6 3T/5T/6RD bodies are modelled. For any other packet
    type, the decoder returns the common IB1 and IB2 fields plus the raw bytes and sets
    ``body_supported`` to false; it does not reinterpret a different body as the selected format.
    """

    fmt = get_format(format_name)
    raw = bytes(data)
    if len(raw) != fmt.size:
        raise CodecError(f"{fmt.name}: expected {fmt.size} bytes, got {len(raw)}")
    selected = select_view(fmt, raw, view)
    packet_type = (int.from_bytes(raw, "little") >> 25) & 0b111
    body_supported = packet_type in fmt.body_packet_types
    fields = {}
    for field in fmt.fields_for_view(selected):
        if not body_supported and field.name not in COMMON_FIELD_NAMES:
            continue
        fields[field.name] = _extract(raw, field)
    return {
        "format": fmt.name,
        "size": fmt.size,
        "view": selected,
        "packet_type": fmt.packet_types.get(packet_type, "unknown"),
        "body_supported": body_supported,
        "fields": fields,
        "raw": raw.hex(),
        "note": HARDWARE_ACCESS_NOTE,
    }


def encode(format_name: str, fields: dict[str, int], base: bytes | None = None, view: str = "auto") -> bytes:
    """Encode field updates onto a base entry (or zeros) without touching unknown bits."""

    fmt = get_format(format_name)
    raw = bytes(base) if base is not None else bytes(fmt.size)
    if len(raw) != fmt.size:
        raise CodecError(f"{fmt.name}: base must be {fmt.size} bytes, got {len(raw)}")
    if view == "auto" and "state" in fields:
        view = "unbind" if int(fields["state"]) == 1 else "bind"
    selected = select_view(fmt, raw, view)
    packet_type = int(fields.get("packet_type", (int.from_bytes(raw, "little") >> 25) & 0b111))
    if packet_type not in fmt.body_packet_types:
        body_fields = [name for name in fields if name not in COMMON_FIELD_NAMES]
        if body_fields:
            raise CodecError(f"{fmt.name}: body fields are not modelled for packet type {packet_type}")
    for name, value in fields.items():
        field = fmt.field(name)
        if field.view is not None and field.view != selected:
            raise CodecError(f"{name}: not valid for view {selected}")
        if field.reserved and int(value) != _extract(raw, field):
            raise CodecError(f"{name}: reserved field cannot be changed")
        raw = _insert(raw, field, int(value))
    return raw


def roundtrip(format_name: str, data: bytes, view: str = "auto") -> bool:
    decoded = decode(format_name, data, view)
    return encode(format_name, decoded["fields"], base=data, view=view) == bytes(data)


def format_metadata() -> list[dict]:
    return [
        {
            "name": fmt.name,
            "size": fmt.size,
            "packet_types": fmt.packet_types,
            "fields": [
                {
                    "name": field.name,
                    "byte_offset": field.byte_offset,
                    "width": field.width,
                    "view": field.view,
                    "reserved": field.reserved,
                }
                for field in fmt.fields
            ],
        }
        for fmt in FORMATS.values()
    ]


def _parse_fields(values: Iterable[str]) -> dict[str, int]:
    parsed: dict[str, int] = {}
    for item in values:
        if "=" not in item:
            raise CodecError(f"field must be name=value: {item}")
        name, raw_value = item.split("=", 1)
        try:
            parsed[name] = int(raw_value, 0)
        except ValueError as exc:
            raise CodecError(f"field {name}: invalid integer {raw_value!r}") from exc
    return parsed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Offline FOE codec ({HARDWARE_ACCESS_NOTE})")
    sub = parser.add_subparsers(dest="command", required=True)

    formats = sub.add_parser("formats", help="list supported formats")
    formats.set_defaults(func=lambda _args: print(json.dumps(format_metadata(), indent=2)))

    decode_parser = sub.add_parser("decode", help="decode a hex entry")
    decode_parser.add_argument("--format", required=True, choices=sorted(FORMATS))
    decode_parser.add_argument("--hex", required=True)
    decode_parser.add_argument("--view", default="auto", choices=["auto", "bind", "unbind"])
    decode_parser.set_defaults(
        func=lambda args: print(json.dumps(decode(args.format, bytes.fromhex(args.hex), args.view), indent=2))
    )

    encode_parser = sub.add_parser("encode", help="encode field updates onto a hex base")
    encode_parser.add_argument("--format", required=True, choices=sorted(FORMATS))
    encode_parser.add_argument("--hex-base", default=None)
    encode_parser.add_argument("--view", default="auto", choices=["auto", "bind", "unbind"])
    encode_parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    encode_parser.set_defaults(
        func=lambda args: print(
            encode(
                args.format,
                _parse_fields(args.set),
                base=bytes.fromhex(args.hex_base) if args.hex_base else None,
                view=args.view,
            ).hex()
        )
    )

    roundtrip_parser = sub.add_parser("roundtrip", help="check byte-exact round trip")
    roundtrip_parser.add_argument("--format", required=True, choices=sorted(FORMATS))
    roundtrip_parser.add_argument("--hex", required=True)
    roundtrip_parser.set_defaults(
        func=lambda args: print(
            json.dumps(
                {"format": args.format, "roundtrip": roundtrip(args.format, bytes.fromhex(args.hex))},
                indent=2,
            )
        )
    )

    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (CodecError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
