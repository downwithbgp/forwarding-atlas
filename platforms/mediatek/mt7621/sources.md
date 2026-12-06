# MT7621 source register

This page lists the public sources used for the platform inventory. It records the version/commit,
what each source supports, and what it does **not** establish. No source code is copied into this
repository beyond short, attributed quotations needed for identification.

**Access date for all web sources:** 2026-12-06.

## 1. Vendor documentation

| Source | Version / URL | Supports | Does not establish |
|---|---|---|---|
| MediaTek MT7621A/N product page | <https://www.mediatek.com/products/home-networking/mt7621> | CPU type/speed, core count, embedded 5-port switch (A variant), RGMII/PCIe/USB, "Network Accelerator" 2 Gbps IPv4/6 routing/NAT/NAPT+HQoS, DDR3/LPDDR2, SPI/NAND, Linux SDK/OpenWRT support | Exact PPE microarchitecture, table size, hash, timers, firmware, or ER-X board wiring |
| Ubiquiti EdgeRouter X product page | <https://www.ui.com/edgemax/edgerouter-x/> | Board-level ports, 256 MB DDR3, 256 MB NAND, 880 MHz dual-core MIPS 1004Kc, power, dimensions | EdgeOS offload configuration, kernel version, switch/PPE internals, default offload state |
| Ubiquiti EdgeOS 3.0.1 documentation / help | Public help page attempted at `help.ui.com` | Intended: vendor offload terminology and CLI | **Not retrieved** (HTTP 401/403 during Phase I). Not used as evidence. |
| EdgeOS 3.0.1 firmware/kernel identity | Owner-reported from prior work; no device query in Phase I | The specimen reportedly runs EdgeOS 3.0.1 and a 4.14.54-UBNT kernel | Not independently verified in this repository; not a public citation |

**Note on a vendor inconsistency.** The MediaTek product-page prose says "5-port Gigabit Ethernet
switch", while the specification table says "5 port Fast Ethernet Switch + RGMII". The ER-X product
page documents five 10/100/1000 ports. The inventory treats the GbE reading as the board-relevant
one and records the table wording as a documentation contradiction, not as evidence of Fast
Ethernet.

## 2. Linux kernel sources

### Linux v6.12

**Tag:** `v6.12`
**Commit:** `06090c9b622a7e1f797e775db4c035e0d779b76e`
**Repository:** <https://github.com/torvalds/linux>

| File | What it supports |
|---|---|
| `drivers/net/ethernet/mediatek/mtk_ppe.h` | PPE/FOE data structures, `MTK_PPE_ENTRIES` (16,384), packet types, FOE states, CPU-reason codes, entry layout, idle-time API |
| `drivers/net/ethernet/mediatek/mtk_ppe.c` | Hash function, entry commit/clear, idle time, `mtk_ppe_start` table/age/bind-rate programming, debugfs/accounting |
| `drivers/net/ethernet/mediatek/mtk_ppe_offload.c` | `tc` flower offload path, DSA port/output-device handling, software flow bookkeeping |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.c` | Ethernet/FE driver integration, DMA rings, offload hooks, reset paths |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.h` | FE/PPE register definitions, `RSTCTRL_PPE`, queue/ring constants |
| `drivers/net/dsa/mt7530.c` | DSA switch driver family used by MT7621-class switches |
| `drivers/net/dsa/mt7530.h` | Switch register/port definitions |
| `Documentation/networking/switchdev.rst` | Switchdev/DSA offload model |
| `Documentation/networking/nf_flowtable.rst` | Netfilter flow-table offload model |

Key line anchors (for audit):

- `mtk_ppe.h`: `MTK_PPE_ENTRIES` at lines 11–14; packet types at 44–52; FOE states at 99–104;
  CPU reasons at 252–279.
- `mtk_ppe.c`: hash at 144–181; idle time at 542–581; commit at 617–695; `__mtk_ppe_check_skb` at
  738–773; `mtk_ppe_start` at 976–1049.
- `mtk_ppe_offload.c`: software flow table at 47–52; offload replace path at 243+.
- `mtk_eth_soc.h`: `RSTCTRL_PPE` at line 380.
- `mtk_eth_soc.c`: `ethsys_reset(eth, RSTCTRL_PPE)` at line 1942.

**What this source does not establish:** that EdgeOS 3.0.1 uses this driver, this table size, this
hash, these timer values, or this packet-type set. It is a source-derived candidate architecture.

### Linux stable v4.14.54

**Tag:** `v4.14.54`
**Commit:** `7c0df4bf469a295372466409ac1aaf95f2ba8bfa`
**Repository:** <https://github.com/gregkh/linux>

| File | What it supports |
|---|---|
| `drivers/net/ethernet/mediatek/mtk_eth_soc.c` | FE/DMA driver at the vendor-reported kernel generation, TX/RX rings, hardware LRO, reset path |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.h` | FE register definitions, `RSTCTRL_PPE` |
| `drivers/net/dsa/mt7530.c` | DSA switch driver at that generation |
| `drivers/net/dsa/mt7530.h` | Switch register definitions |

**Critical finding:** `drivers/net/ethernet/mediatek/mtk_ppe.c` is **not present** in this v4.14.54
tree. The modern mainline PPE flow-offload driver is a later addition. EdgeOS 3.0.1 may carry vendor
PPE/HNAT code, but that is not established here. The claim "v6.12's PPE driver is the v4.14.54
driver" is **contradicted**.

## 3. OpenWrt sources

**Tag:** `v23.05.5`
**Commit:** `6ed7fa1939443542f729f531bd6b7729e12bcc10`
**Repository:** <https://github.com/openwrt/openwrt>

| File | What it supports |
|---|---|
| `target/linux/ramips/dts/mt7621.dtsi` | SoC Ethernet node at `0x1e100000`, `gmac0`/`gmac1`, MDIO bus, embedded switch node, CPU port 6 to `gmac0`, port labels |
| `target/linux/ramips/dts/mt7621_ubnt_edgerouter-x.dts` | ER-X board model, `gmac1` as `eth0`, switch port 0 disabled |
| `target/linux/ramips/dts/mt7621_ubnt_edgerouter-x.dtsi` | NAND partitions, switch ports 1–4 as `eth1`–`eth4`, reset key, SPI flash note, USB disabled |

Key line anchors:

- `mt7621.dtsi` lines 440–542: Ethernet controller, `gmac0`/`gmac1`, MDIO, switch, CPU port.
- ER-X `.dts` lines 8–29: `gmac1`/`eth0`, MDIO PHY at address 0, switch port 0 disabled.
- ER-X `.dtsi` lines 22–67: `gmac0` conduit, switch ports 1–4 as `eth1`–`eth4`.

**What this source does not establish:** EdgeOS's device tree, driver selection, switch
configuration or offload policy. It is a source-derived board topology model.

## 4. Standards

IPv6 and SRv6 semantics are cited from primary RFCs:

- RFC 8200 — IPv6 specification.
- RFC 8754 — IPv6 Segment Routing Header.
- RFC 8986 — SRv6 Network Programming.
- RFC 4861 — Neighbor Discovery.
- RFC 4862 — SLAAC.
- RFC 8415 — DHCPv6.

See [`../../../research/literature/primary-sources.md`](../../../research/literature/primary-sources.md)
for the full list and links.

## 5. Retrieval and interpretation rules

1. Vendor product pages are **Documented** for the facts they state, but marketing terms are not
   block diagrams.
2. Kernel source is **Source-derived** for the pinned version only. It is not evidence of vendor
   firmware behaviour.
3. OpenWrt device trees are **Source-derived** board descriptions. They are not EdgeOS configuration
   evidence.
4. The absence of a file in a pinned tree is a fact about that tree, not proof of what the vendor
   shipped.
5. If a claim depends on a line that later moves, the commit hash is the stable identifier.
6. No proprietary source, vendor SDK or confidential document is used.
