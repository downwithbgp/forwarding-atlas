# Phase V-A closure review

## Scope

- Repository: `forwarding-atlas`
- Branch: `phase5a/shipping-firmware-analysis`
- Base: `2fafd232e15361fd07271046337c6f131da76e60` (`main`)
- Reviewed pre-closure head: `5248a51b8c81c8d2b28b152628535a4f9eb614c1`
- PR: #6

The review covers the PR description, the executive report, the README status section, the
capability ledgers and the physical-verification proposal. It does not re-derive the binary
addresses or re-run the vendor-binary analysis; those are recorded in the evidence index.

## Findings and dispositions

| Finding | Disposition |
|---|---|
| Current-facing text still implied that missing CPU writes meant zero-valued hardware lookup fields. | Corrected. The CPU's silence is not evidence of a zero value. The documents now state the hardware-owned-key inference and the unobserved exact values. |
| The executive report's "smallest observation" asked only for nonzero values before binding. | Corrected to exact ingress-key equality, same entry generation and independent hit evidence, with the full protocol linked. |
| The physical-verification proposal did not define flow identity, generation, aging/reuse/collision handling, snapshot consistency, diagnostic ABI/bounds/state filtering or hardware-versus-decoded evidence. | Rewritten as an exact protocol in `docs/phase5a/physical-verification.md`. |
| The prototype still proposed the withdrawn IPv6 L4 fill patch. | Replaced with the hardware-owned-key observation; the withdrawn patch is not part of the proposal. |
| The differential report called the CPU write absence an "incomplete" population. | Corrected to "CPU write path absent; zero values not established; hardware-owned keys inferred". |
| `HR-013` and the IPv6/silicon capability ledgers repeated the stale `mtk_offload.c` AF_INET6 rejection or implied a software fill was the remaining step. | Updated to the shipping HNAT v2.50 lineage, hardware-owned-key verification and exact-equality acceptance. |
| The README did not mention Phase V-A/V-A.1 at all. | Added a Phase V-A/V-A.1 status entry with the corrected ownership interpretation and links. |
| The original hypothesis and its withdrawal could be lost if the old text were simply deleted. | The original claim is preserved in `review.md`; the withdrawal and corrected interpretation are in `candidates.md`, `lifecycle.md` and the executive report's "Scientific history" note. |

## Preserved scientific history

The original hypothesis was: the CPU never writes `ipv6_5t_route.sport/dport` or
`ipv6_3t_route.prot`, so those fields are zero, and a CPU fill patch is required. Phase V-A
initially treated that as a capability gap. Phase V-A.1 withdrew it after reconstructing
the hardware-created UNBIND entry, the CPU bind path and the upstream hardware-flow-creation
architecture. The withdrawal does not erase the earlier work; it changes its interpretation.
The exact values remain a physical observation question, not a code patch.

## Independent review of the closure change set

A second independent pass reviewed the corrected documents and found one blocking wording
issue and five should-fix protocol/consistency issues. All were addressed before
qualification:

| Finding | Disposition |
|---|---|
| "Previously authorized R0" overstated the repository record; no earlier R0 grant exists there. | Reworded to the owner's current conditional R0 instruction, subject to the owner recording the interval and the four commands. |
| `three-tuple.md` still used a nonzero `prot` as the decisive success criterion. | Replaced with exact address/protocol equality, same generation across bind and independent hit evidence. |
| The consistency rule required byte-identical full-entry reads while `pcnt`/`time_stamp` change under traffic, and the lab snapshot took only one copy. | Split quiescent full-byte checks from live key-region double-reads; volatile metadata is recorded separately; instrumentation must capture the key region twice or prove stability. |
| The cache invalidate/barrier sequence was called "documented" without a source. | It is now established under G4; if no documented sequence exists, a live snapshot is inconclusive. |
| P3 treated a separate entry for a different label as proof of a lookup-key change, although a hash-input change also changes the bucket. | Reworked: a separate entry is non-decisive; key-field content, same-label/different-port cross-match and a forced-index collision are the discriminators. |
| P1 claimed "no configuration change" while requiring temporary isolated addressing. | Added explicit R1 traffic and R2 configuration gates with backup/rollback; readiness records the same requirement. |
| Nits: D2 provenance label, flow-label risk tier, IPv6 ledger risk, `HIT_PRE_BIND` example, private host identifiers, repetition count, duplicate P3 flow IDs and a stale README sentence. | All corrected. |

## Verification

Qualification was run on the closure content commit `534ffbf22965bb99f82d3df8ebe3eb1449c64176`:

- Full `pytest` suite: passed (all collected tests).
- `ruff check` and `ruff format --check`: passed (306 files formatted).
- `forwarding_atlas.cli validate-data`: passed.
- Isolated namespace probe (`FORWARDING_ATLAS_REQUIRE_NETNS=1`): 1 passed.
- Branch commit signatures: all five commits in the PR range report `G` locally; GitHub
  reports the closure commit as `verified: true` with the configured SSH signing key.
- CI run 47922735375: `lint and unit tests` and `isolated Linux namespace probe` both
  succeeded.
- No vendor binary executed, no module loaded, no register/FOE/ACL write and no router
  mutation in the closure work.

This record commit is itself signed and is covered by the same CI workflow.

## Merge decision

The owner authorizes merging PR #6 after the focused review, CI, signature verification and
full qualification. The merge is a **merge commit**; no squash, rebase, force-push, tag or
release. The PR description is updated to remove the prior "Do not merge" instruction and
to state the corrected interpretation and the physical-campaign boundary.

## Residual uncertainty

The exact IPv6 lookup-field values on MT7621 hardware are **unobserved**. The
hardware-owned-key model is inferred from source, binary and architecture, not from a raw
DMA snapshot. R0 executed once inside the owner-granted window and established kernel,
firmware and HNAT hook-status correspondence only. P1–P3 are designs, not authorizations.
No physical path claim is made by this closure.
