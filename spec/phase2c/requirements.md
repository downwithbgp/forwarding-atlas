# Phase II-C requirements: real-data inference qualification

**Status:** planning baseline. Branch `phase2c/real-data-inference`, created from accepted Phase II-B
`main` `e137f25`.
**Mission:** determine whether observable changes and behavioural patterns in real packet-forwarding
systems can be inferred reliably without oracle labels. Prioritise diagnosis, statistical validity,
interpretability and independent evaluation over model complexity.

## 1. Scope

In scope:

- root-cause analysis of the Phase II-B failures using the immutable historical artifacts;
- a focused literature review and a methodology ADR;
- a versioned, layered inference contract (Levels 1–5);
- a corrected learner that works at the independent-trial/block level and is explicit about
  uncertainty;
- development and confirmatory dataset separation, with the confirmatory scenarios withheld until
  the learner, thresholds, scoring rules and acceptance criteria are frozen;
- independent synthetic and isolated Linux namespace/veth experiments;
- baseline comparisons and a detection-limit assessment;
- a revised manuscript and a public Phase II-C pull request at an owner review gate.

Out of scope:

- production ER-X contact, physical experimentation, hardware purchase or production changes;
- a general-purpose machine-learning framework;
- architectural attribution from statistical segmentation;
- releases, tags or rewriting published history.

## 2. Layered inference contract

Every prediction exposes five independent levels and a contract version. Each level may abstain.

| Level | Question | Required outcomes |
|---|---|---|
| 1 — observable change | Do the observations support a change? | `change_detected`, `no_change_detected`, `insufficient_evidence`, `invalid_observation_conditions` |
| 2 — transition character | What shape does the supported change have? | `abrupt_step`, `gradual_trend`, `transient`, `distributional`, `recurring`, `multiple`, `unresolved` |
| 3 — behavioural inference | Does the change recur under stimuli, history or intervention? | `recurring`, `not_recurring`, `unresolved`, `insufficient_evidence`; effect magnitude, persistence and uncertainty |
| 4 — source attribution | What does the evidence distinguish? | `dut`, `apparatus`, `interaction`, `environment`, `unresolved`; no DUT attribution without controlled apparatus |
| 5 — architectural attribution | Is any physical component or implementation licensed? | always `refused` by policy; a future component-isolating intervention is required |

A failure to detect a change is not proof of stationarity. Level 2–4 must not be used to upgrade a
Level 1 abstention into a change claim.

## 3. Statistical requirements

- The replication unit is the independent trial or a contiguous block, never an individual packet.
- Dependence-aware resampling: moving-block bootstrap or block permutation; state the block length
  and the residual dependence.
- Robust location and scale: median and MAD, with explicit handling of ties, heavy tails and
  clipping.
- Multiple-change segmentation with a stated penalty and a minimum segment length.
- Step-versus-trend discrimination; a gradual queue build is not an abrupt step.
- Loss and missingness are separate observable channels; do not impute them as latency.
- Report effect size with a confidence interval, not only a p-value.
- Control multiple testing across candidate change points.
- State assumptions and the conditions under which each method fails.
- No method is selected merely because it is familiar (PELT, HMM, mixture models included).

## 4. Dataset separation

| Dataset | Contents | Permitted use |
|---|---|---|
| **A — historical regression** | Immutable Phase II-B artifacts (`phase2b-linux-surrogate`, observation environments) | Root-cause analysis and regression comparison; never independent validation |
| **B — development** | New synthetic scenarios plus new isolated Linux namespace/veth runs | Development, calibration and tuning; all parameter choices documented |
| **C — confirmatory** | New scenarios defined by an independent context after the freeze | One-shot evaluation of the frozen learner; no tuning afterwards |

The confirmatory scenario specifications must not be accessible to the learner or the development
process before the freeze. Record residual leakage risks; do not claim adversarial isolation.

## 5. Freeze

Before confirmatory execution, freeze and commit:

- learner implementation and contract version;
- configuration and thresholds;
- dependencies;
- scoring rules;
- exclusion criteria;
- experimental budgets;
- acceptance criteria.

Any change after the freeze creates a new learner version and requires a new confirmatory
evaluation. A failed confirmatory evaluation is preserved.

## 6. Acceptance criteria (proposed, to be frozen)

These are engineering targets, not established scientific thresholds.

- Sensitivity ≥ 0.90 on predefined clearly distinguishable positive controls.
- False-positive rate ≤ 0.05 on predefined stable negative controls.
- Meaningful improvement over the frozen Phase II-B learner and trivial baselines.
- Appropriate abstention on deliberately unidentifiable or insufficient cases.
- No unsupported physical architectural claim.
- Reproducible results with clean source provenance.

Trial counts must give useful uncertainty. The protocol will use Wilson intervals and report the
lower confidence bound, not only the point estimate. A handful of negative-control trials cannot
establish a low false-positive rate.

## 7. Deliverables

- scientific closure report and accepted baseline identity (Phase II-B);
- root-cause analysis with replay and minimal reproducers;
- focused literature review and methodology ADR;
- versioned layered implementation;
- development and confirmatory dataset identities;
- frozen acceptance protocol;
- baseline comparisons with trial-level uncertainty;
- real-data qualification results and limitations;
- detection-limit assessment;
- preserved negative findings;
- updated manuscript and full regression/publication audit;
- public Phase II-C pull request, not merged.
