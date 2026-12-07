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


def test_field_ownership_matrix():
    assert shipping_foe.FIELD_OWNERSHIP["sport"]["cpu_write"] == "none"
    assert shipping_foe.FIELD_OWNERSHIP["dport"]["cpu_write"] == "none"
    assert shipping_foe.FIELD_OWNERSHIP["prot"]["cpu_write"] == "none"
    assert shipping_foe.FIELD_OWNERSHIP["dmac"]["cpu_write"] == "PpeFillInL2Info"


def test_entry_view_tracks_state():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_3T_ROUTE,
        state=shipping_foe.EntryState.UNBIND,
        sip=ipaddress.IPv6Address("::1"),
        dip=ipaddress.IPv6Address("::2"),
    )
    assert entry.view == "unbind"
    assert shipping_foe.entry_view(entry.encode()) == "unbind"
    entry.state = shipping_foe.EntryState.BIND
    assert entry.view == "bind"
    assert shipping_foe.entry_view(entry.encode()) == "bind"


def test_decode_hardware_view_preserves_nonzero_keys():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("2001:db8::1"),
        dip=ipaddress.IPv6Address("2001:db8::2"),
        sport=0x1234,
        dport=0x5678,
    )
    view = shipping_foe.decode_hardware_view(entry.encode())
    assert view["view"] == "bind"
    assert view["prot"] is None
    assert view["ports"]["mode"] == "transport_ports"
    assert view["ports"]["sport"] == 0x1234
    assert view["ports"]["dport"] == 0x5678


def test_flow_label_interpretation():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("2001:db8::1"),
        dip=ipaddress.IPv6Address("2001:db8::2"),
        sport=0x1234,
        dport=0x5678,
    )
    raw = entry.encode()
    assert not shipping_foe.flow_label_enabled(0)
    assert shipping_foe.flow_label_enabled(shipping_foe.FLAB_BIT)
    ports = shipping_foe.interpret_ports(raw, 0)
    assert ports["mode"] == "transport_ports"
    assert ports["sport"] == 0x1234
    assert ports["dport"] == 0x5678
    labels = shipping_foe.interpret_ports(raw, shipping_foe.FLAB_BIT)
    assert labels["mode"] == "flow_label"
    assert labels["flow_label"] == ((0x1234 << 16) | 0x5678) & 0xFFFFF


def test_interpret_ports_rejects_three_tuple():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_3T_ROUTE,
        sip=ipaddress.IPv6Address("::1"),
        dip=ipaddress.IPv6Address("::2"),
        prot=58,
    )
    with pytest.raises(ValueError):
        shipping_foe.interpret_ports(entry.encode())


def test_overlay_preserves_hardware_keys():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("2001:db8::1"),
        dip=ipaddress.IPv6Address("2001:db8::2"),
        sport=0x1234,
        dport=0x5678,
        resv1=0x11223344,
        act_dp=1,
    )
    base = entry.encode()
    overlaid = shipping_foe.overlay_software_fields(
        base,
        dmac=b"\x02\x00\x00\x00\x00\x01",
        smac=b"\x02\x00\x00\x00\x00\x02",
        vlan1=100,
        vlan2=200,
        etype=0x86DD,
        pppoe_id=0x1234,
        timestamp=0x1234,
        ttl=1,
        cah=1,
        vlan_layer=1,
        psn=0,
        vpm=1,
        iblk2=0x22222222,
        act_dp=5,
        state=shipping_foe.EntryState.BIND,
    )
    assert overlaid[0x04:0x34] == base[0x04:0x34]
    decoded = shipping_foe.ShippingFoeEntry.decode(overlaid)
    assert decoded.sip == entry.sip
    assert decoded.dip == entry.dip
    assert decoded.sport == entry.sport
    assert decoded.dport == entry.dport
    assert decoded.state is shipping_foe.EntryState.BIND
    assert decoded.vlan1 == 100
    assert decoded.vlan2 == 200
    assert decoded.etype == 0x86DD
    assert decoded.pppoe_id == 0x1234
    assert decoded.iblk2 == 0x22222222
    assert decoded.act_dp == 5


def test_overlay_preserves_unbind_pcnt_alias_bits():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_3T_ROUTE,
        state=shipping_foe.EntryState.UNBIND,
        sip=ipaddress.IPv6Address("::1"),
        dip=ipaddress.IPv6Address("::2"),
        time_stamp=0xA5,
        pcnt=0x8080,
        preb=1,
    )
    overlaid = shipping_foe.overlay_software_fields(entry.encode(), timestamp=0x1234)
    decoded = shipping_foe.ShippingFoeEntry.decode(overlaid)
    assert decoded.ka == 1
    assert decoded.rmt == 1
    assert decoded.state is shipping_foe.EntryState.BIND


def test_decode_hardware_view_does_not_fabricate_1t_addresses():
    raw = bytearray(80)
    raw[0:4] = (shipping_foe.PacketType.IPV6_1T_ROUTE << 25).to_bytes(4, "little")
    view = shipping_foe.decode_hardware_view(bytes(raw))
    assert view["sip"] is None
    assert view["dip"] is None


def test_overlay_rejects_wrong_size():
    with pytest.raises(ValueError):
        shipping_foe.overlay_software_fields(b"\x00" * 64)


def test_overlay_rejects_unbind_state():
    entry = shipping_foe.ShippingFoeEntry(
        pkt_type=shipping_foe.PacketType.IPV6_5T_ROUTE,
        sip=ipaddress.IPv6Address("::1"),
        dip=ipaddress.IPv6Address("::2"),
    )
    with pytest.raises(ValueError):
        shipping_foe.overlay_software_fields(entry.encode(), state=shipping_foe.EntryState.UNBIND)


def test_decode_rejects_wrong_size():
    with pytest.raises(ValueError):
        shipping_foe.ShippingFoeEntry.decode(b"\x00" * 64)
