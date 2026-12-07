# Phase III requirements — MT7621 silicon discovery

**Slug:** `phase3`
**Branch:** `phase3/mt7621-silicon-discovery`
**Base:** accepted `main` at `e137f25e14f0a322b32652960ba72b89420f58e9`
**Owner assignment:** Phase III MT7621 Silicon Capability Discovery and Experimental Programmability
(2026-12-07).

## 1. Objective

Determine what network-processing operations the MT7621 acceleration subsystem physically
implements, which are artificially restricted by existing software, which are undocumented or
dormant, and which combinations could produce useful new forwarding functionality. The primary
success measure is additional useful networking functionality executed in silicon, not generic CPU
throughput or document count.

## 2. Mandatory constraints

| ID | Requirement |
|---|---|
| R-01 | Offline research only. No physical experiment, router configuration change, module load, register write, FOE write, traffic generation, reboot or firmware change. |
| R-02 | No production ER-X contact while the external D2 recovery state is unresolved. Live reconnaissance is deferred. |
| R-03 | Preserve the Phase II-C failed result and its owner review gate. Do not rescue the classifier. |
| R-04 | Separate evidence labels from capability status. Do not attribute a source-defined field to MT7621 without generation evidence. |
| R-05 | Every register offset states its addressing context. Never mix physical addresses, block-relative offsets, virtual mappings, indirect registers and table memory. |
| R-06 | Every FOE layout states entry type, silicon generation, endianness and field widths. Unknown bits are preserved on decode. |
| R-07 | Do not redistribute proprietary firmware, vendor binaries or decompiled code. Keep GPL-derived code separately licensed. |
| R-08 | No competing lock, no modification of another project's coordination files, no assumption that another project's authorization transfers. |
| R-09 | A negative or rejected candidate is retained with the evidence and reason. |
| R-10 | The encoder/validator has no live hardware-write backend. |

## 3. Required evidence artifacts

| ID | Artifact | Acceptance |
|---|---|---|
| A-01 | Revised charter | Mission, scope, evidence taxonomy, silicon-generation discipline, safety/coexistence. |
| A-02 | Phase II-C closure reconciliation | On the Phase II-C branch; preserved result, missing real-packet/baseline claims, abstention limitation. |
| A-03 | Coexistence assessment | Local records inspected; live recon decision and resume gate. |
| A-04 | Source corpus and driver-lineage map | Pinned repositories, commits, paths, licences, lineage relationships. |
| A-05 | Silicon applicability matrix | Machine-readable; per-feature evidence for/against MT7621 and unresolved questions. |
| A-06 | Acceleration architecture model | Blocks, packet/configuration paths, dispatch destinations, ownership boundaries, uncertainty labels. |
| A-07 | EdgeOS offload inventory | What the applicable vendor source actually implements, including vendor-specific and UBNT-specific code. |
| A-08 | Live reconnaissance report | `research/silicon-discovery/live-reconnaissance.md`; deferred with reason; no live data fabricated. |
| A-09 | Register atlas | Base context, width, access, reset/observed values where known, fields, reserved bits, conflicts, confidence. |
| A-10 | FOE entry/lifecycle/lookup atlas | Entry formats, states, aging, hashing, collision, lookup semantics, unsupported combinations. |
| A-11 | Offline FOE codec | Explicit provenance-based format, field/endianness rules, validation, round-trip, reserved-bit preservation, no write backend. |
| A-12 | Hardware primitive catalog | Parsing, matching, transformation, dispatch, state; evidence and support status per primitive. |
| A-13 | Discrepancy analysis | Driver vs driver, generation vs generation, field defined vs field used, vendor vs upstream. |
| A-14 | Ranked capability ledger | Stable IDs, evidence, competing explanations, applicability, risk, next discriminating action. |
| A-15 | Strongest-candidate deep dives | Mechanism, source evidence, competing explanations, falsifiable experiment. |
| A-16 | Hardware QoS feasibility | MT7621 vs MT7623 gating; queue selection vs full QoS; coexistence with IPv6. |
| A-17 | IPv6 proactive forwarding feasibility | Unidirectional/persistent state, route/neighbour dependency, safety. |
| A-18 | Integration memos | EVPN, VXLAN, SRv6, SADR; read-only inspection; no cross-project modification. |
| A-19 | Experimental programming model | Constrained match-action IR, support/unknown/reject semantics, no silent software fallback. |
| A-20 | Capability-validation prototype | Deterministic offline solver/validator with tests, if justified. |
| A-21 | Future exploration apparatus | R0–R5 categories, equipment, isolation, recovery. |
| A-22 | Safety and recovery plan | Abort conditions, rollback, unknown-field envelope, no R1–R5 execution. |
| A-23 | Hardware-execution verification methodology | Controls, counters, instrumentation, alternative explanations. |
| A-24 | Independent technical review | `docs/phase3/review.md`; cross-generation, base/endianness, FOE layout, licensing, safety, disclosure. |
| A-25 | Regression/provenance/publication audit | `docs/phase3/audit.md`; tests, links, schemas, signatures, sanitisation. |
| A-26 | Proposed next physical campaign | Exact envelope, expected observation, falsification, recovery, owner authorization. |
| A-27 | Platform index reconciliation | New Phase III artifacts indexed; resolved/deferred questions marked; Phase I record retained. |

## 4. Acceptance gates

1. **Evidence gate:** every substantive silicon claim carries an evidence label and a capability
   status; no source-derived field is presented as an MT7621 fact without generation evidence.
2. **Reproduction gate:** codec and validator tests pass; schemas validate; docs links resolve.
3. **Safety gate:** no live contact, no mutation, no competing lock; deferred live work is explicit.
4. **Licensing gate:** no proprietary binary or decompiled code is committed; provenance is recorded.
5. **Review gate:** an independent review is performed and its findings are either fixed or preserved
   as disagreements.
6. **Owner gate:** no merge, tag or release; the PR stops for owner review.

## 5. Explicit non-goals

- Proving that the MT7621 has any particular undocumented capability by assertion.
- Treating MT7623-only code as MT7621 evidence.
- Treating upstream Linux behaviour as EdgeOS behaviour.
- Producing a superficial list of speculative ideas without a mechanism and a falsification test.
- Executing R1–R5 experiments.

## 6. Artifact-to-task mapping

| Requirement | Task | Primary artifact |
|---|---|---|
| A-01 | P3-T2 | `research/silicon-discovery/charter.md` |
| A-02 | P3-T1 | `docs/phase2c/closure-review.md` on the Phase II-C branch, referenced by `docs/phase3/relationship.md` |
| A-03 | P3-T3 | `research/silicon-discovery/coexistence-assessment.md` |
| A-04 | P3-T4, P3-T5 | `research/silicon-discovery/source-corpus.md`, `platforms/mediatek/mt7621/driver-lineages.md` |
| A-05 | P3-T6 | `platforms/mediatek/mt7621/silicon-applicability.yaml` |
| A-06 | P3-T7 | `platforms/mediatek/mt7621/architecture-acceleration.md` |
| A-07 | P3-T8 | `platforms/mediatek/mt7621/edgeos-offload.md` |
| A-08 | P3-T24 | `research/silicon-discovery/live-reconnaissance.md` (deferred) |
| A-09 | P3-T9 | `platforms/mediatek/mt7621/registers.yaml` |
| A-10 | P3-T10 | `platforms/mediatek/mt7621/foe.md` |
| A-11 | P3-T11 | `tools/foe_codec.py` + tests |
| A-12 | P3-T12 | `platforms/mediatek/mt7621/primitives.yaml` |
| A-13 | P3-T13 | `platforms/mediatek/mt7621/discrepancies.md` |
| A-14 | P3-T14 | `research/silicon-discovery/capability-ledger.yaml` |
| A-15 | P3-T15 | `research/silicon-discovery/candidates.md` |
| A-16 | P3-T16 | `research/silicon-discovery/qos-feasibility.md` |
| A-17 | P3-T17 | `research/silicon-discovery/ipv6-proactive-feasibility.md` |
| A-18 | P3-T18 | `research/silicon-discovery/integration-opportunities.md` |
| A-19 | P3-T19 | `research/silicon-discovery/programming-model.md` |
| A-20 | P3-T20 | `tools/capability_validate.py` + tests |
| A-21 | P3-T21 | `experiments/hardware/proposed/apparatus.md` |
| A-22 | P3-T22 | `experiments/hardware/safety/phase3-plan.md` |
| A-23 | P3-T23 | `research/silicon-discovery/hardware-execution-verification.md` |
| A-24 | P3-T25 | `docs/phase3/review.md` |
| A-25 | P3-T27 | `docs/phase3/audit.md` |
| A-26 | P3-T26 | `experiments/hardware/proposed/next-campaign.md` |
| A-27 | P3-T28 | `platforms/mediatek/mt7621/README.md`, `open-questions.md` |

## 7. Risk-tier mapping

The owner assignment uses R0–R5. The existing gate in
[`../../docs/safety/physical-execution-gate.md`](../../docs/safety/physical-execution-gate.md) defines
R0–R3. The mapping is:

| Phase III tier | Existing gate | Additional requirement |
|---|---|---|
| R0 — read-only reconnaissance | R0 | R0-only command manifest; no register/FOE reads. |
| R1 — physically isolated traffic-only | R1 | Bounded traffic, isolation attestation, positive/negative controls. |
| R2 — supported configuration interventions | R2 | Maintenance window, full backup, tested rollback, named owner. |
| R3 — experimental hardware-state programming | R3 | Separate explicit authorization, expendable/recoverable platform, independent recovery. |
| R4 — unknown-field exploration | R3 + field-class envelope | A separate high-risk gate; exclude clock/reset/power/flash/DMA-address/memory-control fields; recoverable or expendable platform. |
| R5 — firmware/driver replacement | Separate installation/recovery programme | Installation qualification, recovery media, independent observer. |

No R1–R5 experiment is executed in this phase.
