# Phase IV-A plan review — findings and disposition

**Date:** 2026-12-07
**Scope:** `spec/phase4a/requirements.md`, `design.md`, `tasks.md`,
`docs/phase4a/closure-and-dependencies.md`.
**Reviewer:** independent review subagent (isolated; read the uncommitted planning files).

## 1. Verdict

The first review returned **blocking issues**. All but one were accepted and fixed. The rejected
finding was the reviewer's central claim about the proactive-state premise; it contradicts the pinned
upstream source and would have introduced a false statement into the design.

## 2. Disposition

| # | Finding | Severity | Disposition |
|---:|---|---|---|
| 1 | `mtk_foe_entry_commit()` writes the hardware table; the design's "shadow entry only" premise is wrong. | Blocking (claimed) | **Rejected with source evidence.** In Linux v5.19, `mtk_foe_entry_commit()` (`mtk_ppe.c:540-555`) only computes the hash, sets `entry->hash = 0xffff` and inserts into `ppe->foe_flow`; it does not write `ppe->foe_table`. The static `__mtk_foe_entry_commit()` (`:503-522`) performs the memcpy, `wmb`, `dma_wmb` and cache clear. It is called from `mtk_ppe_check_skb` (first-packet exception) and `mtk_foe_entry_commit_subflow` (L2 subflow). The design now names both functions and records Phase III's ambiguous "commit" wording as correction CC-07. |
| 2 | 5T `dest_port`/`src_port` order was inverted. | Blocking | **Accepted.** `struct mtk_foe_ipv6` places `dest_port` at bytes 36–37 and `src_port` at 38–39. The design now states this and requires a test at 36/38. |
| 3 | The offset table did not close; `udf` and 6RD fields overlap; `per_flow_6rd_id` width was unclear. | Blocking | **Accepted.** Added a complete byte map. `per_flow_6rd_id` is one byte at 54, `pad2` one byte at 55; `udf` at 52–55 is plain-IPv6-only and is reused by 6RD. |
| 4 | The proposed IPv6 offsets disagreed with the existing codec's V1 IPv4 offsets (IB2 16 vs 56, L2 44 vs 60). | Blocking | **Accepted.** The existing `mtk-v1-80` format is explicitly the IPv4 body. Phase IV-A adds three separate formats (`mtk-v1-80-ipv6-3t/5t/6rd`) with body-specific tables and a regression test that the IPv4 layout is unchanged. |
| 5 | Closure CC-02 conflated generic upstream behaviour with MT7621-specific selection; no claim-scope column. | Blocking | **Accepted.** Split into CC-02a (`upstream-generic`) and CC-02b (`upstream-mt7621`); added a claim-scope column to all corrections. |
| 6 | New source pins lacked URLs/commits/access dates; corpus not extended. | Should-fix | **Accepted.** Added §6 source pins and required source-corpus entries in T03. |
| 7 | "D2/H7-P remain active" overstated the record's currency. | Should-fix | **Accepted.** Reworded to "recorded as active blockers; currency re-verified at the gate"; D2 was last observed 2026-12-04. |
| 8 | No consolidated exception-reason matrix (MTU, fragments, TTL, VLAN, TCP flags, ICMPv6/ND). | Should-fix | **Accepted.** Added R-23 and extended T07. |
| 9 | The charter artifact had no task and there was no traceability table. | Should-fix | **Accepted.** Added the charter to T01 and created `spec/phase4a/traceability.md`. |
| 10 | Claim-scope/schema work was missing; schemas are `additionalProperties: false`. | Should-fix | **Accepted.** T16 now requires an optional `claim_scope` extension with tests (or a dedicated schema). |
| 11 | Intent-schema contradictions: ambiguous `entry_format`, duplicate platform/generation, unverified egress port, over-strong default scope, unreachable static rejection. | Should-fix | **Accepted.** Schema now uses `mtk-v1-80-ipv6-5t`, one platform field, `claim_scope`, explicit `lifecycle`, and a source-derived egress provenance note. |
| 12 | PR #3 squash/rebase would invalidate the stack; the no-rebase rule leaves no recovery. | Should-fix | **Accepted.** Documented the merge-commit preference and an owner-approved re-base/fresh-PR fallback. |
| 13 | The closure correction cannot reach Phase III claims unless cross-linked. | Should-fix | **Accepted.** Added §7 cross-reference plan; PR #4 must merge after PR #3 to publish the correction. |
| 14 | R3 platform eligibility was unstated. | Should-fix | **Accepted.** T18 and the design state that the shared production ER-X is not R3-eligible without recoverable/expendable status and cleared gates. |
| 15 | `FoeFormat` is flat; per-packet-type bodies need separate field tables. | Nit | **Accepted.** T14 requires separate formats and only a minimal refactor. |

## 3. Residual disagreement

The reviewer's finding #1 is wrong for the pinned source. The repository should not "fix" it by
claiming that `mtk_foe_entry_commit()` writes hardware. The distinction is important: if the
offload-replace path wrote hardware immediately, proactive programming would be a policy/ownership
problem only. Because it does not, proactive programming also needs a new hardware-write path that
does not depend on a first packet. The design and R3 proposal must carry both facts.

## 4. Verification after disposition

- `spec/phase4a/design.md` byte map checked against `struct mtk_foe_entry` at Linux v5.19.
- `spec/phase4a/tasks.md` covers every requirement R-01..R-24.
- `spec/phase4a/traceability.md` covers charter sections 1–25.
- No hardware access, router contact or sibling-project modification occurred during planning.
