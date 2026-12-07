# Phase II-C benchmark comparison and detection-limit assessment

**Status:** development comparison plus the failed withheld evaluation. No qualification is claimed.

## 1. Benchmark comparison

Development suite: 23 synthetic scenarios (19 positives, 4 stable negatives). Confirmatory suite:
90 withheld scenarios (20 positives, 60 stable negatives, 10 ambiguous/insufficient). The development
numbers are tuned on the development set; the confirmatory numbers are the one-shot result from
`analysis/phase2c-confirmatory.md`.

| Learner | Development sensitivity | Development FPR | Development shape | Confirmatory sensitivity | Confirmatory FPR |
|---|---|---|---|---|---|
| **phase2c-v1** | **1.000 (19/19)** | **0.000 (0/4)** | **0.632** | **0.850 (17/20)** | **0.150 (9/60)** |
| frozen Phase II-B | 0.158 (3/19) | 0.000 (0/4) | 0.000 | not run | not run |
| always-inconclusive | 0.000 | 0.000 | — | not run | not run |
| always-change | 1.000 | 1.000 (4/4) | 0.000 | not run | not run |
| simple median detector | 0.790 (15/19) | 0.000 (0/4) | 0.400 | not run | not run |
| PELT mean-change | 0.842 (16/19) | 0.000 (0/4) | 0.000 | not run | not run |

The development improvement did **not** replicate on the withheld set. The confirmatory sensitivity
interval is [0.640, 0.948] and the false-positive interval is [0.081, 0.261]; both miss the frozen
targets. The simple median detector and PELT were close to the corrected learner on development, so
the data do not establish that the more complicated method is superior. The frozen Phase II-B learner
abstained on most development scenarios.

A confirmatory run of the baselines was not executed within the phase budget. The development
comparison is therefore descriptive, not a confirmatory benchmark.

## 2. Detection-limit assessment

No new dedicated power curve was established. The confirmatory set contains 20 positives with varied
effect sizes, lengths, noise levels and transition positions; it is a qualification set, not a
designed effect-size sweep. Its per-effect-size cells are too small to estimate detection probability
with useful uncertainty.

The only empirical detection-limit result remains the Phase II-B veth study: a 50 µs shift was the
smallest tested effect detected with ten trials per condition; the prospective planning MDE was
33.3 µs under stated assumptions; effects below 50 µs were untested. That result is specific to the
software-timestamp veth environment. It is not a universal threshold and must not be transferred to
physical Ethernet, the ER-X, the MT7621 or any other apparatus.

**Budget limitation:** the available confirmatory budget could not establish a reliable power curve.
This is reported as a limitation, not filled with a point estimate.

## 3. Conclusion

The Phase II-C methodology does not meet its prospective acceptance criteria on the withheld set. It
shows no confirmed advantage over simpler baselines. The negative result is preserved. A future
version would need a new freeze and a new withheld evaluation; the current result may not be revised
retrospectively.
