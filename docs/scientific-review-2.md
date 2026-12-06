# Second scientific review and response

**Review type:** independent scientific-validity review in an isolated review subagent, not a
human peer review.
**Reviewed tree:** the Phase I package at HEAD `3a30623` (the scientific content was unchanged by
the subsequent history/publication-record commits).
**Review focus:** scientific validity rather than software correctness: circular validation,
hypothesis-class dependence, finite-pool limitations, observation uncertainty, misspecification,
state-space explosion, reset assumptions, temporal nondeterminism, statistical confidence,
observational equivalence, structural identifiability and selection bias.
**Outcome:** the review found real overclaims. They are corrected in the registry, analysis,
schemas, README and experiment specification. Publication was not performed before these
corrections.

## 1. The four achievements are not interchangeable

The review required the project to distinguish:

| Achievement | Phase I status |
|---|---|
| 1. Identify a member of a predefined hypothesis class | Demonstrated on a co-designed synthetic DUT with an oracle-informed pool. |
| 2. Learn an observationally equivalent behavioural model | Demonstrated on a bounded synthetic L\* domain. |
| 3. Predict previously unseen behaviour | Partially demonstrated on synthetic held-out sequences only. |
| 4. Identify the actual physical implementation | **Not attempted. No physical experiment has been executed.** |

The corrected analysis and registry now use these distinctions explicitly. The synthetic DUT's
`forwarded_hardware`/`forwarded_software` outputs are **oracle path labels**, not external
measurements. A physical Track A experiment must infer a path class from egress, timing and state
history.

## 2. Blocking findings and corrections

| Review finding | Correction |
|---|---|
| The path-class oracle was treated as an external observation; the schema and analysis called it externally observable. | Added `path_class_source`, `observer_id` and `uncertainty` to `Observation` and the observation schema. The synthetic DUT marks outcomes `oracle`; README, analysis, synthetic README and H-009 now state that physical path class must be inferred. |
| H-010 was marked `synthetic-supported` on the basis of deliberate pool exclusions. | H-010 is now `synthetic-inconclusive`. The SRv6 and capacity results are described as **pool-limited ambiguity**, not unidentifiability. |
| H-014 was marked `synthetic-supported` although the synthetic DUT has only an allowlist and no protocol-semantics layer. | H-014 is now `synthetic-inconclusive`. The analysis says the synthetic model cannot separate semantic drops from implementation limits. |
| “Exact match to the hidden configuration” overstated what was inferred. | Analysis now says the result is exact on **10 free parameters**; four are class-fixed and five DUT fields are unrepresented. |
| `synthetic-supported` statuses for H-001–H-008, H-013, H-015 and H-019 conflated class-member recovery with physical support. | Added the status `synthetic-class-member-recovered` for co-designed design/class recovery. Physical hypotheses remain untested. H-017 remains `synthetic-supported` only as a methodological caution. |
| The candidate pool is oracle-informed, but the analysis did not disclose it. | Disclosed in the analysis, synthetic README, README and `EXP-MODEL-001`. Exact recovery is conditional on the co-designed pool. An oracle-blind/random pool remains future work. |
| “Model misspecification is detectable” was too general. | Scoped to **this injected, witness-backed** payload-dependent misspecification. General detection is not claimed; validation only runs when one hypothesis remains and the witness was in the pool. |
| L\* 150/150 held-out results overlapped the depth-3 equivalence test and lacked uncertainty. | Held-out lengths are now 4–8, disjoint from the exhaustive depth-3 test. The analysis reports 150/150 with a rule-of-three one-sided 95% lower bound of 98%; seed 0 is disclosed and cross-seed validation is planned. |
| The registry promised five seeds but the committed run used one; the rule learner ignores the seed. | `EXP-MODEL-001` now documents one deterministic rule-learner run (seed-independent) and one L\* seed (0); cross-seed validation is assigned to `EXP-MODEL-002`. |
| “Hash/bucket structure was identified” ignored the shared assumed hash and chosen pairs. | Corrected to “bucket count under the assumed FNV-1a hash and chosen flow pairs”; no general hash-structure claim. |
| Synthetic status changes were not traceable through the canonical experiment graph. | Added `EXP-MODEL-001` to the affected hypotheses and expanded its `hypothesis_ids`; added a traceability test requiring synthetic-class-member statuses to cite the executed synthetic experiment. |
| The observation schema could not represent measured versus inferred provenance or uncertainty. | Added `path_class_source`, `observer_id` and `uncertainty`; documented that synthetic path labels are oracle labels. |

## 3. Should-fix findings and corrections

- **Oracle-informed pool:** disclosed in all relevant documents. The project does not claim
  oracle-blind recovery. A random/oracle-blind pool is a planned stronger test, not a completed
  result.
- **Misspecification generality:** scoped to the injected witness-backed case in the analysis,
  `synthetic-evidence.md` and `EXP-MODEL-001`.
- **L\* independence and uncertainty:** held-out minimum length raised to 4; rule-of-three lower
  bound reported; seed scope documented.
- **Seed claims:** registry amended; cross-seed work is planned.
- **Hash claim:** scoped to the assumed FNV-1a hash and chosen pairs.
- **Traceability:** machine-readable status-to-experiment mapping added; test added.
- **Observation uncertainty:** provenance fields added; physical calibration remains future work.

## 4. Nits addressed

- `data/synthetic/scenarios/hash.json` description now says one slot per bucket, matching
  `bucket_capacity=1`.
- The publication-readiness manifest reference was updated from the stale `ba994db` to the current
  generated code commit and is refreshed after corrections.
- L\* manifests now record a non-zero `observation_count`.
- `result_hash` is described as a record-integrity hash computed before the manifest key is added,
  not as a bit-for-bit reproduction check.
- ADR 0002 now says L\* checks **rule-class** circularity only; the synthetic model-family
  circularity remains.
- The synthetic README now scopes overclaim tests to the synthetic article, not a physical device.

## 5. What the review judged as holding up

- The MT7621 inventory carefully separates documented, source-derived, hypothesised and unknown
  claims and refuses silicon attribution.
- The literature review and gap analysis are provisional and self-limiting.
- The limitations document covers observational equivalence, finite classes/pools, reset
  assumptions, nondeterminism and synthetic circularity.
- The measurement plan has a strong accuracy-language table and distinguishes device from apparatus
  limits.
- The synthetic results are internally consistent with the committed manifests, and the documents
  repeatedly state that no physical evidence exists.

## 6. Remaining limitations

- No oracle-blind/random-pool evaluation has been completed.
- Cross-seed L\* validation is planned, not executed.
- No physical path-class measurement exists; the synthetic oracle labels are not measurements.
- The synthetic DUT and learner share a model family; misspecification detection is
  witness-dependent.
- The physical hypotheses remain untested.
- The independent review was an isolated software-agent review, not a human peer review.
- Publication still requires the owner publication gate and the publication-readiness checks.

## 7. Related documents

- [`../analysis/phase1-synthetic-results.md`](../analysis/phase1-synthetic-results.md)
- [`../research/hypotheses/registry.yaml`](../research/hypotheses/registry.yaml)
- [`../research/hypotheses/synthetic-evidence.md`](../research/hypotheses/synthetic-evidence.md)
- [`../experiments/specifications/registry.yaml`](../experiments/specifications/registry.yaml)
- [`publication-readiness.md`](publication-readiness.md)
- [`publication-record.md`](publication-record.md)
