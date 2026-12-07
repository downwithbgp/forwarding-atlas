# ADR 0003: dependence-aware layered inference for Phase II-C

**Status:** accepted for `phase2c-v1`, to be frozen before confirmatory execution.
**Context:** Phase II-B's frozen learner failed both clear Linux-surrogate positives 0/3 and
false-positived on one unchanged negative control. The root-cause analysis
(`analysis/phase2c-root-cause.md`) identifies Gaussian-mixture over-splitting, exact-count consensus,
an ignored loss channel, no step-versus-trend model and uncalibrated scoring.

## Decision

Implement a layered, robust, block-aware learner with five independent levels:

1. **Change detection** — robust median shift over candidate splits, calibrated by a moving-block
   permutation; effect size with a block-bootstrap interval; explicit
   `insufficient_evidence` and `invalid_observation_conditions`.
2. **Shape** — step, trend, transient, distributional, recurring, multiple or unresolved, using
   segmented robust slopes and return-to-baseline tests.
3. **Behaviour** — recurrence and persistence only when the protocol contains repeated trials,
   stimuli or interventions.
4. **Source** — apparatus/DUT/interaction/environment/unresolved; no DUT attribution without
   apparatus control.
5. **Architecture** — always refused in this version.

Multiple changes use binary segmentation with a BIC-style penalty and a minimum segment length; the
selected model is compared with the no-change model by block permutation. The loss/availability
channel is analysed separately and never imputed as latency.

## Alternatives considered

- **PELT as the primary method.** Exact and efficient under additive loss, but its pruning and
  independence assumptions are not established for this latency process. Retained as a benchmark.
- **Gaussian mixture / HMM.** Rejected as primary: Phase II-B demonstrated over-splitting on skewed
  latency, and the hidden-state transition model is not identified by the experiment.
- **Packet-level permutation.** Rejected: measured 59 % false positives on unchanged data.
- **Always-inconclusive.** Retained as a baseline; it matches 12/18 Phase II-B rows, which is the
  reason match rate alone is not a metric.
- **Exact-count consensus.** Rejected: it turns one method's over-split into abstention and can
  certify agreement on an over-split.

## Assumptions and failure conditions

- Block permutation assumes the block length captures the dominant dependence. Long-memory or
  nonstationary dependence can invalidate it; residual autocorrelation is reported.
- Median shifts ignore pure scale changes; the scale channel must be inspected separately.
- Binary segmentation is greedy; a change masked by a larger one may be missed. The PELT comparison
  and the multiple-change tests probe this.
- The shape classifier is rule-based; a short post-change window may be `unresolved`.
- Level 3 cannot establish recurrence from one trace.
- Level 4 is only as good as the declared apparatus context; undeclared changes remain unresolved.
- No level licenses an architectural claim.

## Consequences

- The contract is more verbose than a single verdict, but each level can abstain independently.
- The learner is standard-library only and interpretable.
- The historical Phase II-B data remain regression evidence, not confirmatory evidence.
- A failed confirmatory evaluation is a valid result and must not be repaired by post-hoc tuning.
