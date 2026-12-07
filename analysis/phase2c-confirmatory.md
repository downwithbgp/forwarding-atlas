# Phase II-C confirmatory evaluation

**Verdict: QUALIFICATION FAILED. The failure is preserved.**
**Status:** one-shot evaluation of the frozen `phase2c-v1` learner on a withheld synthetic dataset.
No tuning was performed after the freeze or after seeing these results.

## 1. Identity and protocol

| Item | Value |
|---|---|
| Contract | `phase2c-v1`, frozen at `a128866` |
| Core implementation | `5f24d57` |
| Withheld specification | `spec/phase2c/confirmatory-spec.json`, commit `2c10175` |
| Specification origin | independent subagent context, protocol-only, no learner access |
| Scenarios | 90: 20 positives, 60 stable negatives, 10 ambiguous/insufficient |
| Frozen configuration | 200 block-permutation trials, 200 bootstrap resamples, alpha 0.01 |
| Result artifact | `analysis/results/phase2c-confirmatory.json` |
| Manifest | source `2c10175`, `dirty:false`, result hash `7d83e44610c6440179b4a15cd1e1c4f5f09965c29bd9d02012ad97a247a94f69` |

The specification was created after the freeze and was not used for development. The subagent saw
only the scenario schema and the frozen protocol. Residual leakage risks remain: same repository,
same host and a public protocol. This is not claimed as adversarial isolation.

## 2. Results

| Metric | Result | 95 % interval |
|---|---|---|
| Sensitivity | **0.850** (17/20) | [0.640, 0.948] |
| False-positive rate | **0.150** (9/60) | [0.081, 0.261] |
| Specificity | 0.850 (51/60) | — |
| Abstention | 0.000 | — |
| Conditional sensitivity | 0.850 | — |
| Detection coverage | 0.289 (26/90) | — |
| Shape accuracy | 0.412 (7/17 detected positives) | — |
| Unsupported DUT attributions | **0** | — |

The frozen acceptance targets were sensitivity ≥ 0.90 and false-positive rate ≤ 0.05. The point
estimates miss both. The sensitivity interval is wide because there are only 20 positives; the
false-positive interval excludes 0.05 at its lower bound. This is not a marginal calibration issue:
the observed false-positive rate is three times the target and the sensitivity point estimate is
below the target.

### 2.1 The aggregate abstention figure is not an abstention qualification

The reported `abstention_rate` of 0.000 is computed only over scenarios whose expected status is
`change_detected` or `no_change_detected`; scenarios expected to be `insufficient_evidence` or
`invalid_observation_conditions` are excluded from both denominators (see
`src/forwarding_atlas/phase2c/evaluation.py`). Because the frozen learner abstains only on those
designated cases, the aggregate is 0.000 by construction and does not measure appropriate
abstention.

The frozen outcomes, read by subset, are: 20 predefined positives — 17 detected, 3 missed, 0
abstentions; 60 predefined negatives — 51 correct, 9 false positives, 0 abstentions; 7 designated
ambiguous/insufficient cases — 5 correct `insufficient_evidence`, 2 answered `no_change_detected`
(`conf-089`, `conf-090`); 3 invalid cases — 3 correct `invalid_observation_conditions`. The aggregate
0.000 therefore coexists with five correct abstentions and two failures to abstain. This is a
post-hoc descriptive breakdown of the frozen outcomes, not a re-score of the confirmatory decision.

## 3. Interpretation

The layered contract and the dependence-aware detector improved on the frozen Phase II-B learner in
development, but the improvement did **not** survive the withheld evaluation. The failures are
consistent with the known limitations recorded at freeze:

- shape accuracy is low (0.412), including monotone multi-step/trend confusion;
- the detector still over-splits some stable negative controls;
- the synthetic positive controls include high-loss and correlated cases that the block rule does
  not handle uniformly.

No post-hoc change to thresholds, scoring rules or exclusions is permitted under the freeze. A
corrected learner would require a new version and a new confirmatory dataset.

## 4. What this establishes and does not

**Establishes:** under the frozen protocol, on this withheld synthetic set, `phase2c-v1` does not meet
the prospective acceptance criteria. The failure is recorded with clean provenance and no tuning.

**Does not establish:** a real-data qualification, a physical or architectural finding, or a
detection-limit curve. No independent confirmatory real-packet qualification was completed; the
confirmatory set is synthetic and no baseline learner was run on it. The result is not evidence about
the ER-X, MT7621, physical Ethernet or any hardware. The independent context is not adversarial
isolation.

## 5. Consequence

Phase II-C does not qualify the corrected methodology. The negative result is the phase outcome.
Any further work must create a new contract version, freeze it, and evaluate it on a new withheld
dataset; the current result must not be revised retrospectively.
