# Phase II-C freeze record

**Status:** FROZEN for confirmatory execution. The confirmatory dataset has **not** been generated or
accessed. This record does not claim qualification.
**Branch:** `phase2c/real-data-inference`
**Freeze base:** `24e64fc` (development calibration); core implementation `5f24d57`.
**Contract version:** `phase2c-v1`.

## 1. Frozen learner and configuration

The learner is the `phase2c` package at the freeze base. The frozen defaults are in
`src/forwarding_atlas/phase2c/protocol.py`:

| Parameter | Frozen value |
|---|---|
| family-wise alpha | 0.01 |
| minimum segment | 12 observations |
| minimum delivered observations | 24 |
| maximum loss fraction | 0.50 |
| minimum relative effect | 0.15 |
| minimum absolute effect | 5,000 ns |
| maximum changes | 4 |
| block permutation trials | 200 |
| bootstrap resamples | 200 |
| block length | cube root of n, clipped to 4–24 |
| scale-change rule | MAD ratio ≥ 2.5, ≥ 20 observations per side |
| transient rule | middle-segment departure ≥ 30 % of outer baseline |

Levels 1–5 are those defined in `phase2c-v1`. Level 5 is always refused. Level 4 may attribute to the
DUT only when the apparatus is controlled and the DUT changed.

## 2. Scoring rules

- The unit is the independent scenario trial, never the packet.
- Positive controls are predefined by scenario kind and expected Level 1 status.
- Negative controls are stable trials of the same length and loss distribution.
- Abstention (`insufficient_evidence` or `invalid_observation_conditions`) is scored separately, not
  as a negative-control success.
- Metrics: sensitivity, specificity, false-positive rate, abstention rate, detection coverage,
  conditional sensitivity, shape accuracy, unsupported DUT attribution, computational cost.
- Sensitivity and false-positive rates carry Wilson 95 % intervals. No qualification is based on a
  point estimate alone.
- Architecture claims are counted as unsupported if Level 5 is ever licensed.

## 3. Exclusion and stopping rules

- Invalid or insufficient scenarios are excluded from sensitivity/FPR denominators but reported.
- No scenario may be excluded after seeing its result.
- A failed confirmatory evaluation is reported as a failure; it is not repaired by tuning.
- A change to any frozen parameter creates a new contract version and requires a new confirmatory
  evaluation.

## 4. Confirmatory budgets

- Synthetic confirmatory set: at least 20 positive controls, 60 stable negative controls, and 10
  deliberately ambiguous/insufficient cases. The 60 negatives are required to make a 5 % target
  meaningful with a useful upper confidence bound.
- Real software-surrogate confirmatory set: a separate, smaller budget may be run only if the
  isolated namespace apparatus is available. It is not a substitute for the synthetic set and must be
  reported separately.
- No production ER-X contact, physical experiment, hardware purchase or production change is
  authorized.

## 5. Acceptance criteria

These are prospective engineering targets, not established scientific thresholds:

- sensitivity ≥ 0.90 on predefined positive controls;
- false-positive rate ≤ 0.05 on predefined stable negative controls;
- improvement over the frozen Phase II-B learner and the trivial baselines;
- appropriate abstention on deliberately unidentifiable or insufficient cases;
- no unsupported physical/architectural claim;
- reproducible results with clean provenance.

The confidence intervals, not only the point estimates, are part of the acceptance decision.

## 6. Dataset separation and leakage

| Class | Identity | Status at freeze |
|---|---|---|
| A — historical regression | Phase II-B artifacts | used for diagnosis only |
| B — development | synthetic development suite | used for tuning; `analysis/phase2c-development.md` |
| C — confirmatory | not generated | must be created after this freeze |

The confirmatory specification must be created after this freeze, ideally by an independent agent
context that sees the contract and acceptance criteria but not the learner internals. Residual
leakage risks — same repository, same host, public protocol — must be recorded. No adversarial
isolation is claimed.

## 7. Known limitation at freeze

Development shape accuracy is 12/19. A monotone multi-step series can be labelled `gradual_trend`
rather than `multiple`, and some correlated or heavy-tailed shapes remain unresolved. Level 1
detection is tested separately. This limitation is frozen with the learner; it is not a reason to
change the scoring rules after confirmatory data are seen.

## 8. Next action

Generate the withheld confirmatory specification from this freeze, run the frozen learner once, and
commit the resulting artifact and manifest. Then run the benchmark/detection-limit report, update the
manuscript and continuation, run the full audit, and open the Phase II-C pull request. Do not merge.
