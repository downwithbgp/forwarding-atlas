# Phase II-C design: layered, dependence-aware inference

**Contract version:** `phase2c-v1` (to be frozen before confirmatory execution).
**Implementation:** standard library only; no new runtime dependency is required for the core.

## 1. Module layout

```text
src/forwarding_atlas/phase2c/
  contract.py      versioned Level 1-5 result types and serialisation
  stats.py         robust location/scale, block bootstrap, block permutation
  detector.py      Level 1-2 change and shape inference
  behaviour.py     Level 3 recurrence and persistence
  attribution.py   Level 4 source attribution policy; Level 5 refusal
  benchmarks.py    frozen learner, trivial baselines, robust detector, PELT comparator
  datasets.py      synthetic scenario generators and observation schemas
  evaluation.py    scoring, trial-level uncertainty and report generation
  protocol.py      frozen thresholds, budgets and acceptance criteria
  diagnosis.py     replay of immutable Phase II-B artifacts
```

## 2. Level 1 — observable change detection

Inputs are ordered `PhysicalObservation` values. The detector first validates conditions:

- at least `minimum_delivered` delivered observations;
- loss fraction at or below `maximum_loss_fraction`;
- strictly increasing sequence numbers after removing non-observations;
- no impossible latency values.

Failure returns `invalid_observation_conditions`; too few usable observations returns
`insufficient_evidence`.

The primary statistic is a robust median shift over candidate split points, calibrated by a
moving-block permutation that preserves within-block order. The block length is
`max(2, round(n ** (1/3)))`, clipped to a stated range. A change is reported only if:

1. the maximum standardised median shift exceeds the block-permutation critical value at a
   family-wise alpha; and
2. the absolute shift exceeds `minimum_effect_ns` and the relative shift exceeds
   `minimum_relative_effect`.

The effect size is the median difference with a moving-block bootstrap interval. The test is
two-sided. Candidate splits are restricted to a minimum segment length.

This replaces packet-level exchangeability with block-level exchangeability. The residual
dependence after blocking is reported; it is not assumed away.

## 3. Level 2 — transition characterisation

Only run when Level 1 is `change_detected`; otherwise `not_applicable`.

- **Abrupt step:** one split; pre- and post-segment medians are stable; the split interval is narrow.
- **Gradual trend:** the post-change segment has a monotonic robust slope whose magnitude exceeds
  its block-bootstrap interval; no single split explains more than the trend model.
- **Transient:** a change is followed by a return to the pre-change level within the observation
  window.
- **Distributional:** scale or tail behaviour changes while the median shift is below the location
  threshold; measured by a robust scale ratio and a quantile contrast.
- **Recurring/periodic:** more than one change with alternating levels at approximately regular
  spacing; requires at least two completed cycles.
- **Multiple:** more than one persistent level change that is not a single step, trend or transient.
- **Unresolved:** a change is supported but the shape evidence is ambiguous or the window is too
  short.

Shape labels carry no mechanism semantics.

## 4. Level 3 — behavioural inference

Level 3 is only available when the observation protocol contains repeated stimulus blocks, repeated
interventions or a history variable. A single trace cannot establish recurrence. The result reports:

- recurrence status;
- number of completed repetitions;
- effect magnitude and persistence;
- a trial-level uncertainty interval;
- an explicit `unresolved` when the protocol cannot distinguish recurrence from a one-off change.

## 5. Level 4 — source attribution

Attribution uses declared `AttributionContext`:

- `apparatus_controlled`: whether the apparatus was calibrated and unchanged;
- `apparatus_changed`: whether a known apparatus intervention occurred;
- `dut_changed`: whether the DUT configuration changed;
- `environment_changed`: whether load or environment changed.

Policy:

- no apparatus control and no discriminating intervention → `unresolved`;
- apparatus changed while the DUT was unchanged → `apparatus`;
- DUT changed with the apparatus controlled → `dut` (performance-level only);
- both changed → `interaction`;
- only environment changed → `environment`.

Level 4 may return `unresolved` even when Level 1 detected a change. Detection does not require
attribution.

## 6. Level 5 — architectural attribution

Always `refused` in the current contract. The reason is explicit: statistical segmentation cannot
identify a physical component, hardware acceleration or a forwarding implementation. A future
version may license a component claim only after a component-isolating intervention and elimination
of alternatives.

## 7. Change segmentation

Multiple changes are found by binary segmentation on the robust statistic with:

- a BIC-style penalty `penalty * robust_scale^2 * log(n)`;
- a minimum segment length;
- a maximum number of changes fixed by the protocol;
- a final block-permutation calibration of the selected model versus the no-change model.

The number of changes is reported as an estimate, never as a certainty. A single-change model is
preferred when the evidence does not support a second change.

## 8. Baselines

The evaluation compares:

1. the frozen Phase II-B learner (`infer_regimes` on raw latencies);
2. always-inconclusive;
3. always-change;
4. a simple robust location-change detector with a fixed threshold;
5. an established PELT mean-change segmentation with a BIC penalty;
6. the Phase II-C layered learner.

PELT is a comparator, not an assumption. It is implemented with an L2 cost for the mean-change case
and the same minimum segment length. Its assumptions (independent Gaussian noise, one change type)
are stated where they fail.

## 9. Evaluation protocol

- Scoring is per independent scenario trial, not per packet.
- Positive controls are predefined by effect size relative to the stable baseline, not by a fixed
  position.
- Negative controls are stable trials with the same length and loss distribution.
- Ambiguous and insufficient cases are scored separately; abstention is not a false positive.
- Metrics: sensitivity, specificity, false-positive rate, abstention rate, detection coverage,
  performance conditional on non-abstention, transition-location error, effect-size error,
  shape accuracy, unsupported-attribution rate, and computational cost.
- Every rate carries a Wilson or bootstrap interval.
- Aggregate verdict accuracy is not the primary result.

## 10. Leakage controls

- Development scenarios and their seeds are visible to the development process.
- Confirmatory specifications are created by an independent agent context from the frozen contract
  and acceptance criteria, not from the learner implementation.
- The confirmatory specification is stored outside the learner's accessible input until the freeze
  commit exists.
- The evaluation reads the frozen spec and writes results in one shot.
- Residual risks are recorded: same repository, same host, same observer code, and the possibility
  that the independent context inferred likely scenario families from the public protocol.
- No claim of adversarial isolation is made.

## 11. Failure handling

- A failed confirmatory evaluation is reported, not repaired by retuning.
- If the budget cannot support a reliable power curve, the limitation is stated.
- Synthetic, software-surrogate and physical claims remain separate.
- No physical component is inferred from statistical segmentation.
