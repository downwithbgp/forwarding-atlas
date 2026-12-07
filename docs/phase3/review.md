# Phase III review record

## 1. Spec/plan review — 2026-12-07

**Target:** `spec/phase3/{requirements,design,tasks}.md`,
`research/silicon-discovery/{charter,evidence-taxonomy,coexistence-assessment}.md` and
`docs/phase3/relationship.md`.
**Reviewer:** independent review subagent.
**Result:** blocking issues found; all were fixed before implementation. No disagreement is
preserved because the findings were accepted and corrected.

### 1.1 Blocking findings and dispositions

| ID | Finding | Disposition |
|---|---|---|
| SR-01 | FOE 64-byte vendor vs 80-byte upstream was presented as a hardware discrepancy; the 64-byte layout is the IPv4 portion of an 80-byte union, and the V1 information-block positions were not mapped. | Fixed. Formats are named by provenance (`hnat-sdk-v1-64`, `mtk-v1-80`, `mtk-v2-96`, `mtk-v3-128`); the actual MT7621/EdgeOS entry size is `UNKNOWN`; the V1 bit positions and the RALINK 2-bit `vpm` difference are recorded. |
| SR-02 | 4K vendor vs 16K upstream table size was presented as a hardware fact. The SDK lineage defaults to 8K and accepts 1K–16K; upstream 16,384 is a driver constant. | Fixed. The table size is `UNKNOWN`; the source values are recorded as hypotheses and as candidates for a discriminating experiment. |
| SR-03 | "Vendor IPv4-only offload" was too strong. The local vendor path rejects `AF_INET6`, but the debugfs packet-type table and the broader HNAT lineage include IPv6 3T/5T/6RD and DS-Lite names. | Fixed. The text now distinguishes the local IPv4 implementation from the broader lineage and makes runtime IPv6 enablement the question. |
| SR-04 | Design section 7 claimed a candidate ledger and physical experiment design that did not exist; the task list marked them pending. | Fixed. Section 7 now claims only the research frame, taxonomy, coexistence assessment and spec; the rest are next workstreams. |
| SR-05 | Relative links to planned but nonexistent artifacts failed the documentation test. | Fixed. Planned artifacts are code spans with task IDs; no unresolved relative link remains. |
| SR-06 | The coexistence note published an internal recovery path and stage. | Fixed. The path and stage were removed; the date, `RECOVERY_REQUIRED` conclusion and resume gate remain. |

### 1.2 Should-fix findings and dispositions

| ID | Finding | Disposition |
|---|---|---|
| SR-07 | "Three independent lineages" overstated independence; the OpenWrt 2018 series is SDK-derived and upstream shares field definitions. | Fixed. Lineages are tracked separately with shared ancestry traced; independence is claimed only where the derivation path is broken. |
| SR-08 | "MT7623-only hardware QoS" mislabelled the gate. QoS is gated by `CONFIG_NET_MEDIATEK_HW_QOS` and offload-version data (V1 MT7621+MT7623, V2 MT7622, V3 MT7629). | Fixed. The candidate text names the build gate and the version data; the 2018 MT7623 condition is a lead, not a silicon fact. |
| SR-09 | MIB/accounting is driver-gated off on MT7621 upstream; the vendor UBNT `AC_BASE` path is separate. | Fixed. The status is "present but driver-gated/possibly unused" with a discriminating test. |
| SR-10 | Codec naming/endianness was too coarse; v2/v3 deferral reason was wrong. | Fixed. Formats are provenance-based; endianness nuances are recorded; v2/v3 are deferred for lack of MT7621 evidence, not lack of layout. |
| SR-11 | Artifact-to-task mapping gaps and undefined T24/T25/T27 paths. | Fixed. `requirements.md` section 6 is the authoritative mapping; task artifact paths are explicit. |
| SR-12 | R0–R5 collided with the existing R0–R3 gate. | Fixed. `requirements.md` section 7 maps the tiers; no R1–R5 is executed. |
| SR-13 | Evidence taxonomy dropped `Owner-reported`/`Synthetic` and the licence statement was imprecise. | Fixed. A mapping table retains the existing labels; the triple-licence rule and the GPL-component rule are stated. |
| SR-14 | EdgeOS/`kernel_e50` identity was presented as fact. | Fixed. It is labelled owner-reported/source-provenance; the bundle does not establish runtime behaviour. |
| SR-15 | Register-base examples and a worked aliasing case were missing. | Fixed. The atlas records base expressions and includes the `0xc00 + 0x21c = 0xe1c` example. |
| SR-16 | "Match-action" was presented as established hardware semantics. | Fixed. It is labelled a modelling abstraction; arbitrary masked/ternary matching is not assumed. |

### 1.3 Nits

- `ppE_base` typo: fixed to `ppe_base`.
- Platform index/open-questions update: added as P3-T28.
- Boundary-entry reservation and `act_dp`/`iblk2.dp` examples: added to P3-T10.
- Phase I `architecture.md`/`sources.md` vs Phase III artifacts: supersession/reuse stated in the
  design layout.

## 2. Final-diff review

To be completed after implementation (P3-T25).
