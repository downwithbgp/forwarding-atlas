# FOE boundary-reservation discrepancy

**Status:** Phase IV-B.1 offline arithmetic investigation. No FOE read, write, DMA access or
production-hardware experiment.
**Tool:** [`tools/foe_boundary.py`](../../tools/foe_boundary.py).
**Tests:** [`tests/test_foe_boundary.py`](../../tests/test_foe_boundary.py).

## 1. Source pin

The inspected current tree contains, in `drivers/net/ethernet/mediatek/mtk_ppe.c`:

```c
static void mtk_ppe_init_foe_table(struct mtk_ppe *ppe)
{
    static const u8 skip[] = { 12, 25, 38, 51, 76, 89, 102 };
    ...
    if (!IS_ENABLED(CONFIG_SOC_MT7621))
        return;

    /* skip all entries that cross the 1024 byte boundary */
    for (i = 0; i < MTK_PPE_ENTRIES; i += 128) {
        for (k = 0; k < ARRAY_SIZE(skip); k++) {
            struct mtk_foe_entry *hwe;

            hwe = mtk_foe_get_entry(ppe, i + skip[k]);
            hwe->ib1 |= MTK_FOE_IB1_STATIC;
        }
    }
}
```

The leading comment is the source's stated purpose. The code marks the listed entries static; it
does not read or validate the hardware boundary behaviour.

The task-pinned URL
(`https://kernel.googlesource.com/pub/scm/linux/kernel/git/torvalds/linux/+/8934827db5403eae57d4537114a9ff88b0a8460f/drivers/net/ethernet/mediatek/mtk_ppe.c`)
contains the same `skip` list. The introducing commit in the inspected history is
`ba37b7caf1ed2395cc84d8f823ff933975f1f789` (Felix Fietkau, 2021-03-24), the initial
`net: ethernet: mtk_eth_soc: add support for initializing the PPE` commit. The commit message does
not explain the list; no mailing-list discussion of the list was found in the inspected archives.
The list is unchanged in the inspected current tree.

## 2. Geometry

The MT7621 SoC data uses `.foe_entry_size = MTK_FOE_ENTRY_V1_SIZE`; the V1 entry is 80 bytes. The
driver allocates `MTK_PPE_ENTRIES * foe_entry_size` with `dmam_alloc_coherent()`; the API does not
document a page-alignment guarantee, so the arithmetic is checked for every base offset rather than
assuming one. `MTK_PPE_ENTRIES` is 16,384. The first block is 128 entries × 80 bytes = 10,240 bytes;
at a 1,024-byte-aligned base:

An entry crosses a 1,024-byte boundary when its inclusive byte range spans two boundary intervals.
For a 1,024-byte-aligned base:

| Entry | Byte range | Boundary crossed |
|---:|---:|---:|
| 12 | 960–1,039 | 1,024 |
| 25 | 2,000–2,079 | 2,048 |
| 38 | 3,040–3,119 | 3,072 |
| 51 | 4,080–4,159 | 4,096 |
| 76 | 6,080–6,159 | 6,144 |
| 89 | 7,120–7,199 | 7,168 |
| 102 | 8,160–8,239 | 8,192 |
| **115** | **9,200–9,279** | **9,216** |

Entry 128 starts at 10,240, exactly on a boundary, so it does not cross. The per-128 crossing set is
therefore `(12, 25, 38, 51, 76, 89, 102, 115)`, but the source list contains only the first seven.
Across 16,384 entries the source reserves 7 × 128 = **896** slots; the computed set reserves
8 × 128 = **1,024**. The corresponding usable counts are **15,488** vs **15,360**.

With the vendor 4K-entry/64-byte configuration the same tool returns **no crossings**:
`per_block_crossings(128, stride=64) == ()`, and entry 115 spans bytes 7,360–7,423, inside one
1 KiB block. The skip list is a geometric no-op under that layout. Parity also does not explain the
omission: 25, 51 and 89 are odd and present.

## 3. Is entry 115 reachable?

It is reachable in the vendor lineage, but not through the current upstream commit path:

- Current upstream `mtk_ppe_hash_entry()` derives an even index and `mtk_foe_entry_commit()` writes
  exactly that entry. The inspected upstream code has no `hash+1` fallback.
- The vendor 4.14.54 `mtk_offload.c` uses a two-way hash (`hash &= 0x7ff; hash *= 2`), checks the
  first slot with `mtk_check_entry_available()`, and increments to the next slot (`ohash += 1`) when
  the first is occupied. Odd entries are reachable there.
- Entry 115 is odd, so it is reachable as the second slot of the vendor two-way hash. In current
  upstream it is a legal table index but not a hash target. In neither case is it inherently reserved
  by the list.

The arithmetic does not show a reachability reason to omit 115; parity is not the explanation because
25, 51 and 89 are odd and present.

## 4. Does any fixed base offset reproduce the source list?

`base_offsets_reproducing_source()` brute-forces all 1,024 possible base offsets and compares the
computed per-128 crossing set with the source list. The result is **empty**: no fixed 1,024-byte base
offset produces exactly `(12, 25, 38, 51, 76, 89, 102)`. With a 1,024-aligned base the list is short
by 115; other offsets change which entries cross. The source list is therefore not the complete
crossing set under the contiguous 80-byte model for any fixed alignment.

This does not prove the list is wrong. It proves that the comment and the list are not mutually
consistent under the simple geometry, and that the missing entry is not explained by an alignment
choice.

## 5. Candidate explanations

| Explanation | What would support it | Current status |
|---|---|---|
| Simple omission/off-by-one in the original list | A later fix adds 115, or the author confirms | No later change found; unresolved |
| The comment is not the real mechanism | A different hardware fetch granularity or bucket rule | No public evidence found; unresolved |
| A hardware/ownership reason excludes 115 | A datasheet/erratum or maintainer explanation | No public evidence found; unresolved |
| The original environment used a different stride/base | A different `foe_entry_size` or allocation alignment | The inspected MT7621 path uses V1 80-byte entries; the vendor 64-byte layout has no crossings; allocation alignment is not documented and is covered by the brute-force check. Unresolved for the original author's setup |
| The list is deliberately partial (a workaround, not an exhaustive set) | A commit message or discussion saying so | Commit message is silent; unresolved |

The 1,024-byte boundary could be a proxy for a DMA fetch or cache-line constraint rather than the
literal entry range. The inspected sources do not state the fetch granularity, physical layout or a
silicon erratum. Do not assert a bug.

## 6. Safety and next step

- Do not access entry 115 on production hardware.
- Do not submit an upstream patch without establishing the original hardware constraint and
  obtaining review.
- The allocator should treat the reserved set as **896–1,024 slots** until the question is resolved;
  never allocate a slot from the computed crossing set as free.

A concise maintainer question:

> The MT7621 FOE init code marks entries 12, 25, 38, 51, 76, 89 and 102 per 128 static as crossing a
> 1024-byte boundary. With 80-byte entries and a 1 KiB-aligned base, entry 115 (bytes 9200-9279) also
> crosses 9216. No fixed base offset reproduces the source list; the vendor two-way hash path can use
> odd second slots, while current upstream writes the exact hash entry. Is 115 intentionally
> excluded, or should it be reserved too? I have not run a hardware experiment and I am not asserting
> a bug; I am trying to establish the original hardware constraint before proposing a change.

## 7. Verdict

Under contiguous 80-byte V1 entries and a 1 KiB-aligned base, entry 115 crosses a boundary, is
reachable through the vendor two-way hash path, and is absent from the source list. No fixed base
offset reproduces the list. Whether the omission is intentional is **unresolved**. The effective
reservation remains **896–1,024** entries, and the usable range remains **15,360–15,488**. This is a
maintainer question, not a bug report.
