# EdgeOS-compatible offload implementation inventory

**Status:** Offline source inventory of the vendor-compatible 4.14.54 tree (`kernel_e50`). No EdgeOS
3.0.1 firmware or binary was available; this is **source provenance**, not a runtime observation.

## 1. Inspected source

| File | SHA-256 (full value in `source-corpus.yaml`) | Role |
|---|---|---|
| `drivers/net/ethernet/mediatek/mtk_offload.c` | `028af51b…` | PPE start/stop, IPv4 flow insertion, UBNT accounting |
| `drivers/net/ethernet/mediatek/mtk_offload.h` | `f27858c3…` | PPE registers, 64-byte IPv4 FOE layout, CPU reasons |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.c` | `c7994290…` | FE/DMA and PPE probe integration |
| `drivers/net/ethernet/mediatek/mtk_eth_soc.h` | `56ccea0e…` | FE/PPE register and feature definitions |
| `drivers/net/ethernet/mediatek/soc_mt7621.c` | `844c46cb…` | MT7621 SoC data and register table |
| `drivers/net/ethernet/mediatek/gsw_mt7621.c` | `33f3aeae…` | MT7621 switch glue |
| `drivers/net/ethernet/mediatek/mtk_debugfs.c` | `cfc29c4e…` | FOE debugfs and packet-type table |

The tree is `Lochnair/kernel_e50` branch `v2.0.9-hotfix.2/master`, HEAD
`3df72f1526676aa5d9b4013048ed06a7dac2accb`, Linux 4.14.54. The GPL bundle hashes are in
[`../../../research/silicon-discovery/source-corpus.yaml`](../../../research/silicon-discovery/source-corpus.yaml).

## 2. Initialization path

1. `mtk_eth_soc.c` calls `mtk_ppe_probe(priv)` during probe (line 1545 in the inspected tree).
2. `mtk_ppe_probe` calls `mtk_ppe_start` and `mtk_ppe_debugfs_init`.
3. `mtk_ppe_start`:
   - allocates the FOE table and the software flow table;
   - programs `PPE_TB_BASE`;
   - zeroes the table;
   - sets hash mode/table size (`HASH_MODE1`, `TBL_SZ_4K`);
   - programs the hash seed;
   - selects 64-byte entries and `SMA_FWD_CPU`;
   - sets the IP protocol mask to `0xffffffff`;
   - enables the cache;
   - enables IPv4 NAT/NAPT/fragment/GRE-key flow types;
   - programs aging, keepalive, bind limits and bind rate;
   - enables the PPE;
   - programs the default CPU port and GDMA forwarding (`0x4444`);
   - optionally starts UBNT accounting and, under `CONFIG_NET_MEDIATEK_HW_QOS`, QTX/QDMA queues.
4. `mtk_ppe_stop` discards traffic (`0x7777`), invalidates all entries, disables cache/PPE/FOE/aging,
   may reset PSE, clears `PPE_TB_BASE`, and restores DMA forwarding (`0x5555`).

## 3. Data-path implementation

- **IPv4 only.** `mtk_flow_offload` accepts `AF_INET` and rejects `AF_INET6` with `-EINVAL`.
- **TCP/UDP only.** Other L4 protocols are rejected.
- **Two-way insertion.** Original and reply entries are built, hashed and written.
- **Hash.** `mtk_flow_hash_v4` masks to `0x7ff`, multiplies by 2 and probes `hash`/`hash+1`; the
  source swaps the source/destination variables before hashing.
- **L2 rewrite.** MACs are byte-swapped; VLAN 1/2 and PPPoE ID/etype are stored.
- **No software flow table.** The vendor path relies on hardware aging and the debugfs table; the
  software flow-table assignment is commented out.
- **Accounting.** A UBNT timer reads `AC_BASE + ag*0x10` byte/packet counters and updates per-port
  statistics. The vendor comment says `AC_BASE` is not the MTK SDK value.
- **QoS.** QTX/QDMA queue/scheduler helpers exist only under `CONFIG_NET_MEDIATEK_HW_QOS`; the
  Kconfig gates the symbol on `NET_MEDIATEK_MT7623`.

## 4. Compile-time conditions

| Symbol | Effect |
|---|---|
| `CONFIG_NET_MEDIATEK_OFFLOAD` | Builds `mtk_offload.o` and `mtk_debugfs.o`; depends on `!RA_NAT_HW && NET_MEDIATEK_MT7621` |
| `CONFIG_NET_MEDIATEK_HW_QOS` | Enables QoS field assignment and QTX/QDMA code; depends on `NET_MEDIATEK_MT7623` |
| `CONFIG_RALINK` | Selects compat macros, `MTK_GDMA_FWD_CFG`, `dp=1` and a different `vpm` layout |
| `CONFIG_SOC_MT7621` | Selects MT7621 register table, DMA and checksum flags |
| `CONFIG_RA_NAT_HW` | Excludes this offload path when the alternate NAT driver is built |

## 5. What this establishes

- A 4.14.54-compatible vendor source implements an IPv4 HNAT/PPE path for MT7621.
- The local configuration is 4K entries/64-byte entries, with a 0x7ff×2 hash/probe hypothesis.
- QoS is compile-time gated on MT7623 and is not enabled for MT7621 in this source.
- UBNT-specific accounting exists outside the standard PPE MIB path.

## 6. What this does not establish

- That EdgeOS 3.0.1 runs this tree, this configuration or this offload path.
- The actual MT7621 table/entry size, hash, associativity, cache behavior or lifecycle.
- That the MT7621 supports IPv6, QoS, accounting or any field not implemented here.
- That any candidate is safe to program on the production device.

## 7. Next actions

1. Compare the vendor and upstream PPE initialization sequences field by field.
2. Trace `AC_BASE` and the UBNT board/CPLD context.
3. Obtain a lawful EdgeOS 3.0.1 source/binary artifact if available; otherwise keep exposure
   `UNKNOWN`.
4. Keep the live path deferred under the coexistence assessment.
