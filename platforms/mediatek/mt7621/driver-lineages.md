# MT7621 driver lineage map

**Status:** Phase III source-derived map. No live evidence. The machine-readable feature matrix is
[`silicon-applicability.yaml`](silicon-applicability.yaml).

## 1. Why lineage matters

The same FOE/PPE vocabulary appears in several code families. Treating them as independent evidence
would overstate confidence. This map traces what is actually shared:

1. **MediaTek SDK-derived HNAT** — the inferred ancestor of the 2018 OpenWrt code. The exact SDK
   release is not yet pinned.
2. **OpenWrt/LEDE legacy** — the 2018 `424a9ae1` import and the 2020 `373d4cc3` parent, removed by
   `734a8c46`.
3. **Vendor 4.14.54** — the `kernel_e50` tree, a later variant of the legacy code with UBNT-specific
   accounting and queueing additions.
4. **Upstream mainline** — the separate `mtk_ppe` implementation added in 2021, with V1/V2/V3 entry
   formats.

The 2018 OpenWrt code is not an independent confirmation of the vendor code, and the vendor code is
not an independent confirmation of upstream. Upstream and vendor share field definitions and naming;
their **implementation** behaviour is separate.

## 2. Timeline

| Date | Artifact | What it does |
|---|---|---|
| 2018-03-23 | OpenWrt `424a9ae128bd2045cd4bfd6e3229f2529d150a25` | Adds MT7621-targeted IPv4 hardware NAT (HNAPT/HNAT), a 64-byte entry layout and a 4K table configuration. DT node uses `compatible = "mediatek,mt7623-hnat"`. |
| 2020-08-14 | OpenWrt `734a8c46e7037075d712e3d3844467672d0f91c9` (parent `373d4cc3…`) | Removes the legacy MT7621 Ethernet/offload components after the DSA migration. The parent still contains the 540-line `mtk_offload.c` and the 260-line header. |
| 2021-03-24 | Linux `ba37b7caf1ed2395cc84d8f823ff933975f1f789` | Adds mainline PPE initialization (`mtk_ppe.c`). Later work adds V2/V3 formats and multi-PPE support. |
| 4.14.54 vendor | `kernel_e50` HEAD `3df72f15…` | A later variant of the legacy code: same 64-byte IPv4 core plus UBNT `AC_BASE` accounting, `ag_map`, and QoS scheduler/queue helpers. |

## 3. Lineage diagram

```mermaid
flowchart TD
    SDK["MediaTek SDK HNAT<br/>(inferred ancestor, not pinned)"] --> OW2018["OpenWrt 2018<br/>424a9ae1<br/>IPv4 HNAPT/HNAT, 64B, 4K"]
    OW2018 --> OW2020["OpenWrt 2020 parent<br/>373d4cc3<br/>same header, 540-line offload.c"]
    OW2020 --> REMOVED["OpenWrt 734a8c46<br/>legacy removal (DSA)"]
    SDK --> VENDOR["vendor kernel_e50 4.14.54<br/>2018 header + UBNT accounting/QoS<br/>64B/4K, QoS gate MT7623"]
    UPSTREAM414["Linux v4.14.54<br/>FE/DMA only"] --> UPSTREAMPPE["Linux 2021 ba37b7c<br/>mtk_ppe introduced"]
    UPSTREAMPPE --> V1["V1 80B<br/>MT7621/MT7623; MT7622 offload_version 2, V1 size"]
    UPSTREAMPPE --> V2["V2 96B<br/>MT7981/MT7986"]
    UPSTREAMPPE --> V3["V3 128B<br/>MT7988"]
```

The SDK-to-2018 arrow is **inferred** from the compatible string, register vocabulary and the
`mtk_offload` naming. It is not yet proven by a pinned SDK release.

## 4. Capability presence by lineage

`Y` = implementation present in the inspected source; `N` = absent; `name` = a debugfs/string name
exists but no implementation; `gate` = present but compile-time or runtime gated; `?` = not
established.

| Capability | OpenWrt 2018 | OpenWrt 2020 parent | Vendor `kernel_e50` | Upstream v4.14.54 | Upstream v5.15+ |
|---|---|---|---|---|---|
| IPv4 HNAPT/HNAT | Y | Y | Y | N | Y |
| IPv6 3T/5T/6RD | name | name | name | N | Y |
| IPv4 DS-Lite | name | name | name | N | Y |
| Bridge flow entry | N | N | N | N | Y (software-only bridge entry; later removed) |
| QoS queue selection | gate | gate | gate | N | Y (IB2 QID/queue API; generation-dependent) |
| Per-flow accounting/MIB | N | N | Y (UBNT `AC_BASE` timer) | N | MT7622/MT7629 `.has_accounting`; not MT7621 |
| Static/bind/unbind FOE states | Y | Y | Y | N | Y |
| FOE cache control | Y (`CAH_CTRL`) | Y | Y | N | Y (`CACHE_CTL`) |
| CPU exception reasons | Y | Y | Y | partial | Y |
| Boundary-entry reservation | ? | ? | ? | N | Y (`CONFIG_SOC_MT7621` skip list) |
| 4K table configuration | Y | Y | Y | N | 16,384 driver constant |
| 64-byte entry configuration | Y | Y | Y | N | V1 80-byte format |

### 4.1 Canonical generation map

The following table is authoritative for this repository. It is sourced from the pinned upstream
`mtk_eth_soc.c` and distinguishes `offload_version` from the entry format.

| SoC | offload_version | entry format | ppe_num | has_accounting |
|---|---:|---|---:|---|
| MT7621 | 1 | V1 80 B | 1 | no |
| MT7623 | 1 | V1 80 B | 1 | no |
| MT7622 | 2 | V1 80 B | 1 | yes |
| MT7629 | no PPE init observed | n/a | n/a | yes |
| MT7981 | 2 | V2 96 B | 2 | yes |
| MT7986 | 2 | V2 96 B | 2 | yes |
| MT7988 | 2 (`version` 3) | V3 128 B | 3 | yes |

`offload_version` is not the entry size: MT7622 has `offload_version 2` but a V1 80-byte entry.

## 5. The QoS gate

Both the 2018 OpenWrt Kconfig and the vendor `kernel_e50` Kconfig contain:

```
config NET_MEDIATEK_HW_QOS
    def_bool NET_MEDIATEK_SOC
    depends on NET_MEDIATEK_MT7623
```

while the offload path is enabled for MT7621:

```
config NET_MEDIATEK_OFFLOAD
    def_bool NET_MEDIATEK_SOC
    depends on !RA_NAT_HW && NET_MEDIATEK_MT7621
```

This is the central cross-generation discrepancy. It does **not** establish that MT7621 lacks the
queueing hardware. Competing explanations include a genuine silicon limitation, a missing MT7621
queueing implementation, a different queueing architecture, an incomplete port, a known defect, or a
vendor policy. The code also contains `qid`/`fqos` fields and a QDMA queue/scheduler helper under the
same symbol. The matrix marks the capability `potentially_dormant`/`applicability_uncertain`, not
supported or refuted.

## 6. Independence assessment

- **OpenWrt 2018 vs 2020 parent:** same lineage. The header is byte-identical (`29315bc1…`), and the
  later `.c` is a 540-line descendant of the 526-line 2018 file.
- **OpenWrt/vendor vs `kernel_e50`:** same lineage. The vendor header differs from the 2018 header
  by added UBNT lines (`AC_BASE`, `gsw_mt7620.h`, `RegRead` macros) with **no removed lines**; the
  core `mtk_foe_*` structures and register offsets are unchanged. The vendor `.c` adds accounting,
  `ag_map` and QoS helpers.
- **Vendor/OpenWrt vs upstream `mtk_ppe`:** separate implementation. Upstream shares field names,
  state names and the general FOE concept, but not the code. It is evidence about a possible hardware
  representation, not about vendor behaviour.
- **SDK:** inferred ancestor. Do not use it as independent confirmation.

## 7. What this establishes

- The legacy IPv4 hardware-NAT path existed and was explicitly built for MT7621.
- The legacy QoS path was compile-time gated on MT7623 in both OpenWrt and the vendor-compatible
  tree.
- The vendor tree contains UBNT-specific accounting and QoS code not present in the 2018 import.
- The mainline PPE driver is a later, separate implementation; its MT7621 data declaration does not
  prove that the legacy vendor path and the mainline path exercise the same silicon features.

## 8. What this does not establish

- That EdgeOS 3.0.1 runs the vendor tree or enables the offload path.
- That the MT7621 FOE table is 4K or 16K entries, or that an entry is 64 or 80 bytes.
- That MT7621 supports IPv6 3T/5T/6RD, DS-Lite, 6RD, QoS, accounting or cache control.
- That a field defined in a shared header is usable on MT7621.
- That any candidate is safe to program on the production ER-X.
