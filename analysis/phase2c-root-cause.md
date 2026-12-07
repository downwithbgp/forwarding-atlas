# Phase II-C root-cause analysis of the Phase II-B failures

**Status:** diagnosis complete for the reproducible failures; bounded where the historical record is
insufficient.
**Branch:** `phase2c/real-data-inference`, from accepted Phase II-B `main` `e137f25`.
**Historical artifact:** `analysis/results/phase2b-linux-surrogate.json` (18 rows, 3,150 packet
observations, 429 lost; source `b862841`, `dirty:false`, result hash `1c1a343d`).

## 1. Replay limitation

The committed Linux-surrogate artifact stores per-phase summaries, per-row measurements and final
verdicts. It does **not** store the per-packet `latency_ns` sequence, so the exact frozen learner input
cannot be reconstructed from the repository. Exact replay of the immutable historical observations is
therefore impossible from the committed evidence. This is a provenance defect, not a reason to
reinterpret the recorded verdicts.

Three different kinds of evidence are used below and are kept separate:

1. **Exact deterministic replay** of the synthetic observation environments, whose generators and
   seeds are unchanged in the repository.
2. **A fresh diagnostic replication** of the Linux namespace scenarios through the same frozen
   learner and scenario runners. This is a new draw, not the historical rows; it is labelled as such.
3. **Minimal reproducing examples** that isolate a mechanism without claiming to reproduce the
   original packet trace.

The historical negative result remains the authoritative Phase II-B outcome. The fresh replication
is used only to inspect intermediate method behaviour that the artifact did not retain.

## 2. Exact replay: the three synthetic over-splitting failures

Running `run_environment` on the committed environment definitions reproduces all three recorded
mismatches exactly:

| Environment | Expected | Observed | Change-point count | Mixture count | Mechanism |
|---|---|---|---|---|---|
| `stable-single-regime` | one-regime | inconclusive | 2 | 1 | change-point accepts a late noise split; mixture does not; exact-count agreement abstains |
| `gradual-transition` | inconclusive | multiple-regimes | 2 | 2 | a ramp is approximated by two constant pieces; both methods agree on the wrong model |
| `three-regimes` | multiple-regimes | inconclusive | 3 | 4 | mixture over-splits tight groups; change-point finds the true three; exact-count agreement abstains |

These are deterministic and are asserted in `tests/test_phase2c_diagnosis.py`.

## 3. Fresh diagnostic replication: Linux namespace scenarios

One new repetition of the same three failing scenario runners, with the frozen `infer_regimes`
configuration and the same scenario definitions:

| Scenario | Delivered / loss | Frozen verdict | Method counts | Recorded intermediate evidence |
|---|---|---|---|---|
| distinguishable (6 ms step) | 200 / 0 % | inconclusive | change-point 2, mixture 4 | phase medians 187.6 µs vs 6.207 ms; lag-1 0.081 and 0.198; mixture splits the delayed group into multiple narrow components |
| stateful token bucket | 107 / 46.5 % | inconclusive | change-point 4, mixture 3 | first/second-half medians 185 µs / 71.26 ms; lag-1 0.987; change-point splits at 36, 47, 57; loss channel not used |
| negative control | 200 / 0 % | inconclusive | change-point 4, mixture 3 | phase medians 200.3 µs and 186.2 µs; both methods over-split unchanged data; historical artifact recorded one false positive in three |

The distinguishable measurement is not the problem: the two groups are far apart and non-overlapping.
The stateful measurement is also clear: the within-trial shift is 217–463× with 46.5 % overflow loss.
The failures arise after the measurement.

## 4. Mechanisms

### M1 — Gaussian mixture overfits skew and tails on the clear step

The change-point method finds the correct two groups. The Gaussian mixture selects four components
because the delayed group is narrow and the baseline is right-skewed; a Gaussian component can always
improve the likelihood by splitting a skewed tail. The consensus rule requires exact equality of the
estimated counts, so a correct two-change answer and an over-split four-component answer become
`inconclusive`. This is a model-assumption failure (Gaussian mixtures on heavy-tailed latency) plus an
aggregation failure (exact-count equality). It is not a feature-extraction failure.

### M2 — the stateful transition is a ramp, the loss channel is ignored, and no shape model exists

The token bucket produces a gradual queue build and overflow. The latency series is strongly
autocorrelated (lag-1 0.987), and the change-point method represents the ramp with four constant
segments while the mixture finds three. The learner uses only delivered latencies: the 46.5 % loss
channel is present in `PhysicalObservation` but discarded by `predict`. There is no trend-versus-step
test, so a ramp cannot be recognised as a trend. The consensus then abstains. The principal causes are
observation representation (loss unused), model assumption (piecewise-constant fit to a ramp) and
missing transition-shape classification.

### M3 — unchanged baseline data can be over-split, and the ensemble is not null-calibrated

Both methods can find three or four components in unchanged baseline data. When they disagree, the
learner abstains; when they agree on an over-split, the learner produces a false positive. The
historical negative control produced one false positive in three; the fresh draw produced
disagreement rather than agreement, which is consistent with an unstable over-splitting tendency. The
consensus rule is not a null-calibrated test: it controls neither the false-positive rate nor the
family-wise error over candidate splits.

### M4 — a ramp is not an abrupt step, but the model cannot say so

The `gradual-transition` environment has no boundary. A piecewise-constant model approximates the
ramp with two segments and both methods agree on two. The expected answer is `inconclusive`; the
learner reports `multiple-regimes`. This is a transition-shape classification failure: agreement
between two piecewise-constant methods is not evidence that the underlying process is a step.

### M5 — exact-count consensus is brittle in both directions

The consensus rule is:

- both counts equal 1 → one regime;
- both counts equal *k* > 1 → multiple regimes;
- otherwise → inconclusive.

This converts any single-method over-split into abstention (false negatives on clear steps and true
three-regime data) and converts agreement on an over-split into a false positive. It is not an
error-weighted or calibrated ensemble. The Phase II-B claim that "disagreement is honest" is true
locally but incomplete: the rule has no null calibration and no shape model.

### M6 — missingness is handled as absence, not as a separate channel

The forwarding-disabled scenario correctly returns `inconclusive` because no packets are delivered.
Partial loss is different: the stateful trial loses 46.5 % of probes, and those losses carry
information about queue overflow. The learner treats the surviving latencies as the whole observation
and ignores the loss process. A Phase II-C contract needs an explicit
`invalid_observation_conditions` outcome and a separate loss/availability channel.

### M7 — expected-verdict semantics inflated the match rate

`_matches_expected` treats `inconclusive` as a match for `not-multiple`, and `any` matches every
verdict. The 11/18 aggregate therefore counts abstentions as successes on two negative-control
scenarios. An always-inconclusive predictor matches 12/18, more than the frozen learner. The aggregate
is not evidence of skill. Phase II-C scoring must separate change detection, abstention, shape
accuracy and attribution rather than collapse them into a verdict match.

### M8 — "multiple regimes" conflates change detection with transition characterisation

The clear 6 ms step is expected to produce `multiple-regimes`, but the scientifically prior question
is whether a change is supported (Level 1), not whether the data contain multiple stable regimes
(Level 2). The Phase II-B contract has one monolithic verdict, so a shape ambiguity becomes a failed
detection. The layered contract is the direct correction.

## 5. Minimal reproducing examples

`tests/test_phase2c_diagnosis.py` asserts:

- the three deterministic synthetic mismatches above, with their exact method counts;
- a two-group lognormal step (seed 13) that reproduces change-point 2 versus mixture 4 and an
  `inconclusive` verdict;
- a deterministic queue-building ramp that reproduces change-point 4 versus mixture 3 and an
  `inconclusive` verdict;
- that adding lost observations to the same delivered latency sequence does not change the frozen
  verdict, proving the loss channel is unused;
- the `not-multiple` / `any` matching semantics that inflate the aggregate.

## 6. What is explained, bounded, and unresolved

**Explained with exact replay or a deterministic reproducer:** the three synthetic over-splitting
failures; the clear-step mixture over-split and exact-count abstention; the stateful method
disagreement on a ramp; the loss channel being ignored; the evaluation-semantics inflation.

**Bounded but not exactly apportioned:** the historical Linux rows lack raw traces and intermediate
method counts. The fresh replication is a new draw and cannot establish the exact counts of the
original run. The recorded Phase II-B verdicts remain the authoritative outcomes. The negative-control
false positive is an unstable over-splitting risk, not a single deterministic bug.

**Unresolved:** the relative contribution of skew, autocorrelation and block drift to the baseline
over-splitting in the historical Linux run. A future experiment must persist raw observations and
block identifiers to answer that question.

## 7. Consequences for the Phase II-C design

1. Persist raw observations, trial/block identifiers and intermediate statistics in every result
   artifact.
2. Separate Level 1 change detection from Level 2 shape classification.
3. Use a calibrated null model and block-aware resampling; do not use exact-count agreement as the
   ensemble rule.
4. Treat loss and availability as separate channels.
5. Prefer robust location/scale statistics over Gaussian mixtures for latency.
6. Freeze and report the scoring semantics; abstention is not a negative-control success.
7. Keep the historical Phase II-B artifacts immutable as regression evidence.
