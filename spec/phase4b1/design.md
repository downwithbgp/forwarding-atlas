# Phase IV-B.1 design — ACL evidence recovery and IPv6 hardware classification

**Status:** Offline design only. No hardware backend.
**Base:** Phase IV-B `8bdbfec`.

## 1. Evidence model

Every ACL claim carries one of the project evidence labels and one of the following claim scopes:

| Scope | Meaning |
|---|---|
| `source-defined` | A field, command or enum appears in a pinned source, but no implementation exercises it. |
| `source-implemented` | An inspected utility or driver exercises the field/command, but not on the owner's device. |
| `device-tested-elsewhere` | A public source reports execution on another device; not reproduced here. |
| `mt7621-specific` | The source path is compiled for or bound to MT7621; this is applicability, not physical proof. |
| `physically-verified` | An authorised experiment observed the behaviour on the owner's device. None in this increment. |
| `unknown` | The source is silent, contradictory or ambiguous. |

An RFC macro, a utility command name or a table index is not a silicon capability. A capacity from
the MT7531 utility is not an MT7621 capacity.

## 2. Source pinning

Pinned sources:

- DENG Qingfang, `[RFC net-next 2/2] net: dsa: mt7530: trap packets from standalone ports to the
  CPU`, 2021-07-28, primary LKML archive and Openwall alternative.
- Vladimir Oltean, follow-up, 2021-07-30, quoting the author's cleaner port-matrix/FID solution.
- DENG Qingfang, `[RFC net-next v2 0/4] mt7530 software fallback bridging fix`, 2021-07-31/08-01.
- Ralink/OpenWrt `switch_gsw.c`, GPL-2.0 repository, MT7620/MT7621 compile-time path.
- MediaTek public GPL feed `switch_753x.c`, `switch_fun.c`, `switch_extend.h`, MT7530/MT7531 table
  commands and capacities.
- The Banana Pi forum post only as a lead to the utility help text; the utility source is primary.

Each source records URL, access date, SHA-256 of the retrieved artifact, revision/commit where
available, licence and what it establishes/does not establish.

## 3. Candidate ACL architecture

The recovered RFC and the two utility lineages agree on a table-access block:

```
VTCR (0x90): busy | function (bits 15:12) | index (bits 11:0)
VAWD1 (0x94), VAWD2 (0x98): 64-bit table-entry payload
PCR(port) (0x2004 + port*0x100): PORT_ACL_EN bit 10
```

Command functions:

| Function | Operation | Source |
|---:|---|---|
| 4/5 | read/write ACL pattern | RFC |
| 8/9 | read/write ACL mask (rule pattern-selection bitmap) | RFC + utilities |
| 10/11 | read/write ACL action/rule | RFC + utilities |
| 13 | write rate-control table | Ralink + MediaTek utilities |
| 7 | write trTCM table | Ralink + MediaTek utilities |

Candidate entry model:

- **Pattern entry (64 bits).** VAWD1 = compare mask<<16 | compare pattern. VAWD2 = table-enable bit
  19, offset type bits 18:16, ingress-port bitmap bits 15:8, word offset bits 7:1, compare-select
  bit 0.
- **Mask entry (64 bits).** A bitmap selecting which pattern entries participate in one rule. The
  Ralink utility selects patterns 0/1 with `0x3`; a single pattern uses `0x1`.
- **Action entry (64 bits).** VAWD1 carries the RFC action bits (forward/drop/port/priority/
  counter/mirror/VLAN/mangle). VAWD2 carries meter/drop-precedence fields exercised by the trTCM
  utility.
- **Rate and trTCM entries (64 bits).** Separate 32-entry tables; not required for pure
  classification.

The candidate pipeline is:

```
parser -> 16-bit masked pattern comparisons -> per-pattern hits
       -> rule mask (AND of selected patterns) -> rule hit
       -> action selection -> forward / CPU / drop / priority / mirror / counter
```

Rule precedence, simultaneous-rule combination and default behaviour remain unknown.

The RFC demonstrates a proposed **unconditional CPU-redirection** rule: the zero mask/selection
entry is presented as matching all packets, and the action forwards them to the CPU port. It does
**not** demonstrate a zero compare mask or arbitrary IPv6 classification, a merged upstream
implementation, a physical TCAM or a verified comparator width. Those distinctions are preserved in
every claim.

## 4. MT7621 applicability

- The current upstream DSA driver binds `mediatek,mt7621` to `mt753x_table[ID_MT7621]` in
  `drivers/net/dsa/mt7530-mdio.c`; `drivers/net/dsa/mt7530.c` contains MT7621-specific branches.
- The RFC touches both `mt7530_setup` and `mt7531_setup` and calls the ACL setup for all `mt753x`
  variants; that is the author's applicability assumption, not a hardware proof.
- The Ralink utility is compiled for `CONFIG_RALINK_MT7620 || CONFIG_RALINK_MT7621` and uses the
  same VTCR/VAWD commands. This is the strongest source-level MT7621 applicability evidence.
- The MediaTek utility's 64/32/32 vs 256/128/128 capacities are MT7530/MT7531-class; the MT7621
  capacity remains unknown. The provisional model uses 64/32/32, configurable.

## 5. IPv6 grammar

For an untagged IPv6 frame, offset type `MT7530_ACL_IPV6_HEADER` anchors at the fixed header:

| Field | Bytes | 16-bit words | Candidate mask |
|---|---:|---:|---|
| version/traffic class/flow label | 0-3 | 0-1 | field-specific |
| payload length | 4-5 | 2 | 0xffff |
| next header / hop limit | 6-7 | 3 | 0xff00 / 0x00ff |
| source address | 8-23 | 4-11 | prefix-dependent |
| destination address | 24-39 | 12-19 | prefix-dependent |

A /64 prefix costs four pattern entries at full-word masks **under the working model of one 16-bit
comparison word per pattern entry**. This is a model assumption, not a hardware fact: the RFC's
`CMP_SEL` bit and any wider comparison mode are unresolved, and the actual comparator width must be
measured. A /128 costs eight full-word comparisons under the same model. A prefix length not
divisible by 16 uses a partial mask on the boundary word. Each pattern also carries an ingress-port
bitmap and offset type, so patterns can be shared only when those fields agree.

VLAN tags, extension headers, fragments and encapsulation can move the fields of interest. The
capability matrix records those cases as source-supported, hypothetical, unsupported or unresolved;
no recursive parser is assumed.

## 6. Offline model and policy compiler

`tools/acl_codec.py` implements pure encode/decode functions for the source-confirmed fields and
preserves reserved bits. `tools/acl_policy.py` implements a transparent cost model:

- configurable pattern/rule/action capacities and 64-bit pattern-selection bitmap;
- independent pattern allocation;
- deduplicated/shared patterns;
- shared EtherType and next-header guards;
- word-aligned service/tenant identifiers;
- conditional hierarchical factoring, labelled hypothetical because rule-precedence semantics are
  unknown.

Every compiled rule carries an evidence label. No function performs I/O or hardware access.

## 7. ACL/PPE composition

The switch ACL and the SoC PPE are separate blocks. ACL can drop, trap to CPU, redirect to a switch
port, set priority, mirror or count before the FDB lookup (RFC claim). The PPE consumes frames that
reach the SoC through the CPU/GMAC path and uses its own FOE table. The design therefore treats
ACL→PPE composition as indirect: ACL may select what reaches the CPU or which switch port a frame
uses, but there is no evidence that ACL metadata is preserved into the PPE parser or that ACL can
program PPE state.

The composition matrix must cover ACL-before-FDB, CPU-facing and SoC-facing Ethernet paths, packet
steering, VLAN and priority metadata, packet tags, PPE parser input, egress switch processing,
mirroring of accelerated traffic and exception handling. It must answer whether switch
classification can select PPE-eligible packets, preserve service classes through PPE, apply
hardware service differentiation to PPE-forwarded packets, observe hardware-forwarded traffic, or
support IPv6 policy steering without per-packet CPU execution. A physical packet path is kept
distinct from a logical hardware destination; arbitrary internal recirculation is not assumed.

## 8. FOE boundary reservation

`mtk_ppe_init_foe_table()` marks `12, 25, 38, 51, 76, 89, 102` per 128 entries static for MT7621.
With 80-byte entries and a 1 KiB-aligned table, entry 115 (9,200–9,279) also crosses 9,216. The
investigation pins the introducing commit, the exact stride, table-base alignment, DMA fetch
granularity, physical layout and any subsequent modifications; it tests whether entry 115 is
reachable through the even-bucket/odd-fallback hash path. The offline arithmetic test enumerates all
crossings and records the discrepancy. The design does not assert a bug; it prepares a maintainer
question and keeps the reserved-set uncertainty explicit.

## 9. Safety

No live action. Any future experiment requires the established gate (D2 recovery cleared, H7-P free,
fresh baseline, owner authorisation, isolated topology, recoverable platform for R3, exact rollback).
Indirect ACL table reads are treated as write-risk operations because they use the shared VTCR
command/selector register.
