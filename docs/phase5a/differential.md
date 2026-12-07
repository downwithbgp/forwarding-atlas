# Differential analysis

## Evidence tracks

| Track | Source | Role |
|---|---|---|
| A | Historical vendor `kernel_e50` tree, `drivers/net/ethernet/mediatek/mtk_offload.c` | The previously inspected 4.14.54 vendor lineage |
| B | Shipping ER-e50 v3.0.1 vmlinux | Instruction/symbol evidence |
| C | Upstream Linux v4.14.54 and modern MediaTek PPE | Independent comparison |
| D | Shipping GPL bundle `kernel_e50_v3rc9`, `net/nat/hw_nat` | Direct source-to-binary correspondence |

Track D is the shipping implementation; Track A is a different lineage. The
distinction resolves the earlier apparent contradiction.

## Correspondence summary

| Area | Track A (historical vendor) | Track B (shipping binary) | Track D (shipping source) | Classification |
|---|---|---|---|---|
| Offload core | `mtk_offload.c`, `mtk_foe_*` | `Ppe*`/`Foe*` symbols | `net/nat/hw_nat/ra_nat.c`, `foe_fdb.c` | present only in shipping lineage |
| IPv6 | `case AF_INET6: return -EINVAL` | IPv6 parser/entry types present | native IPv6 parser, 5T/3T/DSLite/6RD types | materially different |
| Entry size | 64 bytes | 80 bytes | `sizeof(struct FoeEntry)` = 80 under `CONFIG_HNAT_V2` | materially different |
| Table size | 4K | 16K | `CONFIG_RA_HW_NAT_TBL_16K=y` | materially different |
| Reservation | not the same code | `{12,25,38,51,76,89,102}` at `0x814f3420` | same list in `FoeAllocTbl` | exact/strong |
| HNAT ACL policy | 64-byte/4K code has ACL helpers | not built under `CONFIG_HNAT_V2` | Makefile excludes `acl_policy.c` | present only in old lineage |
| Control | no `/proc/mt7621/hw_nat` path in the same form | `/proc/mt7621/hw_nat` | `PpeInitMod` / `hwnat_proc_write` | exact/strong |
| IPv6 flow bits | absent | `PPE_FLOW_SET` enable value | `BIT_IPV6_3T_ROUTE_EN` etc. | exact/strong |

## Track A: historical vendor `mtk_offload.c`

The previously inspected source is an IPv4-only implementation:

- `mtk_offload_check_rx` / `mtk_foe_prepare_v4` and a 64-byte `struct mtk_foe_entry`.
- `mtk_foe_prepare` rejects `AF_INET6` with `-EINVAL`.
- `MTK_PPE_ENTRY_CNT` is 4K in the inspected configuration.
- The source has a UBNT accounting timer and QoS helpers.

This source is real, but it is not the code that produced the shipping vmlinux. The
shipping binary's HNAT symbols (`PpeParseLayerInfo`, `PpeFillInL3Info`,
`FoeBindEntry`, `foe_mcast_entry_*`) are absent from `mtk_offload.c`.

## Track B/D: shipping binary and `net/nat/hw_nat`

The shipping GPL bundle contains `net/nat/hw_nat` with the same function names,
constants and control flow as the binary:

- `PpeParseLayerInfo` source line 1151; binary `0x8149a374`.
- `PpeFillInL3Info` source line 1600; binary `0x8149ad30`.
- `PpeFillInL4Info` source line 1714; binary `0x8149b010`.
- `PpeSetFoeEbl` source line 2771; binary `0x8149ba48`.
- `PpeInitMod` source line 4018; binary `0x8149bb88`.
- `FoeAllocTbl` reservation list source line 196; binary rodata `0x814f3420`.
- `CONFIG_DTB_UBNT_ER` branch (hooks NULL, `SetGdmaFwd(0)`) is visible in the binary.

The `.config` gates (`CONFIG_HNAT_V2=y`, `CONFIG_RA_HW_NAT_IPV6=y`,
`CONFIG_DTB_UBNT_ER=y`, `CONFIG_PPE_MCAST=y`, `CONFIG_RA_HW_NAT_PPTP_L2TP` off,
`CONFIG_RA_HW_NAT_TBL_16K=y`) match the binary's code and data.

Classification: **exact/strongly supported** for the driver lineage. The GPL bundle is
v3.0.0-rc9 while the binary is v3.0.1, so exact line-for-line identity is not claimed;
the symbol names, constants, control flow and register programming match.

## Track C: upstream Linux

- Upstream v4.14.54 contains no `mtk_ppe.c` and no vendor HNAT driver; the vendor code
  is out of tree. This is why the historical vendor source was necessary.
- Modern upstream `drivers/net/ethernet/mediatek/mtk_ppe.c` implements an 80-byte V1
  entry with IPv6 3T/5T/6RD types and a netfilter flow-offload interface. It is
  **structurally similar** at the entry-format level but is not a source match: it uses
  `mtk_ppe_*` APIs, a different table/aging model and different register helpers.
- OpenWrt's legacy `mtk_offload.c` (2018–2020) is closer to Track A than to Track D.

Classification: modern upstream is **structurally equivalent / materially different**,
not exact correspondence. Matching an 80-byte size or an IPv6 type name is not proof
of the same implementation.

## Compiler transformations

- `ntohl()` on MIPS32r2 compiles to `wsbh` + `rotr 16`; the binary's IPv6 address
  copies show this sequence before storing to the entry.
- C bitfields compile to `ins`/`ext` and `wsbh`/`rotr` sequences; the binary's
  `PpeFillInL3Info` uses `ins` for the packet-type field.
- `RegModifyBits` is inlined at many call sites in `PpeInitMod`; the source function
  calls are not visible as separate symbols.
- `memcpy`/`memset` calls remain as calls in the binary.
- Inlining and dead-code elimination explain the absence of some source helpers as
  standalone symbols; it does not explain the missing IPv6 L4 writes (the source
  itself has no such writes).

## Discrepancy report

1. **The earlier AF_INET6 rejection is not shipping behavior.** `mtk_offload.c` rejects
   IPv6; the shipping `ra_nat` driver parses IPv6 and has 5T/3T/DSLite/6RD types.
2. **Entry geometry changed.** Historical 64-byte/4K vs shipping 80-byte/16K. The
   shipping `PPE_FOE_CFG` bit 3 selects 80-byte entries.
3. **The reservation list is unchanged.** Both the upstream list and the shipping
   source use `{12,25,38,51,76,89,102}`; shipping does not explain the missing 115.
4. **HNAT ACL policy is not built.** `CONFIG_HNAT_V2=y` excludes `acl_policy.c` and
   `acl_ioctl.c`; the ACL surface is the MT7530 userspace utility, not the HNAT policy
   engine.
5. **The CPU IPv6 L4 write path is absent; zero values are not established.** The
   shipping parser extracts IPv6 TCP/UDP ports and the next header, but the fill functions
   never write `ipv6_5t_route.sport/dport` or `ipv6_3t_route.prot`. Under the corrected
   field-ownership interpretation this is consistent with hardware-owned keys; the exact
   values are unobserved, and the absence of a CPU write is not evidence of zero.

## Unresolved alternatives

- The exact 3.0.1 source revision may differ from the v3.0.0-rc9 GPL bundle in
  non-HNAT areas; only the HNAT correspondence is claimed.
- The hardware may ignore the missing IPv6 L4 fields or may require them; no physical
  test was performed.
- The 3-bit packet-type field and 80-byte layout are source-defined; the silicon's
  interpretation of the address words and match semantics is not physically verified.
