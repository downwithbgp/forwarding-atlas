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
| SR-08 | "MT7623-only hardware QoS" mislabelled the gate. QoS is gated by `CONFIG_NET_MEDIATEK_HW_QOS` and offload-version data; the V1/V2/V3 entry mapping was initially imprecise. | Fixed. The candidate text names the build gate. The canonical map in `driver-lineages.md` §4.1 records: V1 80 B = MT7621/MT7623/MT7622; V2 96 B = MT7981/MT7986; V3 128 B = MT7988; MT7629 has no PPE init observed. |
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

## 2. Final-diff review — 2026-12-07

Two independent reviews were performed on the Phase III plan and the full diff. All must-fix and
should-fix findings were fixed; no disagreement remains unresolved.

### 2.1 First full-diff review

| Finding | Disposition |
|---|---|
| T8/T15/T19/T20 artifacts were missing while the task checkpoint claimed them done. | Added `edgeos-offload.md`, `candidates.md`, `programming-model.md`, `capability_validate.py` and tests; task statuses now match the tree. |
| Register atlas mixed ppe-relative and FE-relative offsets. | Added `offset_base` and `vendor_fe_offset`/`vendor_fe_offset_base`; schema and tests enforce the 0xc00 alias. |
| V1/V2/V3 generation mapping disagreed across five files. | Added the canonical `driver-lineages.md` §4.1 table and propagated it to FOE/QoS/design/review. |
| FOE codec docstring said 76 bytes and treated V2/V3 fields as V1. | Corrected to 64-byte IPv4 variant; removed V2/V3 fields; added per-format `body_packet_types` and IB1/IB2 preservation. |
| Primitive FOE-field names did not resolve to the codec. | Renamed `new_sip`/`new_sport`/`tuple`/`action` and added a cross-reference test. |
| Source corpus had no structural test and mixed access metadata. | Added a structure/hash test and normalized `access`/`access_date`. |
| Apparatus used private host labels; switch control pair was inconsistent. | Replaced labels with roles; standardized the switch-only pair to `eth2↔eth3`. |
| Design claimed shared authorship; taxonomy/requirements/tasks had stale markers. | Corrected the wording, removed stale markers, added A-27 and updated the checkpoint. |

### 2.2 Second focused review

The second review confirmed the corrections and identified two remaining blockers: a stale QoS
generation row and the codec's IPv4-body filter dropping the common IB2 block. Both were fixed:
the QoS evidence row now cites the canonical map, and the codec preserves IB1+IB2 for non-IPv4
entries while rejecting only format-specific body fields. The remaining notes (register-base prose,
validator vocabulary, continuation next-action, platform index) were also corrected.

### 2.3 Residual notes

No unresolved must-fix finding remains. The residual items are design limits, not defects: EdgeOS
exposure, MT7621 IPv6/QoS/accounting support, table/entry size, hash/cache behavior and live access
remain unknown or deferred. They are recorded in `docs/phase3/audit.md` and the continuation record.
