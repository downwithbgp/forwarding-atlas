# Phase III qualification audit

**Date:** 2026-12-07
**Branch:** `phase3/mt7621-silicon-discovery`
**Base:** accepted `main` `e137f25e14f0a322b32652960ba72b89420f58e9`
**Scope:** Phase III-A/B offline silicon-discovery foundation, source archaeology, atlases, codec,
primitive catalog, capability ledger, campaign assessments, apparatus/verification design and the
independent review.

## 1. Regression and artifact checks

| Check | Result |
|---|---|
| `pytest -q` | 290 collected; 5 skipped; exit 0 |
| `ruff check .` | clean |
| `ruff format --check .` | 166 files already formatted |
| `git diff --check` | clean |
| `forwarding-atlas validate-data` | 36 artifacts validated |
| Manuscript build (`latexmk`) | successful / up to date |
| Documentation links | covered by the test suite; clean |
| Phase III data tests | applicability, register, primitive, ledger and source-corpus schemas/tests pass |
| FOE codec tests | random round trips, reserved bits, lengths, views, IB1/IB2, CLI and no-write-backend checks pass |
| Capability validator tests | representable/unknown/unsupported/invalid, multi-PPE and malformed-policy cases pass |

## 2. Provenance and publication audit

- All Phase III commits are SSH-signed (`G`), including the qualification commit.
- Source artifacts are pinned by repository/tag/commit and SHA-256 in
  [`../../research/silicon-discovery/source-corpus.yaml`](../../research/silicon-discovery/source-corpus.yaml).
- No proprietary firmware, vendor binary or decompiled code is committed.
- No private IPv4 addresses, host paths or secret markers were found by the publication grep.
- New documentation is CC BY 4.0; new tools/tests are Apache-2.0, consistent with
  `LICENSES/README.md`.
- The vendor GPL bundle is identified by hash only and is not redistributed.
- No production flow table, topology, credential or serial number is included.

## 3. Review disposition

Two independent technical reviews were performed on the Phase III plan and full diff. All must-fix
and should-fix findings were addressed:

- Missing T8/T15/T19/T20 artifacts were added: `edgeos-offload.md`, `candidates.md`,
  `programming-model.md`, `capability_validate.py` and tests.
- Register-base ambiguity was removed with `offset_base` and `vendor_fe_offset` metadata, schema
  enforcement and a 0xc00 alias test.
- The V1/V2/V3 generation map was pinned in `driver-lineages.md` §4.1 and propagated to the FOE,
  QoS, design and review records.
- The FOE codec now uses per-format `body_packet_types`, preserves common IB1/IB2 fields for
  non-IPv4 entries, rejects IPv4 body fields on unsupported types and documents the 64-byte IPv4
  variant.
- Primitive FOE-field names now resolve to codec fields.
- Source-corpus access metadata was normalized and a structural test added.
- Documentation nits (host labels, switch control pair, authorship wording, stale planned markers,
  requirement mapping, README status, task statuses) were corrected.

No reviewer disagreement remains unresolved. Residual notes are design limits, not defects: EdgeOS
exposure, IPv6/QoS/accounting support, table/entry size, hash/cache behavior and live access remain
unresolved or deferred.

## 4. Owner-deliverable audit

| # | Deliverable | Status / location |
|---:|---|---|
| 1 | Revised charter | `research/silicon-discovery/charter.md` |
| 2 | Phase II-C closure | PR #2 branch, `docs/phase2c/closure-review.md`; PR open/unmerged |
| 3 | Coexistence assessment | `research/silicon-discovery/coexistence-assessment.md` |
| 4 | Source corpus / lineage map | `source-corpus.{md,yaml}`, `driver-lineages.md` |
| 5 | Silicon applicability matrix | `silicon-applicability.yaml` |
| 6 | Acceleration architecture | `architecture-acceleration.md` |
| 7 | EdgeOS offload inventory | `edgeos-offload.md` |
| 8 | Live reconnaissance report | `live-reconnaissance.md` not produced; deferred with reason |
| 9 | Register atlas | `registers.yaml` |
| 10 | FOE atlas | `foe.md` |
| 11 | Offline FOE codec | `tools/foe_codec.py` + tests |
| 12 | Primitive catalog | `primitives.yaml` |
| 13 | Discrepancy analysis | `discrepancies.md` |
| 14 | Ranked capability ledger | `capability-ledger.yaml` |
| 15 | Candidate deep dives | `candidates.md` |
| 16 | Hardware QoS assessment | `qos-feasibility.md` |
| 17 | IPv6 proactive assessment | `ipv6-proactive-feasibility.md` |
| 18 | Integration opportunities | `integration-opportunities.md` |
| 19 | Programming model | `programming-model.md` |
| 20 | Capability-validation prototype | `tools/capability_validate.py` + tests |
| 21 | Future apparatus | `experiments/hardware/proposed/apparatus.md` |
| 22 | Safety/recovery plan | `experiments/hardware/safety/phase3-plan.md` |
| 23 | Hardware-execution verification | `hardware-execution-verification.md` |
| 24 | Independent review | `docs/phase3/review.md` |
| 25 | Regression/provenance/audit | this document |
| 26 | Next physical campaign | `experiments/hardware/proposed/next-campaign.md` |

Deliverable 8 is explicitly deferred, not fabricated: the external D2 recovery state and fail-closed
H7-P lock prevent a verified observation interval. Offline work proceeded as the assignment requires.

## 5. Publication state

- Branch is ready to push and open as a public PR against `main`.
- No merge, tag or release is created.
- The Phase II-C PR #2 remains open and unmerged at its own owner review gate.
- The live-device boundary is unchanged: no contact, configuration change, module load, register
  write or FOE write occurred.

## 6. Residual risks

- EdgeOS 3.0.1's actual offload enablement and interface remain unknown.
- MT7621 IPv6, QoS, accounting and cache capabilities remain unresolved or uncertain.
- Actual table/entry size, hash and collision behavior are unknown.
- Any future live experiment still requires the coexistence resume gate, a fresh baseline, explicit
  authorization and a recoverable device for R3/R4.
