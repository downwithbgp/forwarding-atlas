# Phase II-C continuation record

**Purpose:** durable handoff for the real-data inference qualification. Update after every verified
milestone.

## 1. Position

- Repository: `forwarding-atlas`
- Branch: `phase2c/real-data-inference`
- Base: accepted Phase II-B `main` `e137f25e14f0a322b32652960ba72b89420f58e9`
- Accepted Phase II-B merge: `c703d2ce5f757a021d49e444d241066111ef48d5`
- Phase II-B closure record: [`../phase2b/closure-record.md`](../phase2b/closure-record.md)
- Working tree: clean at branch creation.
- No production ER-X contact, physical experiment, purchase, tag or release is authorized.

## 2. Mission

Determine whether observable changes and behavioural patterns in real packet-forwarding systems can
be inferred reliably without oracle labels. Prioritise diagnosis, statistical validity,
interpretability and independent evaluation. A rigorous negative result is acceptable.

## 3. Dataset classes

| Class | Identity | Use |
|---|---|---|
| A — historical regression | Immutable Phase II-B artifacts | Diagnosis and regression only; not independent validation |
| B — development | New synthetic + new isolated namespace/veth runs | Development and calibration; document tuning |
| C — confirmatory | Independently specified scenarios, frozen before access | One-shot evaluation; no tuning |

The Phase II-B Linux surrogate is **Class A**. Its outcomes are known; it cannot confirm the
corrected learner.

## 4. Current state

- Requirements: [`../../spec/phase2c/requirements.md`](../../spec/phase2c/requirements.md)
- Design: [`../../spec/phase2c/design.md`](../../spec/phase2c/design.md)
- Tasks: [`../../spec/phase2c/tasks.md`](../../spec/phase2c/tasks.md)
- T1 root-cause analysis: complete — [`../../analysis/phase2c-root-cause.md`](../../analysis/phase2c-root-cause.md),
  with deterministic reproducers in `tests/test_phase2c_diagnosis.py`.
- Provenance finding: the committed Linux-surrogate artifact is summary-only; raw packet traces were
  not retained. Phase II-C must persist raw observations and block identifiers.
- T2 literature review and ADR: complete — [`../../research/literature/phase2c-review.md`](../../research/literature/phase2c-review.md),
  [`../adr/0003-phase2c-methodology.md`](../adr/0003-phase2c-methodology.md).
- T3-T7 implementation: complete at `5f24d57` — `phase2c-v1` contract, robust statistics, detector,
  attribution, benchmarks, development scenarios and trial-level scoring. `tests/test_phase2c_core.py`
  passes; Ruff and formatting are clean.
- Known limitation: a monotone multi-step series can currently be labelled a trend, and some dependent
  or very heavy-tailed cases have unresolved shape classification. Level 1 change detection is tested
  separately from shape accuracy.
- T8 development calibration: complete — [`../../analysis/phase2c-development.md`](../../analysis/phase2c-development.md), commit `24e64fc`.
- T9 freeze: complete — [`freeze.md`](freeze.md), commit `a128866`.
- T10 confirmatory evaluation: complete and **FAILED** — spec `2c10175`, result `3da2480`;
  sensitivity 0.85 [0.64, 0.95], false-positive rate 0.15 [0.08, 0.26]; both targets missed.
- T11 benchmarks/detection limits: complete — [`../../analysis/phase2c-benchmarks.md`](../../analysis/phase2c-benchmarks.md), commit `a65c601`;
  no power curve established.
- T12 manuscript, audit and PR: complete — PR #2 is open at
  https://github.com/downwithbgp/forwarding-atlas/pull/2 and is not merged.
- Closure review: complete — [`closure-review.md`](closure-review.md). It preserves the frozen result,
  records that no independent confirmatory real-packet qualification was completed, records that the
  confirmatory baseline learners were not run, and explains that the aggregate abstention rate is
  structurally limited. The result artifact and learner are unchanged.

## 5. Standing constraints

- Layer 5 architecture attribution is always refused in `phase2c-v1`.
- Level 4 must not attribute a change to the DUT without apparatus control.
- The replication unit is the trial or contiguous block, not the packet.
- Do not modify historical observations, predictions, criteria or outcomes.
- Freeze before confirmatory access; a failed confirmatory result is preserved.
- Keep synthetic, software-surrogate and physical claims separate.
- No physical component, hardware acceleration or forwarding implementation may be inferred from
  statistical segmentation.
