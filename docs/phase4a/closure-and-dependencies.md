# Phase III closure correction and PR dependency assessment

**Date:** 2026-12-07
**Phase III branch:** `phase3/mt7621-silicon-discovery`, HEAD `664cc39`,
PR [#3](https://github.com/downwithbgp/forwarding-atlas/pull/3) open.
**Phase II-C branch:** `phase2c/real-data-inference`, HEAD `69386b4`,
PR [#2](https://github.com/downwithbgp/forwarding-atlas/pull/2) open.
**Phase IV-A branch:** `phase4a/native-ipv6-silicon`, stacked on `664cc39`.

## 1. What Phase III established and what it did not

Phase III remains a valid offline silicon-discovery foundation. Its negative findings and false leads
are preserved:

- The 2018 OpenWrt and vendor 4.14.54 code is IPv4-only; the vendor path rejects `AF_INET6`.
- The vendor tree uses a 64-byte IPv4 entry and a 4K table configuration.
- Upstream `mtk_ppe` is a separate 2021 implementation, not the vendor code.
- MT7621 IPv6, QoS, accounting, table/entry size and cache behaviour were not measured.
- F-007 ("the vendor IPv4-only path proves the silicon lacks IPv6") was already recorded as a false
  lead.

Phase III's IPv6 conclusion was nevertheless too compressed. "MT7621 IPv6 hardware support is
unproven" is correct, but it does not distinguish:

1. whether the **silicon** implements an IPv6 parser and 3T/5T/6RD entries;
2. whether the **generic upstream driver** defines them;
3. whether the **MT7621-specific upstream data** selects them;
4. whether **historical EdgeOS** used them;
5. what **EdgeOS 3.0.1** actually does;
6. what has been **verified on the owner's device**.

Phase IV-A replaces that compressed statement with the six-claim separation in
`research/ipv6-native/evidence.md`.

## 2. Corrections

| ID | Phase III statement | Phase IV-A correction | Claim scope | Evidence |
|---|---|---|---|---|
| CC-01 | "The local vendor path is IPv4-only; MT7621 IPv6 hardware support is unproven." | The vendor path's `AF_INET6` rejection is a limitation of that implementation. It is not evidence that the silicon lacks IPv6, and it is not evidence that the silicon has it. | `edgeos-3.0.1` source provenance, not runtime; `silicon` remains UNKNOWN | Vendor `mtk_offload.c:232`; F-007 |
| CC-02a | IPv6 3T/5T entries are "defined but unproven." | Upstream Linux 5.19+ defines V1 3T/5T/6RD entries, `mtk_foe_entry_set_ipv6_tuple`, the IPv6 hash and the flow-offload replacement path. This is generic driver capability. | `upstream-generic` | Linux `817b2fdf`; v5.19 `mtk_ppe.c`, `mtk_ppe.h`, `mtk_ppe_offload.c` |
| CC-02b | The MT7621-specific upstream path is unestablished. | `mt7621_data` selects the V1 80-byte format and one PPE (`offload_version` is 2 in v5.19/v6.1 and 1 in v6.12+; it is not the entry size); `mtk_ppe_start()` enables `IP6_3T_ROUTE`, `IP6_5T_ROUTE` and `IP6_6RD`. OpenWrt 22.03/23.05 carry the IPv6 routing patch; 21.02 does not. This is implementation selection, not a hardware measurement. | `upstream-mt7621` | `mt7621_data`; v5.19 `mtk_ppe.c:758-767`; OpenWrt patch 701-05/702-v5.19-05 |
| CC-03 | OpenWrt #6999 is a historical device-level report. | It is an unverified reporter claim. The issue was closed as a duplicate of an IPv6 address-assignment bug (FS#1763), not because IPv6 offload was confirmed. It cannot carry the claim that ER-X vendor firmware offloads IPv6. | `edgeos-historical`, UNVERIFIED | OpenWrt #6999 body/comments |
| CC-04 | OpenWrt IPv6 offload may be a later development. | OpenWrt `e3166643` (2022-02-19, authored 2021-12-30) adds the 5.10 patch for IPv6 routing-only 5T. It is present in 22.03 and 23.05, absent from 21.02. | `upstream-mt7621` | OpenWrt `e3166643`; branch trees |
| CC-05 | The MT7621 IPv6 offload kernel panic could indicate a hardware issue. | OpenWrt #10572 is a software crash in `nf_flow_offload_ipv6_hook` (`nf_flow_table`) under `nf_ft_offload_del`, not in `mtk_ppe` and not a demonstrated hardware erratum. It also does not prove hardware works. | `edgeos-3.0.1`/software, UNVERIFIED mechanism | #10572 trace and comments |
| CC-06 | Entry-size conflict (64 B vs 80 B) is unresolved. | 64 B is the vendor IPv4 body; 80 B is the upstream V1 union. The difference is a format/layout difference, not a proven silicon discrepancy. The actual MT7621/EdgeOS entry size and table capacity remain `UNKNOWN`. | `silicon`, UNKNOWN | `ipv6-foe.md`; F-006 |
| CC-07 | "The driver commits entries" / "`mtk_foe_entry_commit` writes the table." | In Linux 5.19, `mtk_foe_entry_commit()` hashes and links a software shadow entry only. The hardware write is the static `__mtk_foe_entry_commit()`, called from the first-packet exception path and the L2-subflow path. Phase IV-A names the function explicitly. | `upstream-generic` | v5.19 `mtk_ppe.c:503-522, 540-555`; `mtk_ppe_offload.c:441` |

## 3. Phase II-C preservation

Phase II-C remains a preserved negative result. PR #2 is open, mergeable and unmerged. Its closure
review records that the learner failed its frozen confirmatory evaluation and that the aggregate
`abstention_rate` is structurally limited. Phase IV-A does not depend on the learner, does not
rescue it and does not modify its branch.

## 4. PR dependency graph

```
main e137f25
 ├─ PR #2  phase2c/real-data-inference  69386b4  (independent; open)
 └─ PR #3  phase3/mt7621-silicon-discovery 664cc39  (open)
      └─ PR #4  phase4a/native-ipv6-silicon  <phase4a head>  (stacked; base = phase3)
```

- **PR #2** is independent of Phase III/IV-A. It can be merged or closed on its own owner gate.
- **PR #3** is the Phase III offline foundation. Phase IV-A is stacked on it because it extends the
  same corpus, codec and schemas.
- **PR #4** targets `phase3/mt7621-silicon-discovery`, not `main`. This keeps the Phase III review
  unit intact and avoids duplicating Phase III commits in a second `main`-based PR.
- **Merge strategy is an owner decision.** If PR #3 lands with a merge commit, PR #4 can be
  retargeted to `main` without rewriting its commits. A squash or rebase merge of PR #3 rewrites
  Phase III onto `main` and forces PR #4 to be re-based, which the no-rewrite rule forbids without
  owner approval. The fallback is a fresh `main`-based PR with the same Phase IV-A tree, explicitly
  labelled as a replacement; it is not a silent rebase.
- **No PR is merged, closed, rebased or force-pushed without explicit owner approval.**

## 5. Published-history discipline

- Phase III HEAD `664cc39` is unchanged and signed.
- Phase IV-A starts from that commit and adds signed commits only.
- No published commit is amended, rebased or force-pushed.
- The Phase IV-A PR is opened only after qualification and remains unmerged.

## 6. Source pins

| Source | Pin | Access |
|---|---|---|
| OpenWrt #6999 | <https://github.com/openwrt/openwrt/issues/6999>; created 2018-10-29, closed 2019-03-01 | 2026-12-07 |
| OpenWrt `e3166643` | `e3166643fbc9f3cf67948c660a76b5cc60bf0ef8`; patch `target/linux/generic/pending-5.10/701-net-ethernet-mtk_eth_soc-add-ipv6-flow-offloading-support.patch` | 2026-12-07 |
| linux-mediatek 038380 | <https://lists.infradead.org/pipermail/linux-mediatek/2022-April/038380.html>; `[PATCH v2 09/14]`, 2022-04-05 | 2026-12-07 |
| Linux upstream | `817b2fdf166766b462a034a8cc87d0b53c0054ec`; first release v5.19 (absent in v5.18) | 2026-12-07 |
| OpenWrt #10572 | <https://github.com/openwrt/openwrt/issues/10572>; trace `nf_flow_offload_ipv6_hook`; comments 2022-09-09, 2022-11-16 | 2026-12-07 |
| OpenWrt 21.02 | no `701-05`/`702-v5.19-05` IPv6 offload patch in the generic pending tree | 2026-12-07 |
| OpenWrt 22.03 | `target/linux/generic/pending-5.10/701-05-net-ethernet-mtk_eth_soc-add-ipv6-flow-offload-suppo.patch` | 2026-12-07 |
| OpenWrt 23.05 | `target/linux/generic/backport-5.15/702-v5.19-05-net-ethernet-mtk_eth_soc-add-ipv6-flow-offload-suppo.patch` | 2026-12-07 |
| Vendor `kernel_e50` | HEAD `3df72f1526676aa5d9b4013048ed06a7dac2accb`; `mtk_offload.c:232` rejects `AF_INET6` | 2026-12-07 |
| Linux v5.19 | `mtk_ppe.c:503-522` writer, `:540-555` shadow commit, `:758-767` flow bits; `mtk_ppe.h` IPv6 structs | 2026-12-07 |

The new sources must be added to `research/silicon-discovery/source-corpus.yaml` with the same pins
before qualification; this table is the human-readable index, not a substitute for the corpus.

## 7. Cross-reference plan

Phase III's published branch is not modified. The Phase IV-A artifacts correct it as follows:

- `research/silicon-discovery/continuation.md` §3 finding 4 and §6 questions 1/8 are addressed by
  `research/ipv6-native/evidence.md` and `platforms/mediatek/mt7621/ipv6-foe.md`.
- `platforms/mediatek/mt7621/foe.md` §9/§10 and `open-questions.md` are addressed by the IPv6 FOE
  atlas and implementation map.
- `docs/phase3/audit.md` §3 residual note is superseded by the Phase IV-A evidence report.
- `platforms/mediatek/mt7621/architecture.md` §commit wording is corrected by CC-07 and the
  implementation map.

If PR #3 merges before PR #4, `main` retains the provisional wording until the Phase IV-A PR lands.
That is acceptable because "unproven" remains true; it is not acceptable to present the Phase IV-A
findings as already published before the PR is merged.

## 8. Current blockers

The external D2 `RECOVERY_REQUIRED` state and the fail-closed H7-P physical-mutation lock are
recorded as active blockers. The local record last observed the D2 state on 2026-12-04 and does not
assume it is current; its currency must be re-verified at any future gate. Phase IV-A does not clear,
replace or bypass either mechanism. All Phase IV-A work is offline; R1/R3 remain proposals. If the
owner later authorizes live work, the owning project must clear recovery and the H7-P wrapper must
report free before any observation-sensitive test.
