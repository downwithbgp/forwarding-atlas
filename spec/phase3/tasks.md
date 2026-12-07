# Phase III tasks

## Checkpoint status (2026-12-07)

- P3-T1–P3-T23 and P3-T25–P3-T28: **done** (verified; see the commit history and audit record).
- P3-T24 live reconnaissance: **deferred** under the coexistence gate.
- P3-T25 final review and P3-T27 audit: **done** (see `docs/phase3/review.md` and `docs/phase3/audit.md`).

**Status legend:** `done` — artifact committed and verified; `in progress` — being written in this
session; `pending` — not yet started; `deferred` — blocked by a gate, with the reason recorded.

## P3-T1 — Branch and Phase II-C relationship

- **Status:** done.
- **Artifact:** `docs/phase3/relationship.md`.
- **Verification:** branch based on `e137f25`; signed commit `f5bf128`; Phase II-C PR #2 remains open.

## P3-T2 — Revised charter and evidence taxonomy

- **Status:** done.
- **Artifacts:** `research/silicon-discovery/charter.md`,
  `research/silicon-discovery/evidence-taxonomy.md`.
- **Verification:** every substantive claim in later artifacts cites a label and status.

## P3-T3 — Coexistence assessment

- **Status:** done.
- **Artifact:** `research/silicon-discovery/coexistence-assessment.md`.
- **Verification:** local records identified; no router contact; deferred live gate explicit.

## P3-T4 — Source corpus index

- **Status:** done.
- **Artifact:** `research/silicon-discovery/source-corpus.md`.
- **Verification:** pinned repository/commit/path/hash for every source; licences recorded.

## P3-T5 — Driver-lineage map

- **Status:** done.
- **Artifact:** `platforms/mediatek/mt7621/driver-lineages.md`.
- **Verification:** upstream 4.14.54 vs vendor 4.14.54 vs modern upstream vs OpenWrt/LEDE lineages
  distinguished; copied ancestry traced.

## P3-T6 — Silicon applicability matrix

- **Status:** done.
- **Artifacts:** `platforms/mediatek/mt7621/silicon-applicability.yaml`,
  `schemas/silicon-applicability.schema.json`.
- **Verification:** per-feature MT7621 evidence for/against; MT7623/MT7620 shared definitions not
  promoted.

## P3-T7 — Acceleration architecture model

- **Status:** done.
- **Artifact:** `platforms/mediatek/mt7621/architecture-acceleration.md`.
- **Verification:** FE, PPE/FOE, QDMA/PDMA, switch, GMAC, PSE, CPU exception paths and ownership
  boundaries labelled; uncertain connections marked.

## P3-T8 — EdgeOS offload implementation inventory

- **Status:** done.
- **Artifact:** `platforms/mediatek/mt7621/edgeos-offload.md`.
- **Verification:** vendor `mtk_offload.c`/`mtk_offload.h`/`soc_mt7621.c`/`gsw_mt7621.c` findings,
  UBNT-specific code and compile-time gates separated; no claim about uninspected firmware.

## P3-T9 — Register atlas

- **Status:** done.
- **Artifacts:** `platforms/mediatek/mt7621/registers.yaml`,
  `schemas/register-atlas.schema.json`.
- **Verification:** every offset has a base; vendor and upstream offsets not mixed; conflicts
  preserved.

## P3-T10 — FOE atlas

- **Status:** done.
- **Artifact:** `platforms/mediatek/mt7621/foe.md`.
- **Verification:** entry formats, states, aging, hashing, collision, lookup and unsupported
  combinations documented with evidence. Capture the MT7621 boundary-entry reservation (upstream
  skips 12/25/38/51/76/89/102 in every 128-entry block; verify the vendor set) and the
  `act_dp` / `iblk2.dp` (PSE/GSW/GMAC/PPE/QDMA/DROP) cases as worked "field defined vs used" and
  switch-vs-PPE examples.

## P3-T11 — Offline FOE codec

- **Status:** done.
- **Artifacts:** `tools/foe_codec.py`, tests.
- **Verification:** explicit provenance-based format (not a silicon-generation claim), field and
  endianness rules, validation, round-trip, unknown-bit preservation, no write backend. Support the
  local `hnat-sdk-v1-64` and upstream `mtk-v1-80` layouts; defer v2/v3 for lack of MT7621 evidence.

## P3-T12 — Hardware primitive catalog

- **Status:** done.
- **Artifacts:** `platforms/mediatek/mt7621/primitives.yaml`,
  `schemas/hardware-primitive.schema.json`.
- **Verification:** parsing, matching, transformation, dispatch, state; evidence and support status;
  unsupported/unknowns separated.

## P3-T13 — Discrepancy analysis

- **Status:** done.
- **Artifact:** `platforms/mediatek/mt7621/discrepancies.md`.
- **Verification:** driver vs driver, generation vs generation, field vs use, vendor vs upstream,
  compile-time gates; false leads preserved.

## P3-T14 — Ranked capability ledger

- **Status:** done.
- **Artifacts:** `research/silicon-discovery/capability-ledger.yaml`,
  `schemas/capability-ledger.schema.json`.
- **Verification:** stable IDs, evidence, competing explanations, applicability, risk, next action;
  lifecycle transitions supported.

## P3-T15 — Strongest-candidate deep dives

- **Status:** done.
- **Artifact:** `research/silicon-discovery/candidates.md`.
- **Verification:** mechanism, source evidence, competing explanations, falsifiable experiment.

## P3-T16 — Hardware QoS feasibility assessment

- **Status:** done.
- **Artifact:** `research/silicon-discovery/qos-feasibility.md`.
- **Verification:** MT7621 vs MT7623 gating resolved as far as evidence allows; queue selection vs
  shaping/policing/metering distinguished; IPv6 coexistence discussed.

## P3-T17 — IPv6 proactive forwarding feasibility

- **Status:** done.
- **Artifact:** `research/silicon-discovery/ipv6-proactive-feasibility.md`.
- **Verification:** unidirectional/persistent state, route/neighbour dependency, aging, safety and
  falsifiable experiment.

## P3-T18 — Integration memos

- **Status:** done.
- **Artifact:** `research/silicon-discovery/integration-opportunities.md`.
- **Verification:** read-only inspection of EVPN, VXLAN, SRv6 and SADR; no cross-project modification.

## P3-T19 — Experimental programming model

- **Status:** done.
- **Artifact:** `research/silicon-discovery/programming-model.md`.
- **Verification:** constrained match-action IR, hardware-required/preferred/fallback/unsupported/
  unknown semantics, no silent fallback.

## P3-T20 — Capability-validation prototype

- **Status:** done.
- **Artifacts:** `tools/capability_validate.py`, tests.
- **Verification:** representable/unknown/rejected answers; unknown never treated as supported.

## P3-T21 — Future exploration apparatus

- **Status:** done.
- **Artifact:** `experiments/hardware/proposed/apparatus.md`.
- **Verification:** R0–R5, equipment, isolation, recovery; no R1–R5 execution.

## P3-T22 — Safety and recovery plan

- **Status:** done.
- **Artifact:** `experiments/hardware/safety/phase3-plan.md`.
- **Verification:** abort conditions, rollback, forbidden register classes, isolation limits.

## P3-T23 — Hardware-execution verification methodology

- **Status:** done.
- **Artifact:** `research/silicon-discovery/hardware-execution-verification.md`.
- **Verification:** positive/negative controls, counters, exceptions, hardware on/off controls,
  alternative explanations.

## P3-T24 — Live read-only reconnaissance

- **Status:** deferred.
- **Reason:** external D2 `RECOVERY_REQUIRED` state and fail-closed H7-P lock; no verified observation
  interval. See `coexistence-assessment.md`.
- **Artifact:** `research/silicon-discovery/live-reconnaissance.md` (deferred status; no fabricated
  data).

## P3-T25 — Independent technical review

- **Status:** done.
- **Artifact:** `docs/phase3/review.md` (findings and dispositions).
- **Verification:** cross-generation, register bases, endianness, FOE layout, switch/PPE, licensing,
  safety, disclosure.

## P3-T26 — Next physical campaign proposal

- **Status:** done.
- **Artifact:** `experiments/hardware/proposed/next-campaign.md`.
- **Verification:** exact envelope, expected observation, falsification, prerequisites, recovery,
  owner authorization.

## P3-T27 — Regression, provenance and publication audit

- **Status:** done.
- **Artifact:** `docs/phase3/audit.md`.
- **Verification:** pytest, Ruff, data validation, docs links, no private identifiers, signed commits,
  PR opened without merge.

## P3-T28 — Platform index and open-question reconciliation

- **Status:** done.
- **Artifacts:** `platforms/mediatek/mt7621/README.md`, `open-questions.md`.
- **Verification:** new Phase III artifacts are indexed; resolved questions are marked; the Phase I
  record is retained and the new `architecture-acceleration.md`/`source-corpus.md` relationship is
  stated.

## Artifact-to-task mapping

The authoritative artifact-to-task-to-requirement table is
[`requirements.md`](requirements.md) section 6.

## Risk tiers

Phase III uses the owner assignment's R0–R5 labels. R0–R2 map to the existing gate's R0–R2; the
assignment's R3 and R4 fall under the existing R3 high-risk gate, with an additional field-class
envelope for R4; R5 requires a separate installation and recovery qualification. See
[`requirements.md`](requirements.md) section 7. No R1–R5 experiment is executed in this phase.

## Gates

- **G1:** no live contact until the coexistence resume gate is satisfied.
- **G2:** no MT7621 claim without generation evidence.
- **G3:** no FOE codec without round-trip and invalid-input tests.
- **G4:** no capability ledger entry without competing explanations and a next action.
- **G5:** no merge, tag or release; owner review gate.
