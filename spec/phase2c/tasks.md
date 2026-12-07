# Phase II-C tasks

Each task ends with a verification gate. A failed gate is fixed before the next task. Checkpoint
commits are signed.

## T1 — Root-cause replay

- [ ] Load the immutable Phase II-B Linux-surrogate and observation-environment artifacts.
- [ ] Replay each row through the frozen learner; record candidate segmentations, method counts,
      thresholds, disagreements and final reasons.
- [ ] Explain or bound the 6 ms step miss, the stateful token-bucket miss, the negative-control false
      positive, the three synthetic over-splitting failures, the missing-observation effect and the
      ensemble-policy interaction.
- [ ] Add minimal reproducing tests under `tests/test_phase2c_diagnosis.py`.
- [ ] Write `analysis/phase2c-root-cause.md`.

**Gate:** `pytest tests/test_phase2c_diagnosis.py -q`; every claimed cause has a reproducer or is
explicitly bounded.

## T2 — Literature review and ADR

- [ ] Focused review of robust change detection, dependence-aware resampling, multiple change
      points, heavy tails, missingness and step-versus-trend discrimination.
- [ ] Write `research/literature/phase2c-review.md`.
- [ ] Write `docs/adr/0003-phase2c-methodology.md` selecting the simplest adequate methods and
      stating failure conditions.

**Gate:** `pytest tests/test_docs.py -q`; every method in the design is justified or rejected.

## T3 — Versioned contract

- [ ] Implement `contract.py` with `phase2c-v1` Level 1–5 result types and JSON serialisation.
- [ ] Add tests for valid outcomes, abstentions, versioning and architecture refusal.

**Gate:** `pytest tests/test_phase2c_contract.py -q`.

## T4 — Dependence-aware statistics

- [ ] Implement robust median/MAD, moving-block bootstrap, block permutation and Wilson intervals.
- [ ] Add property-style tests on null calibration and block preservation.

**Gate:** `pytest tests/test_phase2c_stats.py -q`; null false-positive rate is within its stated
simulation interval.

## T5 — Level 1–2 detector

- [ ] Implement observation validation, robust change detection, effect size and shape
      classification.
- [ ] Add tests for stable, step, trend, transient, distributional, recurring, multiple and
      insufficient cases.

**Gate:** `pytest tests/test_phase2c_detector.py -q`.

## T6 — Level 3–5 behaviour and attribution

- [ ] Implement recurrence/persistence inference and the attribution policy.
- [ ] Enforce that Level 5 is always refused and that no DUT attribution occurs without apparatus
      control.

**Gate:** `pytest tests/test_phase2c_attribution.py -q`.

## T7 — Benchmarks

- [ ] Implement the frozen Phase II-B baseline, always-inconclusive, always-change, simple robust
      location-change and PELT comparators.
- [ ] Implement trial-level scoring and uncertainty reporting.

**Gate:** `pytest tests/test_phase2c_benchmarks.py -q`.

## T8 — Development dataset and calibration

- [ ] Generate new synthetic scenarios with randomized transition positions and effect sizes.
- [ ] Run new isolated Linux namespace/veth development scenarios.
- [ ] Document every tuned parameter and the calibration result.

**Gate:** development run completes; manifest `dirty:false`; no `fa-` namespace remains.

## T9 — Freeze

- [ ] Freeze `phase2c-v1` implementation, thresholds, scoring, exclusion rules, budgets and
      acceptance criteria.
- [ ] Commit `docs/phase2c/freeze.md` with the implementation hash and artifact identities.

**Gate:** `git status` clean; freeze commit signed.

## T10 — Confirmatory evaluation

- [ ] Obtain independently specified scenarios from a separate agent context.
- [ ] Store the specification after the freeze; record leakage risks.
- [ ] Run the frozen learner once on the confirmatory dataset.
- [ ] Report results with uncertainty, including failures.

**Gate:** result artifact and manifest committed; no tuning after the freeze.

## T11 — Detection-limit assessment

- [ ] Evaluate effect sizes around the Phase II-B 33.3–50 µs region with null trials.
- [ ] Report detection probability under stated sample sizes, loads, noise and procedures.
- [ ] State budget limitations.

**Gate:** artifact committed with provenance; no universal threshold claimed.

## T12 — Manuscript, audit and PR

- [ ] Add the Phase II-C method, results, uncertainty and negative findings to the manuscript.
- [ ] Update `docs/phase2c/continuation.md` and the roadmap.
- [ ] Run full regression, lint, data validation, manuscript build and publication audit.
- [ ] Open a public Phase II-C pull request; do not merge.

**Gate:** all checks green; PR open at the owner review gate.
