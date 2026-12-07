from __future__ import annotations

import ipaddress
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import shipping_foe  # noqa: E402


def test_constants_match_shipping_evidence():
    assert shipping_foe.SHIPPING_ENTRY_SIZE == 80
    assert shipping_foe.SHIPPING_TABLE_ENTRIES == 16_384
    assert shipping_foe.SHIPPING_TABLE_BYTES == 0x140000
    assert shipping_foe.BOUNDARY_OFFSETS == (12, 25, 38, 51, 76, 89, 102)
    assert shipping_foe.HASH_SEED == 0x12345678


def test_reserved_indices_are_the_shipping_boundary_list():
    reserved = shipping_foe.reserved_indices()
    assert reserved[:7] == (12, 25, 38, 51, 76, 89, 102)
    assert reserved[7:14] == (140, 153, 166, 179, 204, 217, 230)
    assert len(reserved) == 7 * 128
    assert len(set(reserved)) == len(reserved)
    assert all(index % 128 in shipping_foe.BOUNDARY_OFFSETS for index in reserved)
    assert all(index < shipping_foe.SHIPPING_TABLE_ENTRIES for index in reserved)


def test_table_layout():
    layout = shipping_foe.table_layout()
    assert layout["entries"] == 16_384
    assert layout["entry_size"] == 80
    assert layout["table_bytes"] == 0x140000
    assert layout["reserved_count"] == 896
    assert layout["hash_seed"] == "0x12345678"


def test_ipv6_5t_roundtrip():
    rng = random.Random(20261207)
    for _ in range(200):
        entry = shipping_foe.ShippingFoeEntry(
            pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
            sip=ipaddress.IPv6Address(rng.getrandbits(128)),
            dip=ipaddress.IPv6Address(rng.getrandbits(128)),
            sport=rng.randrange(0, 65536),
            dport=rng.randrange(0, 65536),
            udp=rng.randrange(2),
            sta=0,
            vlan1=rng.randrange(0, 4096),
            etype=0x86DD,
            vlan2=rng.randrange(0, 4096),
            pppoe_id=rng.randrange(0, 65536),
            dmac=rng.randbytes(6),
            smac=rng.randbytes(6),
            iblk2=rng.getrandbits(32),
        )
        raw = entry.encode()
        assert len(raw) == 80
        decoded = shipping_foe.ShippingFoeEntry.decode(raw)
        assert decoded.pkt_type is entry.pkt_type
        assert decoded.state is entry.state
        assert decoded.sip == entry.sip
        assert decoded.dip == entry.dip
        assert decoded.sport == entry.sport
        assert decoded.dport == entry.dport
        assert decoded.udp == entry.udp
        assert decoded.vlan1 == entry.vlan1
        assert decoded.etype == entry.etype
        assert decoded.vlan2 == entry.vlan2
        assert decoded.pppoe_id == entry.pppoe_id
        assert decoded.dmac == entry.dmac
        assert decoded.smac == entry.smac
        assert decoded.iblk2 == entry.iblk2


def test_ipv6_3t_roundtrip():
    rng = random.Random(20261208)
    for _ in range(200):
        entry = shipping_foe.ShippingFoeEntry(
            pkt_type=shipping_foe.PacketType.IPV6_3T_ROUTE,
            sip=ipaddress.IPv6Address(rng.getrandbits(128)),
            dip=ipaddress.IPv6Address(rng.getrandbits(128)),
            prot=rng.randrange(0, 256),
        )
        raw = entry.encode()
        decoded = shipping_foe.ShippingFoeEntry.decode(raw)
        assert decoded.pkt_type is entry.pkt_type
        assert decoded.sip == entry.sip
        assert decoded.dip == entry.dip
        assert decoded.prot == entry.prot


def test_bitfield_positions_match_the_source():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("2001:db8::1"),
        dip=ipaddress.IPv6Address("2001:db8::2"),
        state=shipping_foe.EntryState.BIND,
        udp=1,
        sta=0,
    )
    raw = entry.encode()
    info = int.from_bytes(raw[0:4], "little")
    assert (info >> 25) & 0x7 == 5
    assert (info >> 28) & 0x3 == 2
    assert (info >> 30) & 0x1 == 1
    assert (info >> 31) & 0x1 == 0


def test_address_word_order_is_source_derived():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("2001:db8::1"),
        dip=ipaddress.IPv6Address("2001:db8::2"),
    )
    raw = entry.encode()
    # ntohl() of the first network-order word 0x20010db8, stored little-endian.
    assert raw[0x04:0x08] == bytes.fromhex("b80d0120")
    assert raw[0x10:0x14] == bytes.fromhex("01000000")


def test_unbind_view_uses_the_other_info_block():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_3T_ROUTE,
        state=shipping_foe.EntryState.UNBIND,
        sip=ipaddress.IPv6Address("::1"),
        dip=ipaddress.IPv6Address("::2"),
        time_stamp=0xA5,
        pcnt=0x1234,
        preb=1,
    )
    raw = entry.encode()
    info = int.from_bytes(raw[0:4], "little")
    assert (info >> 0) & 0xFF == 0xA5
    assert (info >> 8) & 0xFFFF == 0x1234
    assert (info >> 24) & 0x1 == 1
    decoded = shipping_foe.ShippingFoeEntry.decode(raw)
    assert decoded.state is shipping_foe.EntryState.UNBIND
    assert decoded.time_stamp == 0xA5
    assert decoded.pcnt == 0x1234
    assert decoded.preb == 1


@pytest.mark.parametrize(
    "pkt_type",
    [
        shipping_foe.PacketType.IPV4_HNAPT,
        shipping_foe.PacketType.IPV4_HNAT,
        shipping_foe.PacketType.IPV6_1T_ROUTE,
        shipping_foe.PacketType.IPV6_6RD,
    ],
)
def test_unsupported_type_is_rejected_by_this_codec(pkt_type):
    with pytest.raises(ValueError):
        shipping_foe.ShippingFoeEntry(
            pkt_type=pkt_type,
            sip=ipaddress.IPv6Address("::1"),
            dip=ipaddress.IPv6Address("::2"),
        ).encode()


def test_reserved_words_and_act_dp_roundtrip():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("2001:db8::1"),
        dip=ipaddress.IPv6Address("2001:db8::2"),
        resv1=0x11223344,
        resv2=0x55667788,
        resv3=0x99AABBCC,
        resv4=0x1FFFFFF,
        act_dp=0x2A,
    )
    decoded = shipping_foe.ShippingFoeEntry.decode(entry.encode())
    assert decoded.resv1 == entry.resv1
    assert decoded.resv2 == entry.resv2
    assert decoded.resv3 == entry.resv3
    assert decoded.resv4 == entry.resv4
    assert decoded.act_dp == entry.act_dp


def test_prot_range_is_validated():
    with pytest.raises(ValueError):
        shipping_foe.ShippingFoeEntry(
            pkt_type=shipping_foe.PacketType.IPV6_3T_ROUTE,
            sip=ipaddress.IPv6Address("::1"),
            dip=ipaddress.IPv6Address("::2"),
            prot=256,
        ).encode()


def test_decode_rejects_wrong_size():
    with pytest.raises(ValueError):
        shipping_foe.ShippingFoeEntry.decode(b"\x00" * 64)
