# MT7621 driver and documentation discrepancy analysis

**Status:** Phase III source-derived analysis. No live evidence, no EdgeOS binary analysis. The
ranked candidates are in [`../../../research/silicon-discovery/capability-ledger.yaml`](../../../research/silicon-discovery/capability-ledger.yaml).

## 1. Method

A discrepancy is a difference between two attributable sources, or between a defined field and its
actual use. Each entry records:

- the claim or observation;
- the evidence for and against;
- competing explanations;
- a class from the owner assignment (A known dormant, B potentially undocumented, C emergent,
  D alternative programming model, E false lead);
- the next discriminating action.

A discrepancy is not a capability. It is a lead. The default explanation is "different silicon
generation, dead code, vendor board code, or unresolved source", not "hidden feature".

## 2. Discrepancy register

| ID | Discrepancy | Class | Strongest competing explanation | Next action |
|---|---|---|---|---|
| D-01 | MT7621 IPv4 offload is enabled, but hardware QoS is gated on MT7623 in both 2018 OpenWrt and vendor Kconfig. | B | Genuine MT7621 queueing limit, missing port, different queueing architecture, incomplete port, defect, or policy. | Pin MT7623 QoS source; compare QDMA registers; design a single-variable experiment. |
| D-02 | The local vendor offload path rejects `AF_INET6`, while its debugfs names and upstream V1 define IPv6 3T/5T/6RD types. | A/B | The vendor path is incomplete; MT7621 lacks the IPv6 parser; upstream V1 is for MT7623/MT7622. | Compare IPv6 layouts and MT7621 flow-config capabilities; future flow test. |
| D-03 | Local vendor config: 4K entries/64 B. Upstream MT7621: 16,384 driver constant/V1 80 B. SDK lineage: 8K default, 1K–16K accepted. | B/E | Different driver generations; different table-size fields; one source is not an MT7621 measurement. | Treat actual size as UNKNOWN; design a capacity experiment; never hard-code. |
| D-04 | IB1 bit 20–21 is 2-bit `vpm` in the RALINK build, but `vlan_tag`/`packet_sample` in upstream V1. | E | Compile-time layout difference, not silicon. | Codec requires a format; no shared decoder. |
| D-05 | IB2 bits 9–11 are `pcpl`/`mlen`/`alen` in vendor, but `mib_cnt`/`rx_idx` in upstream. | B/E | Different generation/feature set. | Keep field names format-specific; do not infer behavior. |
| D-06 | Keepalive and bind-age field widths differ: vendor single bits / 31:16 ranges vs upstream 8-bit times / 30:16 ranges. | E | Different generation or register revision. | Record both; no shared semantics. |
| D-07 | Vendor hash uses a 0x7ff mask and `hash *= 2`; upstream uses `hash_offset` and a 14-bit mask. | B | Different driver/generation; vendor hash may be MT7621-specific. | Offline hash comparison; future collision experiment. |
| D-08 | Vendor UBNT `AC_BASE` accounting timer exists; upstream does not enable `.has_accounting` for MT7621. | A/B | AC_BASE is a board/CPLD agent, not PPE MIB; vendor accounting is ER-X-specific. | Inspect AC_BASE register context; no unsupported reads. |
| D-09 | The 2018 MT7621 DT node uses `compatible = "mediatek,mt7623-hnat"`. | B/E | SDK-derived naming; MT7621 may share the HNAT block; or the compatible is simply reused. | Trace the SDK/HNAT lineage; compare register maps. |
| D-10 | Vendor `mtk_ppe_scheduler` computes a masked `reg` but writes `val`, potentially clobbering the other scheduler half. | E | A source bug in vendor QTX code; not a silicon feature. | Do not build on the helper; verify before any queue experiment. |
| D-11 | Upstream reserves boundary entries 12/25/38/51/76/89/102 per 128-entry block; vendor code does not show the skip list. | B | A silicon requirement, a driver workaround, or an upstream-only fix. | Model reserved slots; future table-layout experiment. |
| D-12 | Upstream MT7621 declares one PPE; later SoCs declare two or three. | E | Generation difference. | Do not pursue multi-PPE on MT7621. |
| D-13 | Vendor/legacy static entry bit exists; upstream uses static for boundary slots, not a general persistent-entry policy. | B | Static is a table-management flag, not a persistent-forwarding mode. | Design a lifecycle experiment before claiming persistence. |
| D-14 | OpenWrt removed the legacy offload code after DSA migration; the vendor tree still contains a descendant. | E | Maintenance/architecture change, not a silicon change. | Preserve as a false lead for "removal means unsupported". |
| D-15 | MT7621 marketing advertises HQoS; the inspected code gates QoS on MT7623. | B | Marketing term vs implementation; queue selection may be a subset. | Separate queue selection, shaping, policing, metering; test only in an authorized campaign. |
| D-16 | No EdgeOS 3.0.1 firmware/binary was available locally; all EdgeOS exposure claims are unknown. | E | Evidence gap, not a capability. | Offline acquisition if lawful; live R0 only after coexistence gate. |
| D-17 | The vendor QDMA/QTX code is present in a 4.14.54 tree that targets MT7621, but the Kconfig gate excludes MT7621. | B | The code may be shared with MT7623; it may be dead on MT7621. | Pin the MT7623 build and compare register maps. |

## 3. Detailed discrepancies

### D-01 — The QoS gate

2018 OpenWrt Kconfig:

```
config NET_MEDIATEK_OFFLOAD
    def_bool NET_MEDIATEK_SOC
    depends on NET_MEDIATEK_MT7621

config NET_MEDIATEK_HW_QOS
    def_bool NET_MEDIATEK_SOC
    depends on NET_MEDIATEK_MT7623
```

The vendor `kernel_e50` Kconfig keeps the same MT7623 dependency while changing the offload gate to
`!RA_NAT_HW && NET_MEDIATEK_MT7621`. The 2018 and vendor code both set `iblk2.qid`/`fqos` under
`CONFIG_NET_MEDIATEK_HW_QOS`, and the vendor code contains a QTX/QDMA scheduler/queue helper under
the same symbol.

**Competing explanations:** (1) MT7621 lacks the queue hardware; (2) the queue hardware exists but
was never ported; (3) MT7621 uses a different queueing architecture (switch/PSE rather than QDMA);
(4) the port is incomplete; (5) a known erratum; (6) vendor policy. The sources do not decide.

**What would discriminate:** a register-map comparison between MT7623 and MT7621 QDMA/QTX, plus a
single-variable queue-selection experiment on an expendable/recoverable device. Neither is executed
here.

### D-02 — IPv4-only vendor path vs IPv6 names

The local vendor `mtk_flow_offload` rejects `AF_INET6`; the local `struct mtk_foe_entry` has no IPv6
layout. The vendor debugfs table names `IPV6_1T_ROUTE`, `IPV6_3T_ROUTE`, `IPV6_5T_ROUTE` and
`IPV6_6RD`. Upstream V1 defines types 4, 5 and 7 and an IPv6 tuple/hash. The upstream `mt7621_data`
declares `offload_version 1`, the same V1 format as MT7623.

**Competing explanations:** the vendor path is an incomplete port; MT7621 lacks the IPv6 parser;
upstream V1 support is for MT7623/MT7622 despite the shared declaration; EdgeOS uses a different
vendor path. The existence of names is not an implementation.

### D-03 — Table and entry size

The local vendor code configures 0x1000 entries and 64-byte entries. Upstream MT7621 sets
`MTK_FOE_ENTRY_V1_SIZE` (80) and uses a 16,384-entry driver constant. The SDK-derived lineage reports
an 8K default and accepts 1K–16K. These are three different source configurations; none is a silicon
measurement.

**Consequence:** the codec/atlas must take an explicit format and must not hard-code a table size.
A future capacity experiment must be designed around the actual EdgeOS configuration, not the
upstream constant.

### D-04/D-05/D-06 — Format-level field conflicts

The vendor and upstream V1 layouts share many bit positions but rename or repurpose others:

- RALINK `vpm` is 2 bits at 20–21; upstream uses `vlan_tag` (20) and `packet_sample` (21).
- Vendor `pcpl`/`mlen`/`alen` at 9–11; upstream uses `mib_cnt` (10) and `rx_idx` (17–18).
- Vendor keepalive uses single bits 0/16/24; upstream uses 8-bit time fields.
- Vendor bind-age ranges are 31:16/15:0; upstream uses 30:16/14:0.

These are format/decoder conflicts. They are **not** evidence of a silicon capability. The codec
requires the format and never infers one from a field value.

### D-07 — Hash and collision

Vendor `mtk_flow_hash_v4` masks to 0x7ff and multiplies by 2, then checks `hash` and `hash+1`. This
suggests 2048 two-slot buckets for a 4K table. It also swaps the source/destination variables
(`src = dst_v4`, `dst = src_v4`) before hashing; whether that is intentional or a bug is not
established. Upstream uses a different combiner, `hash_offset`, and a 14-bit mask.

**Competing explanations:** different driver/generation, a vendor-specific hash, or a source defect.
A future collision experiment would need to control the tuple set and observe FOE occupancy/hits.

### D-08 — Accounting

The vendor UBNT code has an `AC_BASE` timer and a 6×7 `ag_map`, and sets `port_ag` from it. The
comment says `AC_BASE` is explicitly not the MTK SDK value. Upstream MT7621 does not set
`.has_accounting`; MT7622/MT7629 do. The PPE MIB block exists in the register atlas, but its
availability on MT7621 is not established.

**Competing explanations:** `AC_BASE` is a board/CPLD agent; it is an ER-X-specific accounting block;
it is the PPE MIB under a different base; it is dead vendor code. The source does not decide.

### D-09 — The `mt7623-hnat` compatible string

The 2018 MT7621 DT node is `compatible = "mediatek,mt7623-hnat"`. This is a cross-generation naming
clue, not proof that MT7621 and MT7623 share the same HNAT block. The 2018 code is SDK-derived; the
compatible string may simply be reused.

### D-10 — QTX scheduler write

The vendor `mtk_ppe_scheduler` computes `reg` with a masked shift but writes `val`:

```
reg &= ~(0xffff << shift);
reg |= val << shift;
mtk_w32(eth, val, QDMA_TX_SCH_TX);
```

The write uses `val`, not `reg`. This can clobber the other half of the register. It is an
implementation observation, not a silicon capability. Any future queue experiment must not rely on
this helper without verification.

### D-11 — Boundary entries

Upstream `mtk_ppe_init_foe_table` marks entries `12, 25, 38, 51, 76, 89, 102` in every 128-entry
block static for MT7621, to avoid entries crossing a 1024-byte boundary. The vendor code does not
show the same list. Whether the reservation is a silicon requirement, a driver workaround, or an
upstream-only fix is unknown.

## 4. False leads

| ID | Claim | Why it is a false lead | Residual uncertainty |
|---|---|---|---|
| F-01 | MT7621 has multiple PPE instances. | Upstream `mt7621_data` declares `ppe_num = 1`; later SoCs have 2/3. | None material. |
| F-02 | The FOE supports arbitrary wildcard/prefix/ternary matching. | No inspected source implements it; the table is an exact-match flow cache. | A hidden mask mode is not established. |
| F-03 | The PPE fully offloads VXLAN/SRv6/GRE. | No inspected source implements these; only DS-Lite/6RD names exist. | Ordinary IPv6 transit is not endpoint offload. |
| F-04 | MT7623 QoS code proves MT7621 QoS. | The gate explicitly excludes MT7621; shared code is not shared silicon. | MT7621 may still have a different queue block. |
| F-05 | MT7621 has a 16K-entry FOE table. | 16,384 is an upstream driver constant; vendor config uses 4K; SDK reports 8K. | Actual capacity is unknown. |
| F-06 | 64 B vs 80 B is a silicon discrepancy. | 64 B is the IPv4 variant; 80 B is the V1 union; both can coexist. | Actual hardware entry size is unknown. |
| F-07 | The vendor IPv4-only path proves the silicon lacks IPv6. | It proves the vendor implementation is incomplete, not the silicon. | IPv6 hardware support is unknown. |
| F-08 | The PPE is a general match-action engine. | The evidence supports a fixed-function flow table, not arbitrary match-action. | A constrained composition is a hypothesis, not a fact. |

## 5. What would change the conclusions

- A pinned MT7623/MT7621 register-map comparison showing QDMA/QTX present or absent.
- A lawful EdgeOS 3.0.1 binary/source inventory showing which offload path is enabled.
- A safe physical observation of FOE state/exception reasons (R0/R1) under a verified window.
- A capacity/entry-size experiment with controlled table occupancy.
- A VLAN/PPPoE/IPv6 packet-semantic experiment with positive and negative controls.

Until then, the candidates remain leads, not capabilities.
