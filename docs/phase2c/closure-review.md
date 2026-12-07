# Phase II-C closure review

**Status:** Proportionate closure review requested by the owner. The frozen result is preserved; the
classifier is not rescued. PR #2 remains open and unmerged at the owner review gate.

**Reviewed revision:** `0881ba85dcf8e103f299cb34d1d00f168387e989` (PR #2 head).
**Accepted baseline:** `e137f25e14f0a322b32652960ba72b89420f58e9` (`main`).
**Review inputs:** the frozen protocol, withheld specification, confirmatory result artifact, evaluation
code, benchmark record and the public documentation and manuscript statements.

## 1. What is preserved

The Phase II-C record is unchanged in substance:

- `phase2c-v1` was frozen at `a128866` before the withheld specification existed.
- The withheld specification was committed at `2c10175` and evaluated once at `3da2480`.
- Result: sensitivity 0.850 (17/20), false-positive rate 0.150 (9/60), Wilson 95 % intervals
  [0.640, 0.948] and [0.081, 0.261]. Both prospective targets (0.90 and 0.05) were missed.
- No threshold, scoring rule, exclusion or learner parameter was changed after the freeze or after
  the result was seen.
- The negative result is the Phase II-C outcome. It is not repaired retrospectively.

The artifact, schema and result hash are unchanged by this review.

## 2. Independent confirmatory real-packet qualification was not completed

The 90-scenario confirmatory set is **synthetic**. It contains no packet captures, no physical
Ethernet, no isolated namespace run and no ER-X contact. The only real-packet evidence in the project
is the Phase II-B Linux `veth` surrogate, which is historical evaluation data (Class A) and was not an
independent confirmatory evaluation of `phase2c-v1`.

Therefore:

- no independent confirmatory real-packet qualification was completed;
- no claim about real packet-forwarding systems, physical Ethernet, the ER-X, the MT7621 or hardware
  acceleration follows from the confirmatory result;
- the confirmatory result is evidence about the frozen learner on the specified synthetic set only.

This limitation is now stated in the README, the confirmatory analysis, the manuscript conclusion and
the continuation record.

## 3. Confirmatory baseline comparisons were not executed

The development benchmark compared six learners on the 23-scenario development suite: `phase2c-v1`,
the frozen Phase II-B learner, always-inconclusive, always-change, a simple median detector and PELT.
The withheld confirmatory run evaluated **only** `phase2c-v1`. No baseline learner was run on the
90-scenario withheld set.

The benchmark table's `not run` cells are accurate. Consequently:

- the development comparison is descriptive and tuned on the development suite;
- no confirmatory ranking or superiority claim over simpler baselines exists;
- the correct statement is that Phase II-C demonstrates no confirmed improvement over simpler
  baselines, not that it was shown to be worse or better than any particular baseline.

A confirmatory baseline comparison would require a new frozen evaluation. It is not performed here.

## 4. The aggregate abstention metric does not measure appropriate abstention

`src/forwarding_atlas/phase2c/evaluation.py` builds the sensitivity and false-positive denominators
from scenarios whose expected status is `change_detected` or `no_change_detected` only:

```
positives = tp + fn + abstain_positive
negatives = tn + fp + abstain_negative
abstention_rate = (abstain_positive + abstain_negative) / len(scenarios)
```

Scenarios whose expected status is `insufficient_evidence` or `invalid_observation_conditions` are
excluded from both denominators. The frozen learner abstains only on those designated cases, so both
counters are zero and the reported aggregate `abstention_rate` is **0.000 by construction**. It is not
a measure of whether the learner abstained when abstention was appropriate.

The frozen artifact's outcomes, broken down by the protocol's own subsets, are:

| Subset | n | Outcome |
|---|---:|---|
| Predefined positives (expected change) | 20 | 17 `change_detected`; 3 `no_change_detected`; 0 abstentions |
| Predefined negatives (expected no change) | 60 | 51 `no_change_detected`; 9 `change_detected`; 0 abstentions |
| Designated ambiguous/insufficient | 7 | 5 `insufficient_evidence` (correct); 2 `no_change_detected` (`conf-089`, `conf-090`, tiny steps; no abstention) |
| Invalid observation conditions | 3 | 3 `invalid_observation_conditions` (correct) |

The aggregate 0.000 therefore coexists with five correct abstentions and two failures to abstain. It
must not be cited as evidence that abstention behaviour was adequate. This is a post-hoc descriptive
breakdown of the frozen outcomes; it does not re-score the confirmatory evaluation and does not change
its acceptance decision.

## 5. Corrections applied

- Added this closure review.
- Added the three limitations to `analysis/phase2c-confirmatory.md`.
- Added explicit limitation statements to `README.md`, the manuscript conclusion and the Phase II-C
  continuation record.
- Updated the PR #2 description.
- Did not modify the result artifact, schema, protocol, thresholds, evaluation code or learner.
- Did not merge PR #2.

## 6. Merge status

PR #2 remains **open and unmerged**. This review is a documentation and reporting correction, not an
authorization to merge. The owner review gate remains in force.
