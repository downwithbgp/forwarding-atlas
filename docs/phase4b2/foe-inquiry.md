# FOE entry-115 maintainer inquiry (draft for owner review)

**Status:** Draft only. **Not sent. No patch submitted. No hardware experiment performed.**
**Purpose:** Ask the MediaTek Ethernet maintainers whether the MT7621 1 KiB boundary-reservation list
intentionally omits entry 115, or whether the list is incomplete.

## 1. Verification

| Item | Finding |
|---|---|
| Introducing commit | `ba37b7caf1ed2395cc84d8f823ff933975f1f789` (Felix Fietkau, 2021-03-24), initial `net: ethernet: mtk_eth_soc: add support for initializing the PPE`; introduced `skip[]` and the comment “skip all entries that cross the 1024 byte boundary”. |
| Current upstream | `mtk_ppe_init_foe_table()` still uses `skip[] = {12, 25, 38, 51, 76, 89, 102}` under `CONFIG_SOC_MT7621`. `MTK_PPE_ENTRIES` is 16,384 (`1024 << 4`); `MTK_FOE_ENTRY_V1_SIZE` is 80. `mtk_foe_entry_commit()` writes the exact hash entry; the inspected upstream code has no `hash+1` fallback. |
| Vendor lineage | Vendor 4.14.54 `mtk_offload.c` uses a two-way hash (`hash &= 0x7ff; hash *= 2`), checks the first slot and increments to the next (`ohash += 1`) when occupied. Odd entries are reachable there. |
| Stride / alignment | Contiguous 80-byte V1 entries. `dmam_alloc_coherent()` alignment is not documented; the geometric test checks every base offset, not only page alignment. |
| Entry 115 | Bytes 9,200–9,279; crosses the 9,216-byte boundary. |
| Computed crossings | Per 128 entries under a 1 KiB-aligned base: `(12, 25, 38, 51, 76, 89, 102, 115)`. Source list has seven entries. |
| No fixed offset | `base_offsets_reproducing_source()` returns empty for every base offset 0–1,023. |
| 64-byte layout | With the vendor 4K-entry/64-byte configuration the crossing set is empty; entry 115 is 7,360–7,423, inside one 1 KiB block. |
| Subsequent changes | The list is unchanged in the inspected current upstream tree. No subsequent modification or mailing-list discussion was found in the inspected records. |
| Parity | Not an explanation: 25, 51 and 89 are odd and present. |

## 2. Recipients

From the current kernel `MAINTAINERS` and `scripts/get_maintainer.pl --no-git --no-rolestats
drivers/net/ethernet/mediatek/mtk_ppe.c`:

| Role | Address |
|---|---|
| To | Felix Fietkau <nbd@nbd.name> |
| To | Lorenzo Bianconi <lorenzo@kernel.org> |
| Cc | Andrew Lunn <andrew+netdev@lunn.ch> |
| Cc | “David S. Miller” <davem@davemloft.net> |
| Cc | Eric Dumazet <edumazet@kernel.org> |
| Cc | Jakub Kicinski <kuba@kernel.org> |
| Cc | Paolo Abeni <pabeni@redhat.com> |
| Cc | Matthias Brugger <matthias.bgg@gmail.com> |
| Cc | AngeloGioacchino Del Regno <angelogioacchino.delregno@collabora.com> |
| Cc | netdev@vger.kernel.org |
| Cc | linux-kernel@vger.kernel.org |
| Cc | linux-arm-kernel@lists.infradead.org |
| Cc | linux-mediatek@lists.infradead.org |

Optional courtesy Cc: DENG Qingfang, author of the 2021 MT7530 ACL RFC; not required by
`get_maintainer.pl` for `mtk_ppe.c`.

## 3. Plain-text draft

```text
To: Felix Fietkau <nbd@nbd.name>
To: Lorenzo Bianconi <lorenzo@kernel.org>
Cc: Andrew Lunn <andrew+netdev@lunn.ch>
Cc: "David S. Miller" <davem@davemloft.net>
Cc: Eric Dumazet <edumazet@kernel.org>
Cc: Jakub Kicinski <kuba@kernel.org>
Cc: Paolo Abeni <pabeni@redhat.com>
Cc: Matthias Brugger <matthias.bgg@gmail.com>
Cc: AngeloGioacchino Del Regno <angelogioacchino.delregno@collabora.com>
Cc: netdev@vger.kernel.org
Cc: linux-kernel@vger.kernel.org
Cc: linux-arm-kernel@lists.infradead.org
Cc: linux-mediatek@lists.infradead.org
Subject: MT7621 FOE 1 KiB boundary reservation: is entry 115 intentionally excluded?

Hello,

I am reviewing the MT7621 FOE table initialisation and would like to ask
about the boundary-reservation list in mtk_ppe_init_foe_table():

    static const u8 skip[] = { 12, 25, 38, 51, 76, 89, 102 };

The comment says "skip all entries that cross the 1024 byte boundary".
The MT7621 path uses V1 entries of 80 bytes and MTK_PPE_ENTRIES = 16384.
With a 1 KiB-aligned table base, entry 115 occupies bytes 9200-9279 and
therefore crosses the 9216-byte boundary. It is not in the list. The
computed per-128 crossing set is:

    12, 25, 38, 51, 76, 89, 102, 115

No fixed table-base offset reproduces the seven-entry list; the
eight-entry set is what the contiguous 80-byte geometry produces. With the
vendor 4K-entry/64-byte configuration there are no crossings at all, and
entry 115 falls inside one 1 KiB block. Parity does not explain the
omission because 25, 51 and 89 are odd and present.

In the vendor 4.14.54 two-way hash path, the first hash slot is the even
index and the second is index+1, so odd entries can be used as the second
slot. Current upstream mtk_foe_entry_commit() appears to write the exact
hash entry without that fallback.

Is entry 115 intentionally excluded, or should it be reserved too? Is the
list meant to be exhaustive for every 128-entry block, or is the comment
not the actual mechanism? I have not run a hardware experiment or accessed
an FOE table; this is offline arithmetic against the current source. I am
not asserting a bug and I am not proposing a patch. I am trying to
establish the original hardware constraint before any change is considered.

Thank you,
<name>
```

## 4. Owner review decisions

- Decide whether to send, and whether to add the ACL RFC author as a courtesy Cc.
- Decide whether to ask only about entry 115 or also about the 64-byte layout and the vendor
  two-way-hash reachability.
- Do not send from an automated process; do not attach a patch; do not assert a hardware bug.
