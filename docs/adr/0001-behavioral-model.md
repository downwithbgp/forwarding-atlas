# ADR 0001 — Behavioural model representation

- **Status:** Accepted for Phase I
- **Date:** 2026-12-06
- **Deciders:** Vadim Petrov
- **Related:** [`../../research/charter.md`](../../research/charter.md),
  [`../../research/questions.md`](../../research/questions.md),
  [`0002-inference-strategy.md`](0002-inference-strategy.md)

## Context

The project needs an architecture-neutral representation of forwarding behaviour that can be used
before the physical device's internals are known. The representation must:

- accept packet features, ingress, configuration, history and time as inputs;
- produce externally observable outputs, including drops and `unknown`;
- support state (flow establishment, expiry, resource occupancy);
- represent uncertainty and ambiguity without forcing a single internal explanation;
- be learnable from black-box observations and comparable across models;
- avoid claiming that the model is the physical implementation.

Candidate representations included a deterministic finite-state machine (FSM), a Mealy machine, an
extended FSM with timers/counters, a probabilistic state machine, a symbolic decision model
(NetKAT-like), and a hybrid model with temporal/resource constraints.

## Decision

**Phase I uses a Mealy machine over an abstract, finite input alphabet, augmented with explicit
time-advance inputs and optional bounded resource counters. Outputs include structured observations
(forwarded path class, drop category, egress, latency bucket, `unknown`) rather than a single binary
label. The project also maintains a version space / ambiguity set when the observations do not
identify a unique model.**

For synthetic rule identification, a finite hypothesis class is used in parallel. For behavioural
learning, the Mealy machine is learned with L\* over a small alphabet. The two representations are
kept separable:

- the **Mealy model** answers "what output follows this input sequence?";
- the **hypothesis set** answers "which parameterised rule is consistent with the observations?";
- neither is a claim about the device's physical state.

## Why this decision

1. **Simplest adequate model.** A Mealy machine captures input/output state without requiring a
   hidden-state ontology. It is the smallest model that can represent first-packet effects, flow
   expiry and configuration transitions.
2. **Unknown is first-class.** The output alphabet includes `unknown` and multiple drop categories.
   The learner does not have to map every missing observation to a negative outcome.
3. **Ambiguity is representable.** A version space or ambiguity set is an honest result when the
   observations are consistent with several models.
4. **Extensible.** Timers can be added as explicit tick inputs or as timed automata; resource
   counters can be bounded; symbolic input predicates can be introduced later if the packet-feature
   space is too large.
5. **Testable.** A learned Mealy machine can be validated on held-out sequences and compared with
   the synthetic ground truth. Its predictive accuracy is measurable.

## Alternatives considered

### Deterministic FSM without time/resource state

Rejected as the only model: it cannot represent idle expiry or table occupancy without encoding them
in the input alphabet. It remains a special case of the chosen model.

### Probabilistic state machine first

Rejected for Phase I: the dominant uncertainty is epistemic (which model/rule is correct), not
aleatoric. A probabilistic model would add parameters and require more data before the basic
identifiability question is answered. It is a Phase II extension if repeated observations show
genuine nondeterminism.

### Symbolic decision model (NetKAT-like) first

Rejected as the initial representation: it is powerful for large header spaces but assumes a symbolic
semantics and a query interface that the physical device does not provide. It is a strong Phase II
extension for packet-feature generalisation.

### Hybrid temporal/resource model first

Rejected as the initial representation because it adds complexity before the simple model's limits
are known. The project starts simple and adds timed/resource structure only when the data require it.

## Consequences

### Positive

- Small, learnable models for a bounded alphabet.
- Explicit ambiguity and `unknown` handling.
- Clear validation criterion: held-out predictive accuracy.
- Straightforward export to JSON/DOT for review.

### Negative / risks

- A finite abstraction may be too small for the device; the learner must report budget exhaustion or
  misspecification, not force a model.
- Real time is not discrete; tick abstraction loses timing detail.
- The model is predictive, not causal or physical.
- A Mealy model can be observationally equivalent to a very different internal mechanism.

## Validation

- Synthetic baseline: exact recovery or high held-out accuracy.
- Ambiguous scenario: non-singleton ambiguity set.
- Misspecified scenario: inconsistency or bounded failure, not false confidence.
- Noisy scenario: `unknown` observations preserved, confidence reduced.
- Property tests: determinism, reset behaviour, model/observation round-trip, no silent conversion
  of `unknown` to a negative outcome.

## What this ADR does not claim

- It does not claim the MT7621 is a finite-state machine.
- It does not claim a learned model is a physical explanation.
- It does not claim the chosen abstraction generalises beyond the tested domain.

## Revision history

| Date | Change |
|---|---|
| 2026-12-06 | Initial decision for Phase I. |
