# Offline ACL entry model and codec

**Status:** Phase IV-B.1 representation tool. Pure offline; no MMIO, DMA, netlink, ioctl, table
access or classifier installation.
**Implementation:** [`tools/acl_codec.py`](../../tools/acl_codec.py).
**Tests:** [`tests/test_acl_codec.py`](../../tests/test_acl_codec.py).

## 1. Purpose and non-goals

The codec gives the project a precise, reproducible representation of the fields that the recovered
RFC and utilities establish. It is deliberately smaller than a hardware programming library:

- it encodes and decodes pattern, mask/selection and action entries;
- it preserves reserved/unknown bits through a round trip;
- it provides IPv6 prefix/field helpers under an explicitly labelled working model;
- it performs no I/O and has no register or table backend.

It does **not** claim that the hardware accepts these entries, that the table indices exist on
MT7621, or that the working one-word-per-pattern model matches the comparator.

## 2. Data model

| Class | Fields | Source scope |
|---|---|---|
| `AclVtcrCommand` | function (4 bits), index (12 bits), busy, invalid, reserved | source-defined; utilities use the same shape |
| `AclPattern` | 16-bit pattern, 16-bit mask, offset type, word offset, ingress port map, table enable, `CMP_SEL`, reserved VAWD2 | pattern/mask/offset/port fields source-defined or source-implemented; `CMP_SEL` unresolved |
| `AclPatternSelection` | 64-bit pattern bitmap | source-implemented by the utilities |
| `AclAction` | mangle, interrupt, counter, VLAN/port, MAC swap, PPPoE removal, lock VLAN, egress tag, destination port, priority, mirror, forwarding mode, trTCM fields, reserved bits | RFC action bits + utility trTCM fields |
| `AclOffsetType` | MAC header, L2 payload, IP header, IP datagram, TCP/UDP header, TCP/UDP datagram, IPv6 header, reserved | RFC enum |
| `AclCommand` | 4/5 pattern, 8/9 mask, 10/11 action, 13 rate, 7 trTCM | RFC + utilities |

## 3. Encoding rules

### 3.1 VTCR

```text
value = busy<<31 | reserved<<17 | invalid<<16 | function<<12 | index
```

The busy bit is the table start/busy bit the driver polls. `invalid` is the VLAN-table invalid bit;
ACL commands should leave it clear. Bits 30:17 are preserved as reserved because the register is
shared with VLAN operations.

### 3.2 Pattern entry

```text
VAWD1 = mask<<16 | pattern
VAWD2 = reserved<<20 | table_enable<<19 | offset_type<<16
        | ingress_portmap<<8 | word_offset<<1 | cmp_sel
```

The comparison is modelled as `(packet_word & mask) == (pattern & mask)`. A zero compare mask is
modelled as match-all; the RFC's zero-mask step writes the mask/selection entry, not a compare mask.
Compare-mask polarity is inferred from the utilities.

### 3.3 Mask/selection entry

```text
VAWD1 = bitmap[31:0]
VAWD2 = bitmap[63:32]
```

Bit `i` selects pattern entry `i` for the rule. The utilities write `0x1` for one pattern and `0x3`
for two. The codec rejects a pattern index outside the selected width, so a rule that needs pattern
64 or above is reported as not encodable with the recovered 64-bit entry.

### 3.4 Action entry

```text
VAWD1 = reserved<<30 | mangle<<29 | interrupt<<28 | counter_enable<<27
        | counter_index<<24 | vlan_port_enable<<23 | da_swap<<22 | sa_swap<<21
        | pppoe_remove<<20 | lock_vlan<<19 | egress_tag<<16 | portmap<<8
        | port_enable<<7 | user_priority<<4 | mirror_enable<<3 | port_forward
VAWD2 = reserved | trtcm_green<<12 | trtcm_yellow<<9 | trtcm_red<<6 | trtcm_drop_pcd
```

`VAWD1` bits 31:30 are not defined by the recovered sources and are preserved. `VAWD2` is not
defined by the RFC; the utility-observed trTCM bits are encoded and all other bits are preserved.
`ACL_PORT_FW` values 1-3 are unassigned but decoded without loss.

## 4. Reserved and unknown fields

| Field | Treatment |
|---|---|
| Pattern `CMP_SEL` | stored (0/1), not interpreted |
| Pattern VAWD2 bits 31:20 | stored, not interpreted |
| Action VAWD1 bits 31:30 | stored, not interpreted |
| Action VAWD2 non-trTCM bits | stored, not interpreted |
| VTCR bits 30:17 | stored, not interpreted |
| Unknown VTCR function | decoded as an integer; `acl_function` returns `None` |
| Reserved `ACL_PORT_FW` 1-3 | decoded as named reserved values |

Round-trip tests use random values for every field, including the reserved regions, so a decode
followed by an encode reproduces the original words.

## 5. Fixtures

| Fixture | VAWD1 | VAWD2 |
|---|---:|---:|
| EtherType `0x86dd`, MAC header word 6, port map `0xff` | `0xffff86dd` | `0x0008ff0c` |
| VTCR write pattern 0 | `0x80005000` (VTCR) | - |
| VTCR write mask 0 | `0x80009000` (VTCR) | - |
| VTCR write action 0 | `0x8000b000` (VTCR) | - |
| Drop action, interrupt + counter, counter index 2 | `0x1a000007` | `0x00000000` |
| CPU-port action, port 5, egress tag 1 | `0x00012080` | `0x00000000` |
| Pattern selection for patterns 0 and 1 | `0x00000003` | `0x00000000` |

The IPv6 helpers produce, for `2001:db8:1234:5678::/64` at source word 4:

```text
(0x2001, 0xffff, word 4)
(0x0db8, 0xffff, word 5)
(0x1234, 0xffff, word 6)
(0x5678, 0xffff, word 7)
```

These fixtures are independently derived from the field tables, not captured from a device.

## 6. Source scope

| Model element | Label | Why |
|---|---|---|
| 16-bit pattern + 16-bit mask in VAWD1 | source-defined + source-implemented | RFC macros; utilities write `0xffff<<16 | value` |
| Offset type and 2-byte word offset | source-implemented | EtherType at type 0/word 6; IPv4 at type 2/words 8/9 |
| Ingress port map | source-implemented | utility writes the port map at bits 15:8 |
| Pattern-selection bitmap | source-implemented | utility writes `0x1`/`0x3` |
| Action fields | source-defined + source-implemented | RFC macros; utilities exercise drop, counter, priority, trTCM |
| `CMP_SEL` / wider compare | unresolved | never exercised; no datasheet |
| IPv6 offset type 6 | source-defined | RFC enum only; no utility command |
| Byte order / mask polarity | inferred | consistent with IPv4 utility use; not measured for IPv6 |
| Rule precedence / default | unknown | no source statement |

## 7. Usage

```python
import acl_codec

pattern = acl_codec.ethernet_ethertype_pattern(0x86DD)
vawd1, vawd2 = pattern.encode()
assert acl_codec.AclPattern.decode(vawd1, vawd2) == pattern

prefix = acl_codec.ipv6_prefix_patterns("2001:db8:1234:5678::/64", first_word_offset=4)
selection = acl_codec.AclPatternSelection.from_indices((0, 1, 2, 3))
```

The codec is a library; it has no CLI and no hardware side effects.

## 8. Limitations

- The one-16-bit-word-per-pattern model is a working assumption; `CMP_SEL` and a wider comparator
  are unresolved.
- The 64-bit pattern-selection width is source-confirmed for the utilities but may not be the whole
  story on a 256-pattern MT7531 table.
- The decoder preserves bits; it does not validate that a combination is meaningful to the hardware.
- Rule precedence, action combination, counters and meters are outside the codec.
