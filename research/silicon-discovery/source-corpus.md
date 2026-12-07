# Phase III source corpus

**Status:** Pinned index of the sources inspected for Phase III. This is an index, not a copy of
third-party repositories. Every claim in the atlas cites one of these entries.

## 1. Rules

- A source is pinned by repository or bundle identity, commit/tag, file path and SHA-256.
- Upstream, vendor and OpenWrt lineages are recorded separately. Shared ancestry is traced; repeated
  code is not counted as independent confirmation.
- A source establishes only what its own text contains. A vendor GPL bundle does not establish the
  runtime EdgeOS configuration. An upstream driver does not establish vendor behaviour.
- No proprietary firmware, vendor binary or decompiled code is committed. Only hashes, paths and
  short attributed quotations are recorded.
- Absolute host paths are deliberately omitted.

The machine-readable index is [`source-corpus.yaml`](source-corpus.yaml).

## 2. Repository-local pins

| Artifact | Identity | Role |
|---|---|---|
| `forwarding-atlas` accepted baseline | `e137f25e14f0a322b32652960ba72b89420f58e9` (`main`) | Phase III base |
| `phase3/mt7621-silicon-discovery` | branch created from `e137f25` | This work |
| Phase II-C head | `69386b431fe444bc7bb065b722eda7869962bb55` | Preserved closure record, not merged |
| Phase II-C PR | <https://github.com/downwithbgp/forwarding-atlas/pull/2> | Owner review gate |

## 3. Upstream Linux

### 3.1 Local tree

`linux-net-next` is a shallow tree at Linux 7.4.0-rc5, commit
`d5cf954cebe4f175dfd834e1dc471a3aa203ec7d`. It contains the modern MediaTek driver. SHA-256 values
for the inspected files are in the YAML index.

### 3.2 Fetched tags

Files were fetched from `raw.githubusercontent.com` on 2026-12-07. The hashes in the YAML index are
of the fetched bytes.

| Tag | `mtk_ppe.c` | Role |
|---|---|---|
| `v4.14.54` (gregkh/linux) | absent | Stable tree at the vendor-reported kernel generation; FE/DMA only |
| `v5.4` | absent | No mainline PPE driver |
| `v5.10` | absent | No mainline PPE driver |
| `v5.15` | present | First inspected tag with the mainline PPE driver |
| `v6.1` | present | Mainline PPE driver |
| `v6.6` | present | Mainline PPE driver |
| `v6.12` | present | Mainline PPE driver; the Phase I inventory pin |

The first commit in the `mtk_ppe.c` path history is
`ba37b7caf1ed2395cc84d8f823ff933975f1f789` (2021-03-24, "net: ethernet: mtk_eth_soc: add support
for initializing the PPE"). This establishes that the mainline PPE driver is a later addition and is
not the 4.14.54 vendor code. It does **not** establish MT7621 silicon capability.

The upstream `mt7621_data` in `mtk_eth_soc.c` declares `offload_version = 1`, `ppe_num = 1`,
`hash_offset = 2`, `foe_entry_size = MTK_FOE_ENTRY_V1_SIZE` (80 bytes) and no `.has_accounting`.
This is a driver declaration, not a hardware measurement.

## 4. Vendor-compatible 4.14.54 source

### 4.1 `kernel_e50`

`kernel_e50` is a clone of `https://github.com/Lochnair/kernel_e50.git`, branch
`v2.0.9-hotfix.2/master`, HEAD `3df72f1526676aa5d9b4013048ed06a7dac2accb`. It is Linux 4.14.54 with
vendor MediaTek Ethernet and offload code that upstream 4.14.54 does not contain.

Inspected files and their role:

| File | Role |
|---|---|
| `drivers/net/ethernet/mediatek/mtk_offload.c` | Vendor HNAT/PPE start/stop, IPv4 HNAPT/HNAT flow insertion, UBNT accounting timer |
| `drivers/net/ethernet/mediatek/mtk_offload.h` | Vendor PPE register offsets, 64-byte IPv4 FOE layout, CPU reasons |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.c` | FE/DMA and PPE probe integration |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.h` | FE/PPE register and feature definitions |
| `drivers/net/ethernet/mediatek/soc_mt7621.c` | MT7621 SoC data, register table, DMA and checksum flags |
| `drivers/net/ethernet/mediatek/gsw_mt7621.c` | MT7621 switch glue |
| `drivers/net/ethernet/mediatek/mtk_debugfs.c` | FOE debugfs and packet-type table |
| `drivers/net/ethernet/mediatek/mt7530.c`, `mt7530.h` | Switch driver |

**What this establishes:** a 4.14.54-compatible vendor source lineage exists with `mtk_offload.c/h`,
and its complete source text can be inspected offline. It uses `CONFIG_NET_MEDIATEK_HW_QOS` gates
and a 4K/64-byte local table configuration.

**What it does not establish:** that EdgeOS 3.0.1 runs this exact tree, this configuration, or these
table sizes. The bundle is source provenance, not runtime evidence.

### 4.2 Vendor GPL bundles

| Bundle | SHA-256 |
|---|---|
| `GPL.mtk.v3.0.0-rc.9.5753457.tar.bz2` | `4f2ba6fd6b8655582e9090bbc1da96c656cd46841992376811a014970b149fb9` |
| `source/kernel_5753457-g001c7c22e530.tgz` | `5c190663fadd93b54fa3322f64d2cc5f1b83f3282f162474ace5c7c11e8b80a7` |

The archive is not vendored into Forwarding Atlas. The hashes identify the artifact; the extracted
source is used only for offline comparison.

## 5. OpenWrt/LEDE

### 5.1 OpenWrt v23.05.5

Tag `v23.05.5`, commit `6ed7fa1939443542f729f531bd6b7729e12bcc10`. The ER-X device-tree files are
pinned in the YAML index. They establish the OpenWrt board model and DSA topology; they do not
establish EdgeOS's device tree or configuration.

### 5.2 2018 MT7621 hardware NAT — `424a9ae1`

Commit `424a9ae128bd2045cd4bfd6e3229f2529d150a25` (2018-03-23, John Crispin / Felix Fietkau),
"ramips: implement hardware NAT offload for MT7621". Primary message:
<https://lists.infradead.org/pipermail/lede-commits/2018-April/006569.html>.

The commit adds `target/linux/ramips/files-4.14/drivers/net/ethernet/mtk/` with
`mtk_offload.c` (526 lines), `mtk_offload.h` (260 lines), `mtk_debugfs.c` and Kconfig/Makefile
changes, and modifies `mtk_eth_soc.c/h` and `mt7621.dtsi`. Key facts:

- The DT node added for MT7621 is `compatible = "mediatek,mt7623-hnat"`, not an MT7621-specific
  compatible string. This is a cross-generation naming/selection clue, not proof of shared silicon.
- `NET_MEDIATEK_OFFLOAD` is `def_bool NET_MEDIATEK_SOC` and `depends on NET_MEDIATEK_MT7621`.
- `NET_MEDIATEK_HW_QOS` is `def_bool NET_MEDIATEK_SOC` and `depends on NET_MEDIATEK_MT7623`.
- The offload entry is a 64-byte IPv4 HNAPT/HNAT layout; `MTK_PPE_ENTRY_CNT` is `0x1000` and the
  table-size field is set to `MTK_PPE_TB_CFG_TBL_SZ_4K`.
- `mtk_offload.c` uses `CONFIG_NET_MEDIATEK_HW_QOS` to set `iblk2.qid = 1` and `iblk2.fqos = 1`;
  without the symbol it leaves `fqos = 0`.
- The code path handles IPv4 HNAPT/HNAT and rejects other L3 protocols; the debugfs table contains
  IPv6/DS-Lite names but the implementation does not provide IPv6 entry layouts.

### 5.3 2020 legacy removal — `734a8c46`

Commit `734a8c46e7037075d712e3d3844467672d0f91c9` (2020-08-14, Adrian Schmutzler), "ramips: remove
legacy ethernet driver components for mt7621". Primary message:
<https://lists.infradead.org/pipermail/lede-commits/2020-August/007612.html>.

The commit deletes `mtk_offload.c` (540 lines), `mtk_offload.h` (260 lines), `mtk_debugfs.c` (115
lines), `soc_mt7621.c` (187 lines) and `gsw_mt7621.c` (275 lines), and removes the MT7621 Kconfig
entries. The parent is `373d4cc3605196c93cee18cfcfbd70f80c87cf8c`; the parent's Kconfig still gates
`NET_RALINK_HW_QOS` on `NET_RALINK_MT7623`. The parent's `mtk_offload.h` is byte-identical to the
2018 header (`29315bc1…`), so the 2018 FOE layout survived unchanged until removal.

The removal message states that the MT7621 subtarget had switched to DSA and that the local Ethernet
driver was unused. This establishes why the code left OpenWrt; it does **not** establish that the
silicon capability is absent.

## 6. Additional lineages and gaps

- **MediaTek SDK-derived HNAT**: the 2018 OpenWrt patch is an SDK-derived port (its DT compatible
  string and register/entry vocabulary match the vendor lineage). The exact SDK release and licence
  are not yet pinned; a lawful public copy must be identified before use.
- **Padavan and other router firmware**: not yet inspected. Candidate for a later corpus extension.
- **Vendor EdgeOS binaries**: no EdgeOS 3.0.1 firmware image or `vmlinux` was located in the local
  workspace. Offline binary-derived claims are therefore not made in this session. The local
  `kernel_e50` source and vendor bundles are source-derived, not binary-derived.
- **Live device**: deferred under the coexistence assessment; no live evidence is included.

These gaps are recorded rather than filled by assumption.

## 7. Phase IV-A IPv6 sources

Phase IV-A adds the following pinned sources. They are indexed in the YAML companion and summarised
in `research/ipv6-native/evidence.md`:

- **Linux v5.19** (`3d7cb6b0…`, tag object `2c1ad8d2…`) and commit `817b2fdf…` — the first release
  and merged commit containing IPv6 flow offload. The V1 IPv6 struct/offset, hash, flow-config and
  two-stage commit path are pinned there.
- **OpenWrt `e3166643…`** — the February 2022 master commit adding the 5.10 IPv6 routing-only patch.
- **OpenWrt 22.03 patch `701-05-…`** (SHA-256 `1df88ae7…`) and **23.05 patch `702-v5.19-05-…`**
  (SHA-256 `7f6732e7…`) — the patch is present in both branches; it is absent from 21.02.
- **linux-mediatek `2022-April/038380`** — the upstream review form of the same 28-line change.
- **OpenWrt issue #6999** — an unverified 2018 reporter claim, closed as a duplicate of FS#1763.
- **OpenWrt issue #10572** — a 2022 software crash in `nf_flow_offload_ipv6_hook`, not a PPE or
  hardware-erratum finding.
- **EdgeOS 3.0.1 firmware attempt** — the official URL returned an HTML document, not a firmware
  archive; no firmware artifact or identity is claimed.

These additions do not change the Phase III rule that a source definition is never a silicon fact.
They make the six claim scopes auditable: silicon, upstream-generic, upstream-MT7621, historical
EdgeOS, EdgeOS 3.0.1 and owner device.

## 8. Licensing and provenance

- Linux and OpenWrt source is GPL-2.0-only. It is cited and compared, not copied into the
  Apache-2.0 software tree. Short attributed quotations are used for identification.
- The vendor bundles are proprietary/vendor GPL artifacts. Their hashes are recorded; their contents
  are not redistributed.
- Forwarding Atlas documentation is CC BY 4.0. Any future GPL-derived code must live in a separately
  identified GPL-2.0-only component with its own notices.
