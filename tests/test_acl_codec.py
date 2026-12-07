from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import acl_codec  # noqa: E402


def test_vtcr_magic_values():
    assert acl_codec.AclVtcrCommand(acl_codec.AclCommand.WR_PATTERN, 0).encode() == 0x80005000
    assert acl_codec.AclVtcrCommand(acl_codec.AclCommand.WR_MASK, 0).encode() == 0x80009000
    assert acl_codec.AclVtcrCommand(acl_codec.AclCommand.WR_ACTION, 0).encode() == 0x8000B000
    assert acl_codec.AclVtcrCommand(acl_codec.AclCommand.WR_RATE, 0).encode() == 0x8000D000
    assert acl_codec.AclVtcrCommand(acl_codec.AclCommand.WR_TRTCM, 0).encode() == 0x80007000


def test_vtcr_roundtrip_and_unknown_function():
    command = acl_codec.AclVtcrCommand(5, 63, busy=True, invalid=False, reserved=0x2A)
    assert acl_codec.AclVtcrCommand.decode(command.encode()) == command

    unknown = acl_codec.AclVtcrCommand.decode(0x80006007)
    assert unknown.function == 6
    assert unknown.index == 7
    assert unknown.acl_function is None


def test_pattern_golden_ethertype():
    pattern = acl_codec.ethernet_ethertype_pattern(0x86DD)
    vawd1, vawd2 = pattern.encode()
    assert vawd1 == 0xFFFF86DD
    assert vawd2 == 0x0008FF0C
    assert acl_codec.AclPattern.decode(vawd1, vawd2) == pattern


def test_pattern_zero_mask_matches_all():
    pattern = acl_codec.AclPattern(
        pattern=0,
        mask=0,
        offset_type=acl_codec.AclOffsetType.IPV6_HEADER,
        word_offset=0,
    )
    assert pattern.matches(0)
    assert pattern.matches(0xFFFF)
    assert pattern.normalized_pattern == 0


def test_pattern_mask_semantics():
    pattern = acl_codec.AclPattern(
        pattern=0x1234,
        mask=0xFF00,
        offset_type=acl_codec.AclOffsetType.IPV6_HEADER,
        word_offset=4,
    )
    assert pattern.matches(0x1234)
    assert pattern.matches(0x12FF)
    assert not pattern.matches(0x1334)


def test_pattern_reserved_roundtrip():
    pattern = acl_codec.AclPattern(
        pattern=0x1234,
        mask=0xFFFF,
        offset_type=acl_codec.AclOffsetType.IPV6_HEADER,
        word_offset=4,
        ingress_portmap=0x1F,
        table_enable=False,
        cmp_sel=1,
        reserved_vawd2=0xABC,
    )
    assert acl_codec.AclPattern.decode(*pattern.encode()) == pattern


def test_ipv6_prefix_64():
    patterns = acl_codec.ipv6_prefix_patterns("2001:db8:1234:5678::/64", first_word_offset=4)
    assert [(p.pattern, p.mask, p.word_offset) for p in patterns] == [
        (0x2001, 0xFFFF, 4),
        (0x0DB8, 0xFFFF, 5),
        (0x1234, 0xFFFF, 6),
        (0x5678, 0xFFFF, 7),
    ]
    assert all(p.offset_type == acl_codec.AclOffsetType.IPV6_HEADER for p in patterns)


def test_ipv6_prefix_56_uses_partial_mask():
    patterns = acl_codec.ipv6_prefix_patterns("2001:db8:1234:5600::/56", first_word_offset=4)
    assert len(patterns) == 4
    assert (patterns[-1].pattern, patterns[-1].mask, patterns[-1].word_offset) == (0x5600, 0xFF00, 7)


def test_ipv6_prefix_zero_is_match_all():
    assert acl_codec.ipv6_prefix_patterns("::/0", first_word_offset=4) == ()


def test_ipv6_prefix_destination_word_base():
    patterns = acl_codec.ipv6_prefix_patterns("2001:db8::/64", first_word_offset=12)
    assert [p.word_offset for p in patterns] == [12, 13, 14, 15]


def test_ipv6_prefix_rejects_word_offset_overflow():
    with pytest.raises(acl_codec.CodecError):
        acl_codec.ipv6_prefix_patterns("::/128", first_word_offset=121)


def test_ipv6_next_header_pattern():
    pattern = acl_codec.ipv6_next_header_pattern(17)
    assert (pattern.pattern, pattern.mask, pattern.word_offset) == (0x1100, 0xFF00, 3)


def test_ipv6_traffic_class_pattern():
    pattern = acl_codec.ipv6_traffic_class_pattern(0x2E)
    assert (pattern.pattern, pattern.mask, pattern.word_offset) == (0x02E0, 0x0FF0, 0)


def test_ipv6_flow_label_patterns():
    high, low = acl_codec.ipv6_flow_label_patterns(0xABCDE)
    assert (high.pattern, high.mask, high.word_offset) == (0xA, 0xF, 0)
    assert (low.pattern, low.mask, low.word_offset) == (0xBCDE, 0xFFFF, 1)


def test_pattern_selection_roundtrip():
    selection = acl_codec.AclPatternSelection.from_indices((0, 2, 5))
    assert selection.bitmap == 0x25
    assert selection.indices == (0, 2, 5)
    assert selection.encode() == (0x25, 0)
    assert acl_codec.AclPatternSelection.decode(*selection.encode()) == selection


def test_pattern_selection_rejects_duplicates_and_out_of_range():
    with pytest.raises(acl_codec.CodecError):
        acl_codec.AclPatternSelection.from_indices((1, 1))
    with pytest.raises(acl_codec.CodecError):
        acl_codec.AclPatternSelection.from_indices((64,))


def test_action_drop_golden():
    action = acl_codec.AclAction(
        interrupt_enable=True,
        counter_enable=True,
        counter_index=2,
        port_forward=acl_codec.AclPortForward.DROP,
    )
    vawd1, vawd2 = action.encode()
    assert (vawd1, vawd2) == (0x1A000007, 0)
    assert acl_codec.AclAction.decode(vawd1, vawd2) == action


def test_action_cpu_trap_golden():
    action = acl_codec.AclAction(port_enable=True, portmap=1 << 5, egress_tag=1)
    assert action.encode() == (0x00012080, 0)


def test_action_trtcm_and_reserved_roundtrip():
    action = acl_codec.AclAction(
        trtcm_green=1,
        trtcm_yellow=2,
        trtcm_red=3,
        trtcm_drop_pcd=True,
        reserved_vawd1=3,
        reserved_vawd2=0x80000000,
    )
    assert acl_codec.AclAction.decode(*action.encode()) == action


def test_action_rejects_reserved_overlap():
    with pytest.raises(acl_codec.CodecError):
        acl_codec.AclAction(reserved_vawd2=1 << 12)


def test_random_pattern_roundtrip():
    rng = random.Random(20261207)
    for _ in range(200):
        pattern = acl_codec.AclPattern(
            pattern=rng.randrange(1 << 16),
            mask=rng.randrange(1 << 16),
            offset_type=acl_codec.AclOffsetType(rng.randrange(8)),
            word_offset=rng.randrange(128),
            ingress_portmap=rng.randrange(256),
            table_enable=bool(rng.getrandbits(1)),
            cmp_sel=rng.randrange(2),
            reserved_vawd2=rng.randrange(1 << 12),
        )
        assert acl_codec.AclPattern.decode(*pattern.encode()) == pattern


def test_random_action_roundtrip():
    rng = random.Random(20261208)
    for _ in range(200):
        action = acl_codec.AclAction(
            mangle=bool(rng.getrandbits(1)),
            interrupt_enable=bool(rng.getrandbits(1)),
            counter_enable=bool(rng.getrandbits(1)),
            counter_index=rng.randrange(8),
            vlan_port_enable=bool(rng.getrandbits(1)),
            da_swap=bool(rng.getrandbits(1)),
            sa_swap=bool(rng.getrandbits(1)),
            pppoe_remove=bool(rng.getrandbits(1)),
            lock_vlan=bool(rng.getrandbits(1)),
            egress_tag=rng.randrange(8),
            portmap=rng.randrange(256),
            port_enable=bool(rng.getrandbits(1)),
            user_priority=rng.randrange(8),
            mirror_enable=bool(rng.getrandbits(1)),
            port_forward=acl_codec.AclPortForward(rng.randrange(8)),
            trtcm_green=rng.randrange(2),
            trtcm_yellow=rng.randrange(4),
            trtcm_red=rng.randrange(4),
            trtcm_drop_pcd=bool(rng.getrandbits(1)),
            reserved_vawd1=rng.randrange(4),
            reserved_vawd2=rng.getrandbits(32) & ~acl_codec.ACL_TRTCM_KNOWN_MASK,
        )
        assert acl_codec.AclAction.decode(*action.encode()) == action


def test_format_metadata():
    metadata = acl_codec.format_metadata()
    assert {item["name"] for item in metadata} == {"pattern-entry", "mask-entry", "action-entry"}
    assert acl_codec.HARDWARE_ACCESS_NOTE.startswith("offline only")


def test_byte_derived_word_vectors():
    ethertype = int.from_bytes(b"\x86\xdd", "big")
    assert acl_codec.ethernet_ethertype_pattern(ethertype).matches(ethertype)
    next_header_word = int.from_bytes(b"\x11\x00", "big")
    assert acl_codec.ipv6_next_header_pattern(0x11).matches(next_header_word)
