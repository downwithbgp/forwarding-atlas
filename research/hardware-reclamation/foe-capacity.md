# FOE capacity reclamation — shared table, hash and cache

**Scope:** Phase IV-B. Source-derived arithmetic; no table reallocation or live write.
**Question:** Do IPv4 and IPv6 entries share lookup/table/cache resources, and can any capacity be
reclaimed for IPv6-only state?

## 1. One table, one hash, one cache

The inspected upstream driver has:

- one `ppe->foe_table` allocated with `dmam_alloc_coherent()`;
- one `MTK_PPE_ENTRIES` constant and one table-size selector;
- one `mtk_ppe_hash_entry()` covering IPv4 and IPv6 tuples;
- one `ppe->foe_flow` software hlist;
- one `MTK_PPE_CACHE_CTL` cache enable/clear path.

There is **no per-family table, quota, hash or cache partition** in the inspected source. IPv4 and
IPv6 entries compete for the same slots and cache.

## 2. Source-derived capacity

| Configuration | Entries | Entry size | Table bytes | Notes |
|---|---:|---:|---:|---|
| Vendor 4.14.54 | 4,096 | 64 B | 262,144 | IPv4 HNAPT/HNAT body |
| Upstream V1 | 16,384 | 80 B | 1,310,720 | `MTK_PPE_ENTRIES_SHIFT = 4`; V1 size |
| Upstream V1 after source-listed boundary reservation | 15,360–15,488 usable (unresolved) | 80 B | 1,310,720 (full table) | Source list 7/128 = 896; 80-byte arithmetic suggests 8/128 = 1,024 (entry 115 also crosses 9,216) |

These are **driver/configuration arithmetic**, not measured MT7621 capacity. The actual EdgeOS 3.0.1
table size and entry size remain UNKNOWN.

## 3. Configurability

- `MTK_PPE_TB_CFG.ENTRY_NUM` selects table size; `ENTRY_80B` selects 64/80-byte entries.
- The V1 union is 80 bytes; the IPv4 body is 64 bytes. A 64-byte configuration cannot hold the full
  IPv6 body + L2 tail as modelled.
- Upstream MT7621 marks entries 12/25/38/51/76/89/102 per 128 static (896 of 16,384). 80-byte
  arithmetic shows entry 115 also crosses the 9,216-byte boundary, so the source list may be
  incomplete or the comment may not be the mechanism. The effective reservation is therefore
  896–1,024 entries; usable is 15,360–15,488. Actual hardware is UNKNOWN. Phase IV-B.1 pins the
  introducing commit `ba37b7caf1ed`, enumerates the computed crossing set
  `(12, 25, 38, 51, 76, 89, 102, 115)`, shows that no fixed table-base offset reproduces the source
  list, and shows that entry 115 is reachable through the vendor two-way hash path (current upstream
  writes the exact hash entry). Whether 115 is
  intentionally excluded remains unresolved; see [`foe-boundary.md`](foe-boundary.md).
- No inspected driver exposes an "IPv6-only" mode. The flow-config bits can be enabled/disabled, but
  the table/hash/cache remain shared.
- Table memory is DMA-coherent external DRAM. PSE SRAM is a separate block and is not the FOE table.

## 4. Reclamation hypotheses

| Strategy | What it frees | Risk |
|---|---|---|
| Do not install IPv4 entries | Slots and cache lines for IPv6 | Production forwarding; no per-family quota |
| Reduce table size | DRAM footprint | Fewer slots; driver/hardware interpretation |
| Choose 64-byte entries | DRAM footprint | IPv6 body/L2 may not fit; format mismatch |
| Boundary-aware allocation | Avoids unusable/static slots | 7/128 source reservation; 8/128 computed |
| Proactive IPv6 state budget | Bounded slot set | Invalidation/ownership and cache pressure |
| Separate software pool per family | Policy only | Hardware still shared; no isolation |

A software quota can reserve slots for IPv6, but the hardware lookup/cache remains shared. A global
table flush is not a reclaimable-capacity strategy; it disrupts other flows.

## 5. External DMA memory versus on-chip storage

The FOE table is allocated with `dmam_alloc_coherent()` and programmed via `MTK_PPE_TB_BASE`; it is
external DMA-accessible memory. The PSE SRAM is a separate on-chip block with its own U-Boot
reset/enable flow (see `pse-sram.md`). The inspected source does not show the FOE table living in PSE
SRAM.

## 6. Verification requirements

1. Establish the actual EdgeOS 3.0.1 table/entry configuration (firmware/source or supported read).
2. Confirm whether the configured entry size can hold the IPv6 body at the target.
3. Measure occupancy/collision behavior on a recoverable platform; no table reallocation now.
4. Verify any software quota does not starve production flows or break cache behavior.

## 7. Verdict

IPv4 and IPv6 share the FOE table, hash and cache. Capacity can be **budgeted** in software and
table/entry-size configuration, but there is no evidence of a separate IPv4 pool that can be
physically reclaimed. Any IPv6-only mode is a design hypothesis, not a verified capability.
