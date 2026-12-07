#!/usr/bin/env python3
"""Offline codec for the candidate MT7530/MT7621 ACL table format.

This is a representation tool, not a hardware driver. It performs no MMIO, netlink, ioctl or table
access and cannot install a classifier. Field positions are taken from the pinned 2021 RFC and the
inspected GPL utilities; every claim is scoped in ``research/hardware-reclamation/acl-*.md``.

Working model, not a silicon claim:

- pattern entry: 16-bit compare mask << 16 | 16-bit compare pattern, plus a control word;
- mask entry: a 64-bit bitmap selecting pattern entries for one rule;
- action entry: RFC action bits plus utility-observed trTCM bits.

Unknown and reserved bits survive a decode/encode round trip. The codec deliberately has no
register write, table index selection or device access.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum

HARDWARE_ACCESS_NOTE = "offline only: no hardware access is implemented"


class CodecError(ValueError):
    """Raised for malformed input or out-of-range values."""


class AclOffsetType(IntEnum):
    """ACL offset base, from the RFC's ``mt7530_acl_offset_type``."""

    MAC_HEADER = 0
    L2_PAYLOAD = 1
    IP_HEADER = 2
    IP_DATAGRAM = 3
    TCP_UDP_HEADER = 4
    TCP_UDP_DATAGRAM = 5
    IPV6_HEADER = 6
    RESERVED = 7


class AclCommand(IntEnum):
    """VTCR function values recovered from the RFC and the inspected utilities."""

    RD_PATTERN = 4
    WR_PATTERN = 5
    WR_TRTCM = 7
    RD_MASK = 8
    WR_MASK = 9
    RD_ACTION = 10
    WR_ACTION = 11
    WR_RATE = 13


class AclPortForward(IntEnum):
    """``ACL_PORT_FW`` values from the RFC.

    Values 1–3 are not assigned by the recovered source; they are named explicitly so a decode of
    an unknown/reserved encoding round-trips instead of raising.
    """

    DEFAULT = 0
    RESERVED_1 = 1
    RESERVED_2 = 2
    RESERVED_3 = 3
    EXCLUDE_CPU = 4
    INCLUDE_CPU = 5
    CPU_ONLY = 6
    DROP = 7


# VTCR layout: bit 31 busy, bits 30:17 reserved, bit 16 invalid, bits 15:12 function, bits 11:0 index.
VTCR_BUSY = 1 << 31
VTCR_INVALID = 1 << 16
VTCR_FUNCTION_SHIFT = 12
VTCR_INDEX_MASK = 0xFFF
VTCR_RESERVED_MASK = 0x3FFF

# Pattern control word (VAWD2) layout.
ACL_TABLE_EN = 1 << 19
ACL_OFFSET_TYPE_SHIFT = 16
ACL_INGRESS_PORTMAP_SHIFT = 8
ACL_WORD_OFFSET_SHIFT = 1
ACL_CMP_SEL = 1 << 0
ACL_PATTERN_RESERVED_SHIFT = 20

# Action word (VAWD1) layout.
ACL_MANG = 1 << 29
ACL_INT_EN = 1 << 28
ACL_CNT_EN = 1 << 27
ACL_CNT_IDX_SHIFT = 24
ACL_VLAN_PORT_EN = 1 << 23
ACL_DA_SWAP = 1 << 22
ACL_SA_SWAP = 1 << 21
ACL_PPP_RM = 1 << 20
ACL_LKY_VLAN = 1 << 19
ACL_EG_TAG_SHIFT = 16
ACL_PORT_SHIFT = 8
ACL_PORT_EN = 1 << 7
ACL_PRI_USER_SHIFT = 4
ACL_MIR_EN = 1 << 3
ACL_PORT_FW_MASK = 0x7

# Action word (VAWD2) fields exercised by the trTCM utility.
ACL_TRTCM_GREEN_SHIFT = 12
ACL_TRTCM_YELLOW_SHIFT = 9
ACL_TRTCM_RED_SHIFT = 6
ACL_TRTCM_DROP_PCD = 1 << 0
ACL_TRTCM_KNOWN_MASK = (
    (1 << ACL_TRTCM_GREEN_SHIFT) | (0b11 << ACL_TRTCM_YELLOW_SHIFT) | (0b11 << ACL_TRTCM_RED_SHIFT) | ACL_TRTCM_DROP_PCD
)

# Mask-table bitmap width recovered from the utilities (VAWD1 + VAWD2).
ACL_PATTERN_BITMAP_WIDTH = 64
ACL_PATTERN_BITMAP_MASK = (1 << ACL_PATTERN_BITMAP_WIDTH) - 1

# IPv6 fixed header, in 16-bit words relative to the IPv6 header start.
IPV6_NEXT_HEADER_WORD = 3
IPV6_SOURCE_WORD = 4
IPV6_DESTINATION_WORD = 12
IPV6_HEADER_WORDS = 20


def _check_range(name: str, value: int, low: int, high: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise CodecError(f"{name} must be an integer")
    if not low <= value <= high:
        raise CodecError(f"{name} must be in [{low}, {high}], got {value}")


def _check_bool(name: str, value: bool) -> None:
    if not isinstance(value, bool):
        raise CodecError(f"{name} must be a bool")


@dataclass(frozen=True)
class AclVtcrCommand:
    """A VTCR command/index word.

    ``function`` is a 4-bit field. ACL functions have named :class:`AclCommand` values; VLAN and
    unknown functions are preserved as plain integers so a shared-register read is not lost.
    ``busy`` is the table-busy/start bit. ``invalid`` is the VLAN-table invalid bit; it is preserved
    because the register is shared with VLAN operations, but ACL commands should leave it clear.
    """

    function: int
    index: int
    busy: bool = True
    invalid: bool = False
    reserved: int = 0

    def __post_init__(self) -> None:
        _check_range("function", int(self.function), 0, 0xF)
        _check_range("index", self.index, 0, VTCR_INDEX_MASK)
        _check_bool("busy", self.busy)
        _check_bool("invalid", self.invalid)
        _check_range("reserved", self.reserved, 0, VTCR_RESERVED_MASK)

    @property
    def acl_function(self) -> AclCommand | None:
        try:
            return AclCommand(int(self.function))
        except ValueError:
            return None

    def encode(self) -> int:
        value = (int(self.function) << VTCR_FUNCTION_SHIFT) | self.index
        value |= self.reserved << 17
        value |= VTCR_INVALID if self.invalid else 0
        value |= VTCR_BUSY if self.busy else 0
        return value

    @classmethod
    def decode(cls, value: int) -> AclVtcrCommand:
        _check_range("VTCR", value, 0, 0xFFFFFFFF)
        return cls(
            function=(value >> VTCR_FUNCTION_SHIFT) & 0xF,
            index=value & VTCR_INDEX_MASK,
            busy=bool(value & VTCR_BUSY),
            invalid=bool(value & VTCR_INVALID),
            reserved=(value >> 17) & VTCR_RESERVED_MASK,
        )


@dataclass(frozen=True)
class AclPattern:
    """One 64-bit ACL pattern-table entry.

    ``pattern`` and ``mask`` are 16-bit values from VAWD1. The comparison is modelled as
    ``(packet_word & mask) == (pattern & mask)``; a zero mask matches any word. ``offset_type`` and
    ``word_offset`` select the 16-bit frame word. ``ingress_portmap`` is the per-pattern source-port
    bitmap (``ACL_SP``). ``cmp_sel`` and the upper VAWD2 bits are preserved as unknown/reserved.
    """

    pattern: int
    mask: int
    offset_type: AclOffsetType
    word_offset: int
    ingress_portmap: int = 0xFF
    table_enable: bool = True
    cmp_sel: int = 0
    reserved_vawd2: int = 0

    def __post_init__(self) -> None:
        _check_range("pattern", self.pattern, 0, 0xFFFF)
        _check_range("mask", self.mask, 0, 0xFFFF)
        _check_range("offset_type", int(self.offset_type), 0, 0x7)
        _check_range("word_offset", self.word_offset, 0, 0x7F)
        _check_range("ingress_portmap", self.ingress_portmap, 0, 0xFF)
        _check_bool("table_enable", self.table_enable)
        _check_range("cmp_sel", self.cmp_sel, 0, 1)
        _check_range("reserved_vawd2", self.reserved_vawd2, 0, 0xFFF)

    @property
    def byte_offset(self) -> int:
        return self.word_offset * 2

    @property
    def normalized_pattern(self) -> int:
        return self.pattern & self.mask

    def matches(self, packet_word: int) -> bool:
        _check_range("packet_word", packet_word, 0, 0xFFFF)
        return (packet_word & self.mask) == self.normalized_pattern

    def encode(self) -> tuple[int, int]:
        vawd1 = (self.mask << 16) | self.pattern
        vawd2 = self.reserved_vawd2 << ACL_PATTERN_RESERVED_SHIFT
        vawd2 |= ACL_TABLE_EN if self.table_enable else 0
        vawd2 |= int(self.offset_type) << ACL_OFFSET_TYPE_SHIFT
        vawd2 |= self.ingress_portmap << ACL_INGRESS_PORTMAP_SHIFT
        vawd2 |= self.word_offset << ACL_WORD_OFFSET_SHIFT
        vawd2 |= ACL_CMP_SEL if self.cmp_sel else 0
        return vawd1, vawd2

    @classmethod
    def decode(cls, vawd1: int, vawd2: int) -> AclPattern:
        _check_range("VAWD1", vawd1, 0, 0xFFFFFFFF)
        _check_range("VAWD2", vawd2, 0, 0xFFFFFFFF)
        return cls(
            pattern=vawd1 & 0xFFFF,
            mask=(vawd1 >> 16) & 0xFFFF,
            offset_type=AclOffsetType((vawd2 >> ACL_OFFSET_TYPE_SHIFT) & 0x7),
            word_offset=(vawd2 >> ACL_WORD_OFFSET_SHIFT) & 0x7F,
            ingress_portmap=(vawd2 >> ACL_INGRESS_PORTMAP_SHIFT) & 0xFF,
            table_enable=bool(vawd2 & ACL_TABLE_EN),
            cmp_sel=1 if vawd2 & ACL_CMP_SEL else 0,
            reserved_vawd2=(vawd2 >> ACL_PATTERN_RESERVED_SHIFT) & 0xFFF,
        )


@dataclass(frozen=True)
class AclPatternSelection:
    """One 64-bit mask-table entry: the pattern entries ANDed for a rule."""

    bitmap: int
    width: int = ACL_PATTERN_BITMAP_WIDTH

    def __post_init__(self) -> None:
        _check_range("width", self.width, 1, ACL_PATTERN_BITMAP_WIDTH)
        _check_range("bitmap", self.bitmap, 0, (1 << self.width) - 1)

    @property
    def indices(self) -> tuple[int, ...]:
        return tuple(index for index in range(self.width) if self.bitmap & (1 << index))

    @classmethod
    def from_indices(cls, indices: Iterable[int], width: int = ACL_PATTERN_BITMAP_WIDTH) -> AclPatternSelection:
        indices = tuple(indices)
        if len(set(indices)) != len(indices):
            raise CodecError("duplicate pattern indices")
        bitmap = 0
        for index in indices:
            _check_range("pattern index", index, 0, width - 1)
            bitmap |= 1 << index
        return cls(bitmap=bitmap, width=width)

    def encode(self) -> tuple[int, int]:
        return self.bitmap & 0xFFFFFFFF, (self.bitmap >> 32) & 0xFFFFFFFF

    @classmethod
    def decode(cls, vawd1: int, vawd2: int, width: int = ACL_PATTERN_BITMAP_WIDTH) -> AclPatternSelection:
        _check_range("VAWD1", vawd1, 0, 0xFFFFFFFF)
        _check_range("VAWD2", vawd2, 0, 0xFFFFFFFF)
        return cls(bitmap=(vawd2 << 32) | vawd1, width=width)


@dataclass(frozen=True)
class AclAction:
    """One 64-bit ACL action/rule-table entry.

    VAWD1 fields follow the RFC's action macros. VAWD2 fields follow the trTCM values exercised by
    the historical utilities; all other VAWD2 bits are preserved in ``reserved_vawd2``. The two high
    VAWD1 bits are not defined by the recovered sources and are preserved in ``reserved_vawd1``.
    """

    mangle: bool = False
    interrupt_enable: bool = False
    counter_enable: bool = False
    counter_index: int = 0
    vlan_port_enable: bool = False
    da_swap: bool = False
    sa_swap: bool = False
    pppoe_remove: bool = False
    lock_vlan: bool = False
    egress_tag: int = 0
    portmap: int = 0
    port_enable: bool = False
    user_priority: int = 0
    mirror_enable: bool = False
    port_forward: AclPortForward = AclPortForward.DEFAULT
    trtcm_green: int = 0
    trtcm_yellow: int = 0
    trtcm_red: int = 0
    trtcm_drop_pcd: bool = False
    reserved_vawd1: int = 0
    reserved_vawd2: int = 0

    def __post_init__(self) -> None:
        for name, value in (
            ("mangle", self.mangle),
            ("interrupt_enable", self.interrupt_enable),
            ("counter_enable", self.counter_enable),
            ("vlan_port_enable", self.vlan_port_enable),
            ("da_swap", self.da_swap),
            ("sa_swap", self.sa_swap),
            ("pppoe_remove", self.pppoe_remove),
            ("lock_vlan", self.lock_vlan),
            ("port_enable", self.port_enable),
            ("mirror_enable", self.mirror_enable),
            ("trtcm_drop_pcd", self.trtcm_drop_pcd),
        ):
            _check_bool(name, value)
        _check_range("counter_index", self.counter_index, 0, 0x7)
        _check_range("egress_tag", self.egress_tag, 0, 0x7)
        _check_range("portmap", self.portmap, 0, 0xFF)
        _check_range("user_priority", self.user_priority, 0, 0x7)
        _check_range("port_forward", int(self.port_forward), 0, 0x7)
        _check_range("trtcm_green", self.trtcm_green, 0, 0x1)
        _check_range("trtcm_yellow", self.trtcm_yellow, 0, 0x3)
        _check_range("trtcm_red", self.trtcm_red, 0, 0x3)
        _check_range("reserved_vawd1", self.reserved_vawd1, 0, 0x3)
        _check_range("reserved_vawd2", self.reserved_vawd2, 0, 0xFFFFFFFF)
        if self.reserved_vawd2 & ACL_TRTCM_KNOWN_MASK:
            raise CodecError("reserved_vawd2 overlaps a known trTCM field")

    def encode(self) -> tuple[int, int]:
        vawd1 = self.reserved_vawd1 << 30
        vawd1 |= ACL_MANG if self.mangle else 0
        vawd1 |= ACL_INT_EN if self.interrupt_enable else 0
        vawd1 |= ACL_CNT_EN if self.counter_enable else 0
        vawd1 |= self.counter_index << ACL_CNT_IDX_SHIFT
        vawd1 |= ACL_VLAN_PORT_EN if self.vlan_port_enable else 0
        vawd1 |= ACL_DA_SWAP if self.da_swap else 0
        vawd1 |= ACL_SA_SWAP if self.sa_swap else 0
        vawd1 |= ACL_PPP_RM if self.pppoe_remove else 0
        vawd1 |= ACL_LKY_VLAN if self.lock_vlan else 0
        vawd1 |= self.egress_tag << ACL_EG_TAG_SHIFT
        vawd1 |= self.portmap << ACL_PORT_SHIFT
        vawd1 |= ACL_PORT_EN if self.port_enable else 0
        vawd1 |= self.user_priority << ACL_PRI_USER_SHIFT
        vawd1 |= ACL_MIR_EN if self.mirror_enable else 0
        vawd1 |= int(self.port_forward)

        vawd2 = self.reserved_vawd2
        vawd2 |= self.trtcm_green << ACL_TRTCM_GREEN_SHIFT
        vawd2 |= self.trtcm_yellow << ACL_TRTCM_YELLOW_SHIFT
        vawd2 |= self.trtcm_red << ACL_TRTCM_RED_SHIFT
        vawd2 |= ACL_TRTCM_DROP_PCD if self.trtcm_drop_pcd else 0
        return vawd1, vawd2

    @classmethod
    def decode(cls, vawd1: int, vawd2: int) -> AclAction:
        _check_range("VAWD1", vawd1, 0, 0xFFFFFFFF)
        _check_range("VAWD2", vawd2, 0, 0xFFFFFFFF)
        return cls(
            mangle=bool(vawd1 & ACL_MANG),
            interrupt_enable=bool(vawd1 & ACL_INT_EN),
            counter_enable=bool(vawd1 & ACL_CNT_EN),
            counter_index=(vawd1 >> ACL_CNT_IDX_SHIFT) & 0x7,
            vlan_port_enable=bool(vawd1 & ACL_VLAN_PORT_EN),
            da_swap=bool(vawd1 & ACL_DA_SWAP),
            sa_swap=bool(vawd1 & ACL_SA_SWAP),
            pppoe_remove=bool(vawd1 & ACL_PPP_RM),
            lock_vlan=bool(vawd1 & ACL_LKY_VLAN),
            egress_tag=(vawd1 >> ACL_EG_TAG_SHIFT) & 0x7,
            portmap=(vawd1 >> ACL_PORT_SHIFT) & 0xFF,
            port_enable=bool(vawd1 & ACL_PORT_EN),
            user_priority=(vawd1 >> ACL_PRI_USER_SHIFT) & 0x7,
            mirror_enable=bool(vawd1 & ACL_MIR_EN),
            port_forward=AclPortForward(vawd1 & ACL_PORT_FW_MASK),
            trtcm_green=(vawd2 >> ACL_TRTCM_GREEN_SHIFT) & 0x1,
            trtcm_yellow=(vawd2 >> ACL_TRTCM_YELLOW_SHIFT) & 0x3,
            trtcm_red=(vawd2 >> ACL_TRTCM_RED_SHIFT) & 0x3,
            trtcm_drop_pcd=bool(vawd2 & ACL_TRTCM_DROP_PCD),
            reserved_vawd1=(vawd1 >> 30) & 0x3,
            reserved_vawd2=vawd2 & ~ACL_TRTCM_KNOWN_MASK,
        )


def ipv6_prefix_patterns(
    prefix: str | ipaddress.IPv6Network,
    *,
    first_word_offset: int,
    ingress_portmap: int = 0xFF,
    offset_type: AclOffsetType = AclOffsetType.IPV6_HEADER,
) -> tuple[AclPattern, ...]:
    """Build the 16-bit pattern words for an IPv6 prefix under the working model.

    ``first_word_offset`` is the word position of the 128-bit field inside the offset base (4 for
    the source address, 12 for the destination address). The helper emits one pattern per 16-bit
    word covered by the prefix; a non-multiple-of-16 prefix gets a partial mask on its last word.
    This is a model, not a claim that the hardware costs one pattern per word.
    """

    network = prefix if isinstance(prefix, ipaddress.IPv6Network) else ipaddress.IPv6Network(prefix, strict=False)
    _check_range("prefix length", network.prefixlen, 0, 128)
    _check_range("first_word_offset", first_word_offset, 0, 0x7F)
    _check_range("ingress_portmap", ingress_portmap, 0, 0xFF)

    patterns: list[AclPattern] = []
    address = int(network.network_address)
    for index in range(8):
        bits = min(16, max(0, network.prefixlen - index * 16))
        if bits == 0:
            break
        word_offset = first_word_offset + index
        if word_offset > 0x7F:
            raise CodecError("prefix exceeds the 7-bit word-offset field")
        word = (address >> (112 - index * 16)) & 0xFFFF
        mask = (0xFFFF << (16 - bits)) & 0xFFFF
        patterns.append(
            AclPattern(
                pattern=word & mask,
                mask=mask,
                offset_type=offset_type,
                word_offset=word_offset,
                ingress_portmap=ingress_portmap,
            )
        )
    return tuple(patterns)


def ipv6_next_header_pattern(
    next_header: int,
    *,
    ingress_portmap: int = 0xFF,
    offset_type: AclOffsetType = AclOffsetType.IPV6_HEADER,
) -> AclPattern:
    """Match the IPv6 fixed-header Next Header byte (word 3, high byte)."""

    _check_range("next_header", next_header, 0, 0xFF)
    return AclPattern(
        pattern=next_header << 8,
        mask=0xFF00,
        offset_type=offset_type,
        word_offset=IPV6_NEXT_HEADER_WORD,
        ingress_portmap=ingress_portmap,
    )


def ipv6_traffic_class_pattern(
    traffic_class: int,
    *,
    ingress_portmap: int = 0xFF,
    offset_type: AclOffsetType = AclOffsetType.IPV6_HEADER,
) -> AclPattern:
    """Match the IPv6 Traffic Class field under the assumed word/bit order."""

    _check_range("traffic_class", traffic_class, 0, 0xFF)
    return AclPattern(
        pattern=traffic_class << 4,
        mask=0x0FF0,
        offset_type=offset_type,
        word_offset=0,
        ingress_portmap=ingress_portmap,
    )


def ipv6_flow_label_patterns(
    flow_label: int,
    *,
    ingress_portmap: int = 0xFF,
    offset_type: AclOffsetType = AclOffsetType.IPV6_HEADER,
) -> tuple[AclPattern, AclPattern]:
    """Match the 20-bit IPv6 Flow Label with two pattern words.

    The label's high four bits live in the low nibble of word 0; the low 16 bits are word 1. This
    split assumes the conventional big-endian bit order and is labelled unresolved until measured.
    """

    _check_range("flow_label", flow_label, 0, 0xFFFFF)
    high = AclPattern(
        pattern=(flow_label >> 16) & 0xF,
        mask=0x000F,
        offset_type=offset_type,
        word_offset=0,
        ingress_portmap=ingress_portmap,
    )
    low = AclPattern(
        pattern=flow_label & 0xFFFF,
        mask=0xFFFF,
        offset_type=offset_type,
        word_offset=1,
        ingress_portmap=ingress_portmap,
    )
    return high, low


def ethernet_ethertype_pattern(ethertype: int, *, ingress_portmap: int = 0xFF) -> AclPattern:
    """Match the untagged Ethernet EtherType at MAC-header word 6 (byte 12)."""

    _check_range("ethertype", ethertype, 0, 0xFFFF)
    return AclPattern(
        pattern=ethertype,
        mask=0xFFFF,
        offset_type=AclOffsetType.MAC_HEADER,
        word_offset=6,
        ingress_portmap=ingress_portmap,
    )


def format_metadata() -> list[dict[str, object]]:
    """Describe the source-scoped entry formats for documentation/tests."""

    return [
        {
            "name": "pattern-entry",
            "width": 64,
            "fields": [
                {"name": "compare_mask", "vawd": 1, "bits": "31:16", "scope": "source-defined"},
                {"name": "compare_pattern", "vawd": 1, "bits": "15:0", "scope": "source-defined"},
                {"name": "reserved", "vawd": 2, "bits": "31:20", "scope": "reserved"},
                {"name": "table_enable", "vawd": 2, "bits": "19", "scope": "source-defined"},
                {"name": "offset_type", "vawd": 2, "bits": "18:16", "scope": "source-defined"},
                {"name": "ingress_portmap", "vawd": 2, "bits": "15:8", "scope": "source-implemented"},
                {"name": "word_offset", "vawd": 2, "bits": "7:1", "scope": "source-implemented"},
                {"name": "cmp_sel", "vawd": 2, "bits": "0", "scope": "unresolved"},
            ],
        },
        {
            "name": "mask-entry",
            "width": 64,
            "fields": [
                {"name": "pattern_bitmap", "vawd": "1+2", "bits": "63:0", "scope": "source-implemented"},
            ],
        },
        {
            "name": "action-entry",
            "width": 64,
            "fields": [
                {"name": "reserved", "vawd": 1, "bits": "31:30", "scope": "reserved"},
                {"name": "action", "vawd": 1, "bits": "29:0", "scope": "source-defined"},
                {"name": "trtcm", "vawd": 2, "bits": "12,10:9,7:6,0", "scope": "source-implemented"},
                {"name": "reserved", "vawd": 2, "bits": "other", "scope": "reserved"},
            ],
        },
    ]
