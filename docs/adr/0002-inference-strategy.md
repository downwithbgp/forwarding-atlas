# ADR 0002 — Inference strategy and experiment selection

- **Status:** Accepted for Phase I
- **Date:** 2026-12-06
- **Deciders:** Vadim Petrov
- **Related:** [`0001-behavioral-model.md`](0001-behavioral-model.md),
  [`../../experiments/specifications/registry.yaml`](../../experiments/specifications/registry.yaml)

## Context

The project needs a method that can recover a predictive model from black-box observations, select
informative experiments, and report when the evidence is insufficient. The method must work on a
synthetic DUT first and be portable to a physical device later.

Candidate approaches:

- passive learning from observed traces;
- active automata learning (L\* and variants);
- finite hypothesis elimination / version-space learning;
- Bayesian experimental design;
- manual expert exploration;
- a combination.

## Decision

**Phase I uses two complementary inference methods and an explicit experiment-selection loop:**

1. **Finite hypothesis elimination (rule identification).** A parameterised hypothesis class models
   eligibility predicates, warm-up, table capacity, hash buckets, idle expiry and configuration
   transitions. The learner maintains the set of hypotheses consistent with all observations,
   selects the next experiment that best splits the surviving set, and stops when one hypothesis
   remains, no candidate can discriminate further, or the budget is exhausted. It reports
   `identified`, `ambiguous` (with the surviving set and discriminating experiments) or
   `inconsistent`.
2. **Active Mealy-machine learning (L\*).** A general learner recovers a finite input/output model
   without being told the rule structure. Membership queries reset and execute the DUT; equivalence
   queries use bounded exhaustive sequences plus seeded random walks. The learned model is validated
   on held-out sequences.
3. **Honesty scenarios.** The synthetic suite includes an ambiguous DUT (two rules observationally
   equivalent on the allowed stimuli), a misspecified DUT (a rule outside the hypothesis class), and
   a noisy observer (`unknown` observations). A method that cannot report these outcomes is not
   acceptable.

### Experiment selection

For each candidate experiment, predict the observation sequence under every surviving hypothesis,
partition the hypotheses by prediction, and score the candidate by:

- the size of the largest surviving partition (worst-case remaining ambiguity);
- optionally, expected information gain under a uniform prior over hypotheses;
- the cost and safety of the experiment (prefer low-risk, low-cost experiments when discrimination
  is equal);
- the requirement that the experiment has a positive and negative control.

Choose the candidate with the best score, execute it, and eliminate hypotheses whose predicted
observations are incompatible with the actual observations. `unknown` observations are compatible
with any prediction but reduce the effective evidence.

### Stopping

Stop when:

- one hypothesis remains (`identified`);
- no candidate experiment can split the surviving set (`ambiguous`);
- the observation budget is exhausted (`budget-exhausted`);
- no hypothesis is consistent (`inconsistent`).

The result always records the query count, the surviving set, the discriminating experiments and the
run manifest.

## Why this decision

- **Interpretability.** Rule elimination produces a human-readable explanation and an explicit
  ambiguity set. This is valuable for scientific reporting.
- **Generality.** L\* does not assume the DUT's rule family; it can recover a state machine that the
  rule learner's hypothesis class does not contain. It is a check against **rule-class** circularity
  only; the synthetic DUT/model-family circularity remains.
- **Falsifiability.** The misspecification scenario tests whether the method would overclaim.
- **Cost-awareness.** The selector can prefer safe/low-cost experiments, which matters for a
  production-adjacent device.
- **Uncertainty-first.** Ambiguity and inconsistency are results, not errors to be hidden.

## Alternatives considered

### Passive learning only

Rejected as the primary method: passive traces may not cover the discriminating stimuli, and the
experimenter cannot choose the next observation. It remains a useful Phase II comparison.

### L\* only

Rejected as the only method: L\* needs a finite alphabet and a reliable equivalence oracle; it can
learn a behaviourally equivalent machine without revealing the interpretable rule. It is retained as
the general method.

### Bayesian experimental design only

Rejected for Phase I: it requires a prior and a likelihood model; the project does not yet have
calibrated noise models. The selector uses a worst-case/partition criterion that is transparent and
does not require a prior. Bayesian design is a Phase II extension.

### Manual expert exploration

Rejected as the only method: it is not reproducible and invites confirmation bias. It remains useful
for generating candidate experiments and debugging.

## Consequences

### Positive

- Two independent inference paths reduce the risk of a single-method artefact.
- Ambiguity and misspecification are explicit outcomes.
- Experiment selection is auditable.
- Synthetic ground truth allows exact scoring.

### Negative / risks

- The finite hypothesis class may exclude the true rule; the correct outcome is inconsistency, not a
  nearest guess.
- L\* is bounded by alphabet size and equivalence-test depth; it may fail to scale.
- The rule learner and the synthetic DUT share a model family; this is a circularity risk.
- The selector is not globally optimal; it is a greedy/bounded heuristic.
- The physical device may be nondeterministic or non-resettable.

## Validation

- Baseline: exact recovery (rule learner) and high held-out accuracy (L\*).
- Ambiguous: non-singleton ambiguity set, no fabricated single answer.
- Misspecified: inconsistency or bounded failure, no false confidence.
- Noisy: `unknown` preserved, confidence reduced.
- Property test: the true hypothesis is never eliminated when observations are noiseless and the
  true hypothesis is in the class.
- Held-out sequences are generated independently of the training/query sequences.

## What this ADR does not claim

- It does not claim the selector is optimal.
- It does not claim the hypothesis class covers the MT7621.
- It does not claim a synthetic success transfers to the physical device.
- It does not claim the learned model is a physical explanation.

## Revision history

| Date | Change |
|---|---|
| 2026-12-06 | Initial decision for Phase I. |
