#!/usr/bin/env python3
"""Offline codec for the shipping ER-e50 (EdgeOS 3.0.1) IPv6 FOE entries.

This module is a representation tool, not a hardware driver. It has no MMIO, DMA,
/dev/mem, netlink or module-loading backend and cannot write a table. The layout is
derived from the shipping GPL source ``net/nat/hw_nat`` (CONFIG_HNAT_V2=y) and from
the matching vmlinux symbols/instructions.

Layout facts used here
----------------------
* FOE table: 16,384 entries x 80 bytes = 1,310,720 bytes (0x140000).
* Entry type field: 3 bits at bit 25 of information block 1.
* IPv6 3-tuple body: SIP[16] at 0x04, DIP[16] at 0x14, protocol at 0x24.
* IPv6 5-tuple body: SIP[16] at 0x04, DIP[16] at 0x14, dport at 0x24, sport at 0x26.
* Shared L2 tail starts at 0x3c (vlan1, etype, split DMAC, vlan2, split SMAC, pppoe).
* Boundary reservation: 7 indices per 128-entry block, exactly
  {12, 25, 38, 51, 76, 89, 102}; the shipping source marks them static.

The address words follow the source's ``ntohl(s6_addr32[i])`` convention on a
little-endian MIPS host. The codec reproduces that bit pattern exactly; whether the
silicon interprets it as an IPv6 address is a hardware question that this tool does
not claim to answer.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import struct
from dataclasses import dataclass, field
from enum import IntEnum

SHIPPING_ENTRY_SIZE = 80
SHIPPING_TABLE_ENTRIES = 16_384
SHIPPING_TABLE_BYTES = SHIPPING_ENTRY_SIZE * SHIPPING_TABLE_ENTRIES
BOUNDARY_BLOCK = 128
BOUNDARY_OFFSETS = (12, 25, 38, 51, 76, 89, 102)
PPE_FOE_CFG_ADDRESS = 0x1E100E1C
PPE_FOE_BASE_ADDRESS = 0x1E100E20
PPE_FLOW_SET_ADDRESS = 0x1E100E04
PPE_GLO_CFG_ADDRESS = 0x1E100E00
PPE_HASH_SEED_ADDRESS = 0x1E100E44
HASH_SEED = 0x12345678


class PacketType(IntEnum):
    IPV4_HNAPT = 0
    IPV4_HNAT = 1
    IPV6_1T_ROUTE = 2
    IPV4_DSLITE = 3
    IPV6_3T_ROUTE = 4
    IPV6_5T_ROUTE = 5
    IPV6_6RD = 7


class EntryState(IntEnum):
    INVALID = 0
    UNBIND = 1
    BIND = 2
    FIN = 3


IPV6_TYPES = frozenset(
    {
        PacketType.IPV6_1T_ROUTE,
        PacketType.IPV6_3T_ROUTE,
        PacketType.IPV6_5T_ROUTE,
        PacketType.IPV6_6RD,
    }
)

SUPPORTED_IPV6_TYPES = frozenset({PacketType.IPV6_3T_ROUTE, PacketType.IPV6_5T_ROUTE})
ADDRESS_BEARING_IPV6_TYPES = frozenset({PacketType.IPV6_3T_ROUTE, PacketType.IPV6_5T_ROUTE, PacketType.IPV6_6RD})


def _word(buf: bytearray, offset: int) -> int:
    return int.from_bytes(buf[offset : offset + 4], "little")


def _put_word(buf: bytearray, offset: int, value: int) -> None:
    buf[offset : offset + 4] = (value & 0xFFFFFFFF).to_bytes(4, "little")


def _set_field(buf: bytearray, offset: int, bit: int, width: int, value: int) -> None:
    """Set a little-endian C bitfield starting at ``offset``."""
    if value < 0 or value >= (1 << width):
        raise ValueError(f"value {value} does not fit in {width} bits")
    mask = ((1 << width) - 1) << bit
    word = _word(buf, offset)
    _put_word(buf, offset, (word & ~mask) | ((value << bit) & mask))


def _get_field(buf: bytes, offset: int, bit: int, width: int) -> int:
    return (_word(bytearray(buf), offset) >> bit) & ((1 << width) - 1)


def _put_ipv6(buf: bytearray, offset: int, address: ipaddress.IPv6Address) -> None:
    """Store the source's ntohl(s6_addr32[i]) word pattern on little-endian MIPS."""
    packed = address.packed
    for index in range(4):
        word = int.from_bytes(packed[index * 4 : index * 4 + 4], "big")
        struct.pack_into("<I", buf, offset + index * 4, word)


def _get_ipv6(buf: bytes, offset: int) -> ipaddress.IPv6Address:
    packed = bytearray()
    for index in range(4):
        word = struct.unpack_from("<I", buf, offset + index * 4)[0]
        packed.extend(word.to_bytes(4, "big"))
    return ipaddress.IPv6Address(bytes(packed))


def _put_mac_split(buf: bytearray, high_offset: int, low_offset: int, mac: bytes) -> None:
    if len(mac) != 6:
        raise ValueError("MAC address must be 6 bytes")
    buf[high_offset : high_offset + 4] = mac[:4]
    buf[low_offset : low_offset + 2] = mac[4:]


def _get_mac_split(buf: bytes, high_offset: int, low_offset: int) -> bytes:
    return bytes(buf[high_offset : high_offset + 4]) + bytes(buf[low_offset : low_offset + 2])


@dataclass
class ShippingFoeEntry:
    """An 80-byte CONFIG_HNAT_V2 entry.

    Only the IPv6 3-tuple and 5-tuple bodies are encoded/decoded in detail. Other
    packet types are accepted by the type enum but raise on encode/decode so that a
    caller cannot mistake a partial representation for a complete one.
    """

    pkt_type: PacketType
    state: EntryState = EntryState.BIND
    udp: int = 0
    sta: int = 0
    time_stamp: int = 0
    ka: int = 0
    vlan_layer: int = 0
    psn: int = 0
    vpm: int = 0
    cah: int = 0
    rmt: int = 0
    ttl: int = 0
    pcnt: int = 0
    preb: int = 0
    resv1: int = 0
    resv2: int = 0
    resv3: int = 0
    resv4: int = 0
    act_dp: int = 0
    sip: ipaddress.IPv6Address | None = None
    dip: ipaddress.IPv6Address | None = None
    sport: int = 0
    dport: int = 0
    prot: int = 0
    iblk2: int = 0
    vlan1: int = 0
    etype: int = 0
    vlan2: int = 0
    pppoe_id: int = 0
    dmac: bytes = field(default=b"\x00" * 6)
    smac: bytes = field(default=b"\x00" * 6)

    def _require_ipv6(self) -> tuple[ipaddress.IPv6Address, ipaddress.IPv6Address]:
        if self.sip is None or self.dip is None:
            raise ValueError("IPv6 packet types require sip and dip")
        return self.sip, self.dip

    @property
    def view(self) -> str:
        """Return the information-block view implied by the state."""
        return "unbind" if self.state == EntryState.UNBIND else "bind"

    def encode(self) -> bytes:
        buf = bytearray(SHIPPING_ENTRY_SIZE)
        if self.state == EntryState.UNBIND:
            _set_field(buf, 0x00, 0, 8, self.time_stamp)
            _set_field(buf, 0x00, 8, 16, self.pcnt)
            _set_field(buf, 0x00, 24, 1, self.preb)
        else:
            _set_field(buf, 0x00, 0, 15, self.time_stamp)
            _set_field(buf, 0x00, 15, 1, self.ka)
            _set_field(buf, 0x00, 16, 3, self.vlan_layer)
            _set_field(buf, 0x00, 19, 1, self.psn)
            _set_field(buf, 0x00, 20, 2, self.vpm)
            _set_field(buf, 0x00, 22, 1, self.cah)
            _set_field(buf, 0x00, 23, 1, self.rmt)
            _set_field(buf, 0x00, 24, 1, self.ttl)
        _set_field(buf, 0x00, 25, 3, int(self.pkt_type))
        _set_field(buf, 0x00, 28, 2, int(self.state))
        _set_field(buf, 0x00, 30, 1, self.udp)
        _set_field(buf, 0x00, 31, 1, self.sta)

        if self.pkt_type not in SUPPORTED_IPV6_TYPES:
            raise ValueError(f"unsupported packet type for this codec: {self.pkt_type.name}")
        sip, dip = self._require_ipv6()
        _put_ipv6(buf, 0x04, sip)
        _put_ipv6(buf, 0x14, dip)
        if self.pkt_type == PacketType.IPV6_5T_ROUTE:
            struct.pack_into("<HH", buf, 0x24, self.dport, self.sport)
        elif self.pkt_type == PacketType.IPV6_3T_ROUTE:
            if not 0 <= self.prot <= 0xFF:
                raise ValueError("prot must fit in 8 bits")
            buf[0x24] = self.prot
        _put_word(buf, 0x28, self.resv1)
        _put_word(buf, 0x2C, self.resv2)
        _put_word(buf, 0x30, self.resv3)
        _set_field(buf, 0x34, 0, 26, self.resv4)
        _set_field(buf, 0x34, 26, 6, self.act_dp)
        _put_word(buf, 0x38, self.iblk2)
        struct.pack_into("<H", buf, 0x3C, self.vlan1)
        struct.pack_into("<H", buf, 0x3E, self.etype)
        _put_mac_split(buf, 0x40, 0x46, self.dmac)
        struct.pack_into("<H", buf, 0x44, self.vlan2)
        _put_mac_split(buf, 0x48, 0x4E, self.smac)
        struct.pack_into("<H", buf, 0x4C, self.pppoe_id)
        return bytes(buf)

    @classmethod
    def decode(cls, raw: bytes) -> ShippingFoeEntry:
        if len(raw) != SHIPPING_ENTRY_SIZE:
            raise ValueError(f"entry must be {SHIPPING_ENTRY_SIZE} bytes")
        state = EntryState(_get_field(raw, 0x00, 28, 2))
        pkt_type = PacketType(_get_field(raw, 0x00, 25, 3))
        common = dict(
            pkt_type=pkt_type,
            state=state,
            udp=_get_field(raw, 0x00, 30, 1),
            sta=_get_field(raw, 0x00, 31, 1),
            vlan1=struct.unpack_from("<H", raw, 0x3C)[0],
            etype=struct.unpack_from("<H", raw, 0x3E)[0],
            vlan2=struct.unpack_from("<H", raw, 0x44)[0],
            pppoe_id=struct.unpack_from("<H", raw, 0x4C)[0],
            dmac=_get_mac_split(raw, 0x40, 0x46),
            smac=_get_mac_split(raw, 0x48, 0x4E),
            iblk2=_word(bytearray(raw), 0x38),
            resv1=_word(bytearray(raw), 0x28),
            resv2=_word(bytearray(raw), 0x2C),
            resv3=_word(bytearray(raw), 0x30),
            resv4=_get_field(raw, 0x34, 0, 26),
            act_dp=_get_field(raw, 0x34, 26, 6),
        )
        if state == EntryState.UNBIND:
            common.update(
                time_stamp=_get_field(raw, 0x00, 0, 8),
                pcnt=_get_field(raw, 0x00, 8, 16),
                preb=_get_field(raw, 0x00, 24, 1),
            )
        else:
            common.update(
                time_stamp=_get_field(raw, 0x00, 0, 15),
                ka=_get_field(raw, 0x00, 15, 1),
                vlan_layer=_get_field(raw, 0x00, 16, 3),
                psn=_get_field(raw, 0x00, 19, 1),
                vpm=_get_field(raw, 0x00, 20, 2),
                cah=_get_field(raw, 0x00, 22, 1),
                rmt=_get_field(raw, 0x00, 23, 1),
                ttl=_get_field(raw, 0x00, 24, 1),
            )
        if pkt_type not in SUPPORTED_IPV6_TYPES:
            raise ValueError(f"unsupported packet type for this codec: {pkt_type.name}")
        common.update(sip=_get_ipv6(raw, 0x04), dip=_get_ipv6(raw, 0x14))
        if pkt_type == PacketType.IPV6_5T_ROUTE:
            dport, sport = struct.unpack_from("<HH", raw, 0x24)
            common.update(dport=dport, sport=sport)
        elif pkt_type == PacketType.IPV6_3T_ROUTE:
            common.update(prot=raw[0x24])
        return cls(**common)


def reserved_indices(entries: int = SHIPPING_TABLE_ENTRIES) -> tuple[int, ...]:
    """Return every reserved index in the shipping boundary scheme."""
    if entries <= 0:
        raise ValueError("entries must be positive")
    out: list[int] = []
    for base in range(0, entries, BOUNDARY_BLOCK):
        for offset in BOUNDARY_OFFSETS:
            index = base + offset
            if index < entries:
                out.append(index)
    return tuple(out)


def table_layout() -> dict[str, object]:
    reserved = reserved_indices()
    return {
        "entries": SHIPPING_TABLE_ENTRIES,
        "entry_size": SHIPPING_ENTRY_SIZE,
        "table_bytes": SHIPPING_TABLE_BYTES,
        "boundary_block": BOUNDARY_BLOCK,
        "boundary_offsets": list(BOUNDARY_OFFSETS),
        "reserved_count": len(reserved),
        "reserved_first": list(reserved[:14]),
        "ppe_glo_cfg": hex(PPE_GLO_CFG_ADDRESS),
        "ppe_flow_set": hex(PPE_FLOW_SET_ADDRESS),
        "ppe_foe_cfg": hex(PPE_FOE_CFG_ADDRESS),
        "ppe_foe_base": hex(PPE_FOE_BASE_ADDRESS),
        "ppe_hash_seed": hex(PPE_HASH_SEED_ADDRESS),
        "hash_seed": hex(HASH_SEED),
    }


FLAB_BIT = 1 << 18

# Ownership is source-correlated, not physically verified. "hardware" means the PPE
# originates/preserves the lookup-key interpretation; the CPU may mirror route
# addresses or override DS-Lite/6RD type, but must not replace transport keys.
FIELD_OWNERSHIP: dict[str, dict[str, str]] = {
    "ipv6_sip": {"unbind": "hardware", "bind": "hardware (CPU mirrors route address)", "cpu_write": "PpeFillInL3Info"},
    "ipv6_dip": {"unbind": "hardware", "bind": "hardware (CPU mirrors route address)", "cpu_write": "PpeFillInL3Info"},
    "prot": {"unbind": "hardware", "bind": "hardware", "cpu_write": "none"},
    "sport": {"unbind": "hardware", "bind": "hardware", "cpu_write": "none"},
    "dport": {"unbind": "hardware", "bind": "hardware", "cpu_write": "none"},
    "flow_label": {"unbind": "hardware/mode-dependent", "bind": "hardware/mode-dependent", "cpu_write": "none"},
    "pkt_type": {
        "unbind": "hardware",
        "bind": "hardware (CPU overrides DS-Lite/6RD only)",
        "cpu_write": "PpeFillInL3Info",
    },
    "state": {"unbind": "hardware", "bind": "CPU BIND, hardware FIN/age", "cpu_write": "PpeSetEntryBind"},
    "time_stamp": {"unbind": "hardware", "bind": "CPU; hardware updates", "cpu_write": "PpeSetEntryBind"},
    "sta": {"unbind": "table-init/hardware", "bind": "preserve", "cpu_write": "reserved table init"},
    "dmac": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeFillInL2Info"},
    "smac": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeFillInL2Info"},
    "vlan": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeFillInL2Info"},
    "act_dp": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeSetForcePortInfo/PpeSetExtIfNum"},
    "iblk2": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeSetForcePortInfo/PpeFillInL3Info"},
    "ttl": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeSetEntryBind"},
    "cah": {"unbind": "unused", "bind": "CPU", "cpu_write": "PpeSetEntryBind"},
}


def _require_entry(raw: bytes) -> None:
    if len(raw) != SHIPPING_ENTRY_SIZE:
        raise ValueError(f"entry must be {SHIPPING_ENTRY_SIZE} bytes")


def packet_type(raw: bytes) -> PacketType:
    _require_entry(raw)
    return PacketType(_get_field(raw, 0x00, 25, 3))


def entry_state(raw: bytes) -> EntryState:
    _require_entry(raw)
    return EntryState(_get_field(raw, 0x00, 28, 2))


def entry_view(raw: bytes) -> str:
    return "unbind" if entry_state(raw) == EntryState.UNBIND else "bind"


def flow_label_enabled(ppe_flow_set: int) -> bool:
    """Return whether BIT_IPV6_HASH_FLAB is set in a PPE_FLOW_SET value."""
    return bool(ppe_flow_set & FLAB_BIT)


def interpret_ports(raw: bytes, ppe_flow_set: int = 0) -> dict[str, object]:
    """Interpret the 32-bit IPv6 5T/6RD field as ports or as a flow label.

    This is a representation helper. It does not claim that the hardware uses the
    field for lookup matching when flow-label mode is enabled.
    """
    if len(raw) != SHIPPING_ENTRY_SIZE:
        raise ValueError(f"entry must be {SHIPPING_ENTRY_SIZE} bytes")
    pkt_type = packet_type(raw)
    if pkt_type not in {PacketType.IPV6_5T_ROUTE, PacketType.IPV6_6RD}:
        raise ValueError(f"{pkt_type.name} has no transport/flow-label port field")
    dport, sport = struct.unpack_from("<HH", raw, 0x24)
    raw32 = (sport << 16) | dport
    if flow_label_enabled(ppe_flow_set):
        return {
            "mode": "flow_label",
            "flow_label": raw32 & 0xFFFFF,
            "raw32": raw32,
            "sport": None,
            "dport": None,
        }
    return {
        "mode": "transport_ports",
        "sport": sport,
        "dport": dport,
        "raw32": raw32,
        "flow_label": None,
    }


def decode_hardware_view(raw: bytes, ppe_flow_set: int = 0) -> dict[str, object]:
    """Decode the fields relevant to hardware ownership, without assuming zeros."""
    if len(raw) != SHIPPING_ENTRY_SIZE:
        raise ValueError(f"entry must be {SHIPPING_ENTRY_SIZE} bytes")
    pkt_type = packet_type(raw)
    state = entry_state(raw)
    result: dict[str, object] = {
        "view": "unbind" if state == EntryState.UNBIND else "bind",
        "pkt_type": pkt_type.name,
        "state": state.name,
        "sip": None,
        "dip": None,
        "prot": raw[0x24] if pkt_type == PacketType.IPV6_3T_ROUTE else None,
        "timestamp": _get_field(raw, 0x00, 0, 8 if state == EntryState.UNBIND else 15),
        "pcnt": _get_field(raw, 0x00, 8, 16) if state == EntryState.UNBIND else None,
    }
    if pkt_type in ADDRESS_BEARING_IPV6_TYPES:
        result["sip"] = str(_get_ipv6(raw, 0x04))
        result["dip"] = str(_get_ipv6(raw, 0x14))
    if pkt_type in {PacketType.IPV6_5T_ROUTE, PacketType.IPV6_6RD}:
        result["ports"] = interpret_ports(raw, ppe_flow_set)
    return result


def overlay_software_fields(
    base: bytes,
    *,
    dmac: bytes | None = None,
    smac: bytes | None = None,
    vlan1: int | None = None,
    vlan2: int | None = None,
    etype: int | None = None,
    pppoe_id: int | None = None,
    timestamp: int = 0,
    ttl: int = 1,
    cah: int = 1,
    vlan_layer: int = 0,
    psn: int = 0,
    vpm: int = 1,
    iblk2: int | None = None,
    act_dp: int | None = None,
    state: EntryState = EntryState.BIND,
) -> bytes:
    """Apply CPU-owned BIND fields while preserving the hardware-owned keys.

    The key area 0x04-0x33 (IPv6 addresses, protocol/ports/flow label and reserved
    words) is never written; act_dp at 0x34 is CPU-owned. This models
    PpeFillInL2Info/PpeSetForcePortInfo/PpeSetEntryBind; it is not a table writer.
    """
    if len(base) != SHIPPING_ENTRY_SIZE:
        raise ValueError(f"entry must be {SHIPPING_ENTRY_SIZE} bytes")
    if state == EntryState.UNBIND:
        raise ValueError("overlay_software_fields models the BIND transition")
    buf = bytearray(base)
    _set_field(buf, 0x00, 0, 15, timestamp)
    _set_field(buf, 0x00, 16, 3, vlan_layer)
    _set_field(buf, 0x00, 19, 1, psn)
    _set_field(buf, 0x00, 20, 2, vpm)
    _set_field(buf, 0x00, 22, 1, cah)
    _set_field(buf, 0x00, 24, 1, ttl)
    _set_field(buf, 0x00, 28, 2, int(state))
    if dmac is not None:
        _put_mac_split(buf, 0x40, 0x46, dmac)
    if smac is not None:
        _put_mac_split(buf, 0x48, 0x4E, smac)
    if vlan1 is not None:
        struct.pack_into("<H", buf, 0x3C, vlan1)
    if etype is not None:
        struct.pack_into("<H", buf, 0x3E, etype)
    if vlan2 is not None:
        struct.pack_into("<H", buf, 0x44, vlan2)
    if pppoe_id is not None:
        struct.pack_into("<H", buf, 0x4C, pppoe_id)
    if iblk2 is not None:
        _put_word(buf, 0x38, iblk2)
    if act_dp is not None:
        _set_field(buf, 0x34, 26, 6, act_dp)
    return bytes(buf)


def _cli() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("layout")
    enc = sub.add_parser("encode")
    enc.add_argument("--type", choices=["3t", "5t"], required=True)
    enc.add_argument("--sip", required=True)
    enc.add_argument("--dip", required=True)
    enc.add_argument("--sport", type=int, default=0)
    enc.add_argument("--dport", type=int, default=0)
    enc.add_argument("--prot", type=int, default=0)
    dec = sub.add_parser("decode")
    dec.add_argument("hex")
    args = parser.parse_args()

    if args.command == "layout":
        print(json.dumps(table_layout(), indent=2))
        return 0
    if args.command == "encode":
        entry = ShippingFoeEntry(
            pkt_type=PacketType.IPV6_5T_ROUTE if args.type == "5t" else PacketType.IPV6_3T_ROUTE,
            sip=ipaddress.IPv6Address(args.sip),
            dip=ipaddress.IPv6Address(args.dip),
            sport=args.sport,
            dport=args.dport,
            prot=args.prot,
        )
        print(entry.encode().hex())
        return 0
    entry = ShippingFoeEntry.decode(bytes.fromhex(args.hex))
    print(
        json.dumps(
            {**entry.__dict__, "pkt_type": entry.pkt_type.name, "state": entry.state.name}, default=str, indent=2
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
