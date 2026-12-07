# Integrated switch ACL architecture and MT7621 applicability

**Status:** Phase IV-B.1 source-scoped reconstruction. Offline only; no register or table access.
**Scope:** External MT7530, the MT7621 integrated switch, MT7531 and the earlier Ralink block. This is
a candidate architecture assembled from pinned sources, not a vendor block diagram or a silicon
claim.

## 1. Block relationship

The inspected sources support a common table-access block across the MT7530/MT7531 families and the
MT7621-generation Ralink switch:

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| Upstream DSA binds `mediatek,mt7621` to `mt753x_table[ID_MT7621]` in `drivers/net/dsa/mt7530-mdio.c`; `mt7530.c` has MT7621 branches | The MT7621 integrated switch is driven through the mt7530 DSA family in current upstream | That the ACL block is present or usable on MT7621 |
| The RFC modifies `mt7530_setup` and `mt7531_setup`, adds `PORT_ACL_EN` to both, and calls `mt7530_setup_acl()` from `mt753x_setup` | The RFC author assumed the ACL block applies across the mt753x variants | A hardware test, capacity or physical implementation |
| Ralink `switch_gsw.c` is compiled for `CONFIG_RALINK_MT7620` or `CONFIG_RALINK_MT7621` and writes the same VTCR/VAWD commands | Source-level MT7621-generation applicability | MT7621 table sizes, comparator width or silicon behaviour |
| MediaTek `switch_fun.c` branches `chip_name == 0x7531/0x7988` versus the 7530 class and enforces 256/128/128 versus 64/32/32 | A chip-class capacity distinction in a public GPL utility | That MT7621 follows either branch |

The candidate relationship is therefore:

```text
earlier Ralink switch block
        -> MT7620/MT7621 integrated switch (Ralink utility path)
        -> external MT7530 class (64/32/32 utility branch)
        -> MT7531/MT7988 class (256/128/128 utility branch)
```

This is a **lineage hypothesis**, not a die-level proof. The MT7621's actual table capacities and
physical implementation remain unknown. Do not assume the MT7531 256/128/128 figures apply to
MT7621, and do not assume the MT7530 64/32/32 figures are verified either.

## 2. Register and table atlas

### 2.1 Registers

| Register | Offset | Fields | Scope |
|---|---:|---|---|
| `MT7530_VTCR` | `0x90` | bit 31 busy; bits 30:17 reserved; bit 16 invalid (VLAN); bits 15:12 function; bits 11:0 index | source-defined; utilities use the same shape |
| `MT7530_VAWD1` | `0x94` | 32-bit table payload word 1 | source-defined; utilities write it |
| `MT7530_VAWD2` | `0x98` | 32-bit table payload word 2 | source-defined; utilities write it |
| `MT7530_PCR_P(port)` | `0x2004 + port*0x100` | bit 10 `PORT_ACL_EN` | RFC; per-port enable |
| ACL IRQ / status | `MT7530_SYS_INT_STS` (`0x700c`) bit 31; upstream IRQ map line 31 | ACL interrupt; vendor `gsw_interrupt_mt7621()` reads/acks bits 0-4 and 17 but not bit 31 | current upstream + vendor lineage; hazard |

The VTCR is shared with VLAN table operations. A read of an ACL table entry is therefore not a
passive operation: it writes the command/index and polls the busy bit. The experiment package treats
any table read as write-risk.

Source-level MT7621 evidence: the vendor 4.14.54 `mt7530.c` uses the same `0x90/0x94/0x98` block for
VLAN functions 0/1 through MDIO-indirect access. It does not implement ACL, rate or trTCM
programming. This proves the table-access block exists on the generation; it does not prove ACL
ownership or usability.

The ACL status is `SYS_INT_STS` (`0x700c`) bit 31. The vendor handler reads/acks bits 0-4 and 17 but
not bit 31; a latched ACL status may be unacknowledged. Record STS/IMR and treat a new ACL status bit
or spurious IRQ as a stop condition.

### 2.2 Tables

| Table | Entry width | MT7530-class | MT7531-class | Source |
|---|---:|---:|---:|---|
| Pattern | 64 bits (VAWD1+VAWD2) | 64 | 256 | RFC field model; utility index limits |
| Mask / pattern-selection | 64 bits (bitmap) | 32 | 128 | RFC command 8/9; utilities |
| Action / rule-control | 64 bits | 32 | 128 | RFC command 10/11; utilities |
| Rate | 64 bits | 32 | 32 | Ralink and MediaTek utilities |
| trTCM | 64 bits | 32 | 32 | Ralink and MediaTek utilities |
| Counter | action index 0-7 | 8 indices | 8 indices | RFC `ACL_CNT_IDX` |

The 64/32/32 and 256/128/128 figures are utility index limits, not measured MT7621 capacities. The
recovered utility payload is 64 bits; a 256-pattern table cannot be selected by one such entry.
Whether MT7531 uses bank/group selection, multiple mask entries per rule, or a utility limitation is
unresolved. Do not generalise the 64-bit payload to a silicon limit.

### 2.3 Command map

| Function | Operation | Source |
|---:|---|---|
| 4/5 | read/write pattern | RFC |
| 8/9 | read/write mask (rule pattern selection) | RFC + utilities |
| 10/11 | read/write action/rule | RFC + utilities |
| 13 | write rate table | Ralink + MediaTek utilities |
| 7 | write trTCM table | Ralink + MediaTek utilities |

### 2.4 Entry formats

**Pattern entry.** `VAWD1 = compare_mask<<16 | compare_pattern`. `VAWD2 = reserved<<20 |
table_enable<<19 | offset_type<<16 | ingress_portmap<<8 | word_offset<<1 | cmp_sel`.

**Mask entry.** A 64-bit bitmap. Bit `i` selects pattern entry `i` for the rule. The Ralink utility
writes `0x1` for one pattern and `0x3` for two; the MediaTek utility writes the same table through
function 9. This is an AND of the selected patterns.

**Action entry.** `VAWD1` carries the RFC action bits: mangle, interrupt, counter, VLAN/port, MAC
swap, PPPoE removal, lock VLAN, egress tag, destination port, port enable, user priority, mirror and
forwarding mode. `VAWD2` is undefined by the RFC; the utilities use it for trTCM colour/drop
precedence.

**Rate/trTCM entries.** Separate 32-entry tables, written at functions 13 and 7. They are not needed
for pure classification, but they matter if an IPv6 policy is metered in hardware.

## 3. Candidate pipeline

```text
packet parser
    -> pattern comparison (16-bit masked word at offset type + word offset, ingress-port bitmap)
    -> per-pattern hit
    -> rule mask (64-bit pattern selection; selected patterns ANDed)
    -> rule hit
    -> action selection (forward / CPU / drop / priority / mirror / counter / VLAN / meter)
    -> forwarding decision
```

What is source-supported:

- the masked 16-bit comparison (`VAWD1` halves);
- the offset type and 2-byte word offset (EtherType at type 0/word 6; IPv4 words at type 2/offsets
  8/9);
- the ingress-port bitmap (`ACL_SP`);
- the pattern-selection mask (one/two patterns);
- drop, CPU/port forward, priority, counter, mirror and VLAN action fields;
- per-port ACL enable.

What remains unknown:

- whether one pattern compares 16 or 32 bits; `CMP_SEL` is unused in the utilities;
- the pattern-hit representation and whether multiple rules can match simultaneously;
- rule precedence, first-match vs combined actions, and the default when no rule matches;
- byte order and mask polarity beyond the utility's network-order IPv4 examples;
- whether offset type 6 is relative to the IPv6 header and how VLAN/extension headers affect it;
- whether the table is TCAM, SRAM-based masked match or another structure;
- counter ownership/readout and meter ownership/accuracy;
- interaction with the FDB, VLAN table, mirroring and the PPE.

## 4. Capability scope matrix

| Capability | Source-defined | Source-implemented | Device-tested elsewhere | MT7621-specific | Physically verified | Unknown |
|---|---|---|---|---|---|---|
| 16-bit masked compare | RFC + utilities | yes | none found | Ralink compile-time path | no | width >16, `CMP_SEL` |
| Pattern table | RFC + utilities | yes | none found | Ralink path | no | MT7621 capacity |
| Mask/selection table | RFC + utilities | yes | none found | Ralink path | no | MT7621 capacity, 256-pattern selection |
| Action table | RFC + utilities | partial | none found | Ralink path | no | precedence, combination |
| IPv6 offset type | RFC | no | none found | no | no | offset base, extension headers |
| Ingress-port map | RFC + utilities | yes | none found | Ralink path | no | port normalization |
| CPU/port/drop action | RFC + utilities | partial | none found | Ralink path | no | action precedence |
| Priority/mirror/counter | RFC; utility partial | partial | none found | Ralink path | no | readout/ownership |
| Rate/trTCM | utilities (not RFC) | yes | none found | Ralink path | no | accuracy, PPE interaction |
| Pattern sharing | structural | not demonstrated across rules | none found | no | no | precedence |
| Rule precedence | no | no | none found | no | no | unknown |
| TCAM vs SRAM | no | no | none found | no | no | unknown |

"Device-tested elsewhere" is deliberately empty: the inspected forum post shows help text, not a
successful command log. No public execution evidence was found.

## 5. What would change the verdict

A recoverable-platform experiment that:

1. reads the actual MT7621 table capacities/fields without disturbing VLAN/FDB state;
2. installs one pattern + mask + action and observes a dedicated counter;
3. varies one word at a time (single-word match, multi-word AND, partial mask, ingress mismatch,
   irrelevant field);
4. demonstrates whether rule precedence is first-match or combined.

Until then, the architecture is **source-scoped, not silicon-verified**. The RFC's unconditional
CPU trap is not evidence of arbitrary IPv6 classification, and the utility index limits are not
evidence of MT7621 capacity.
