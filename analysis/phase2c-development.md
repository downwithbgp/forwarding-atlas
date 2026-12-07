# Phase II-C development calibration

**Status:** development-only result. No confirmatory scenario was generated or accessed. These numbers
are not an independent qualification and are not real-data evidence.

## 1. Development dataset

`src/forwarding_atlas/phase2c/datasets.py` defines 23 seeded synthetic scenarios:

| Kind | Count | Seeds | Expected Level 1 | Expected shape |
|---|---|---|---|---|
| stable | 4 | 0–3 | no change | not applicable |
| step | 4 | 10–13 | change | abrupt step |
| trend | 3 | 20–22 | change | gradual trend |
| transient | 2 | 30–31 | change | transient |
| distributional | 2 | 40–41 | change | distributional |
| recurring | 2 | 50–51 | change | recurring |
| multiple | 2 | 60–61 | change | multiple |
| correlated step | 2 | 70–71 | change | abrupt step |
| loss step | 2 | 80–81 | change | distributional |
| insufficient | 1 | 90 | insufficient evidence | not applicable |
| invalid | 1 | 91 | invalid conditions | not applicable |

The positive scenarios vary effect size, transition position, noise and dependence. The stable and
invalid controls are deliberately simple: four negative trials cannot establish a low false-positive
rate.

## 2. Tuning and calibration choices

All choices were made on this development set and are recorded in `phase2c/protocol.py`:

- family-wise alpha 0.01;
- minimum segment 12; minimum delivered observations 24; maximum loss fraction 0.50;
- minimum relative effect 0.15 and minimum absolute effect 5,000 ns;
- at most four changes; binary segmentation with a BIC-style penalty and block permutation;
- block length roughly the cube root, clipped to 4–24;
- 200 block-permutation trials and 200 bootstrap resamples in the frozen default (the development
  run used 100/100 for runtime; the confirmatory run must use the frozen 200/200);
- scale change accepted only with a median-absolute-deviation ratio ≥ 2.5 and at least 20
  observations per side;
- transient scan accepts a middle segment departing by at least 30 % of the outer baseline;
- recurring classification uses six equal blocks and requires alternating block medians.

The tuning is deliberately conservative. It favours a calibrated Level 1 change decision over a
forced shape or attribution claim.

## 3. Development results

Command: `python tools/phase2c_development.py` (100 permutation/bootstrap resamples for runtime).

| Learner | Sensitivity | FPR | Abstention | Shape accuracy | Unsupported DUT attributions |
|---|---|---|---|---|---|
| **phase2c-v1** | **1.000 (19/19)** | **0.000 (0/4)** | 0.000 | **0.632 (12/19)** | **0** |
| frozen Phase II-B | 0.158 (3/19) | 0.000 (0/4) | 0.760 | 0.000 | 0 |
| always-inconclusive | 0.000 | 0.000 | 0.920 | — | 0 |
| always-change | 1.000 | 1.000 (4/4) | 0.000 | 0.000 | 0 |
| simple median detector | 0.790 (15/19) | 0.000 (0/4) | 0.000 | 0.400 | 0 |
| PELT mean-change | 0.842 (16/19) | 0.000 (0/4) | 0.000 | 0.000 | 0 |

The development set is small and constructed by the same process that tuned the learner. The
sensitivity and false-positive figures are **not** a qualification. The meaningful development
observation is structural: the layered learner separates Level 1 detection from shape, does not
force a change claim, and never made an unsupported DUT attribution on the apparatus-only case.

## 4. Known limitation

Shape accuracy is 12/19. A monotone multi-step series can be labelled `gradual_trend` rather than
`multiple`, and some correlated or heavy-tailed shapes remain unresolved. Level 1 detection is
tested separately from shape accuracy for this reason. The limitation is preserved; it is not tuned
away by changing the expected labels after the run.

## 5. What this does not establish

- It does not qualify the learner on independent or real data.
- It does not establish a 5 % false-positive rate from four negative trials.
- It does not establish a detection limit or a power curve.
- It does not support any physical, hardware or architectural claim.

A confirmatory evaluation with independently specified scenarios and a frozen configuration is
required before any qualification statement.
