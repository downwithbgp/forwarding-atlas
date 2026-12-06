# Provisional research-gap analysis

**Status:** Phase I, 2026-12-06. This is a falsifiable gap hypothesis, not a novelty claim.

---

## 1. The question behind the gap

Forwarding Atlas asks:

> To what extent can a predictive behavioural model of a commodity forwarding system be constructed
> using controlled packet stimuli and externally observable responses?

A useful gap analysis must identify a body of work that answers a **nearby** question but not this
one. It is not enough to say "no paper uses this exact phrase." The gap must be at the level of
method, evidence or object of study.

## 2. What existing literatures actually study

| Literature | Object of study | Typical evidence | What it answers | What it does not answer |
|---|---|---|---|---|
| Benchmarking standards (RFC 1242/2544/2889/4814/5180/9004) | Performance of a device under defined traffic | External generator/receiver; aggregate metrics | Throughput, latency, loss, back-to-back behaviour | Which internal path a packet takes; eligibility rules; flow-table lifecycle |
| OpenFlow switch characterisation (OFLOPS, OFLOPS-SUME, open testing framework) | Programmable switches with an exposed control plane | Packet-level measurements plus switch counters/rules | Feature behaviour, performance limits, conformance gaps | Opaque commodity router acceleration; black-box eligibility inference |
| Differential switch validation (SwitchV) | SDN switch vs a P4 model | Generated packets; model comparison | Whether a switch matches a known model | Discovering the model when it is unknown |
| Active automata learning (L\*, TTT, LearnLib, Mealy/timer/register learning) | Software/protocol state machines | Membership and equivalence queries | A finite-state model under explicit assumptions | How to build a reliable membership oracle from an opaque forwarding device |
| Symbolic network learning (NetKAT automata) | Network programs / symbolic automata | Queries over symbolic inputs | A symbolic model of a program's semantics | Physical measurement, observer effects, hardware eligibility |
| Packet classification and flow tables | Classifier/table designs | Algorithmic analysis, simulations, rule sets | Design trade-offs, lookup/update costs, eviction strategies | Which design a closed device uses, inferred from external packets |
| Network verification (Header Space, Libra, Minesweeper, Batfish) | Network configurations | A model of forwarding semantics | Whether a property holds under the model | Discovering/validating the model from the device |
| Fingerprinting and tomography | Device identity, path/link properties | Remote timing, TTL, SNMP, end-to-end statistics | Coarse hidden properties | Per-flow acceleration state and eligibility predicates |
| Hardware offload architecture | Offload engines and APIs | White-box source/API, performance tests | How offload works and what it accelerates | Black-box inference of eligibility from external behaviour |
| Measurement science and reproducibility | Measurement validity, uncertainty, artifacts | Calibration, uncertainty budgets, artifact review | How to make and report a defensible measurement | A device-specific inference method |

## 3. The gap hypothesis

**Gap statement (provisional):**

> The searched literature does not contain a directly equivalent study that combines (a) stateful
> black-box inference, (b) opaque commodity-router forwarding behaviour, (c) acceleration
> eligibility and flow-table lifecycle, (d) explicit separation of black-box, instrumented and
> source-derived evidence, (e) observer calibration and uncertainty quantification, and (f)
> reproducible open artifacts.

Each ingredient exists somewhere. The gap is the **combination** and the **object of study**, not
the invention of active learning, packet classification or benchmarking.

### Why the combination is not trivial

1. **Oracle construction.** Active learning assumes membership queries. A physical router does not
   expose a reset button for flow state, and a packet stimulus may change the state needed for the
   next query. The method must design resets, isolation and observation.
2. **Output alphabet.** The observable output is not a clean label. It is a packet (or absence),
   a timing distribution and a possible capture failure. The method must model `unknown` and
   measurement error.
3. **State abstraction.** Flow tables, timers and resource counters can make the state space large
   or unbounded. The method must choose an abstraction and report its domain.
4. **Observer effects.** Instrumentation can change the path. Track B must be separated from Track A
   and its effect bounded.
5. **Model misspecification.** The device may not be finite-state, deterministic or representable
   by the chosen hypothesis class. The method must detect and report this rather than return a
   confident wrong model.
6. **Unidentifiability.** Some properties may be observationally equivalent under the allowed
   stimuli. A credible method must say so.

## 4. Nearest neighbours and why they do not close the gap

### OFLOPS / OFLOPS-SUME

These are the closest methodological precedents. They characterise OpenFlow switches with packet
measurements and expose performance/feature behaviour. They do not target an opaque commodity
router's undocumented acceleration pipeline, and they generally benefit from control-plane
visibility and programmable rules. Their measurement discipline is an input to our method, not a
solution to the black-box eligibility problem.

### SwitchV

SwitchV validates a switch against a P4 model. It is excellent at finding discrepancies when a
model exists. Forwarding Atlas's problem is to discover a model when the device is opaque and the
model is unknown. SwitchV could become a Phase II comparison tool if a programmable reference
implementation is available, but it does not replace black-box inference.

### Active Learning of Symbolic NetKAT Automata

This is the closest learning-theory neighbour. It learns symbolic automata for network programs.
It assumes a symbolic semantics and a query interface; it does not address physical packet
measurement, hardware eligibility or observer effects. It is a strong candidate for the model
representation and for Phase II, but it does not close the measurement gap.

### Network tomography and fingerprinting

These show that external observations can infer hidden properties. Their granularity is different:
device identity, clock skew, link-level performance. They do not infer per-flow acceleration state
or eligibility predicates. They contribute uncertainty-aware inverse-problem thinking, not a
solution.

### Hardware offload literature

This literature explains what offload engines do and how to program them. It is mostly white-box
and performance-oriented. It generates candidate eligibility features and table models, but it does
not infer them from external observations.

## 5. What would falsify the gap claim

The gap claim is falsified if a verifiable study is found that does all of the following:

1. treats an opaque commodity forwarding device as a black-box stateful system;
2. infers acceleration eligibility and/or flow-table lifecycle from external observations;
3. reports ambiguity, uncertainty or model misspecification;
4. separates black-box from instrumented/source evidence; and
5. provides a reproducible artifact or a sufficiently detailed method to replicate.

A weaker falsification is a study that solves a substantial subset so directly that the remaining
work is engineering rather than research. In that case, Forwarding Atlas should reposition itself as
a replication, extension or negative-result study, not claim a new gap.

## 6. What would count as a contribution even if the gap is smaller than hoped

- A rigorous **negative result**: the method fails on a real device in a way that reveals a fundamental
  identifiability limit.
- A **replication** of known learning methods on a new class of system, with a calibrated measurement
  interface.
- A **methodological integration**: a reproducible experiment schema, evidence policy and uncertainty
  budget that others can reuse.
- A **model-misspecification benchmark**: synthetic DUTs that expose when a learner would overclaim.
- A **platform inventory** that corrects public misconceptions about MT7621/EdgeOS offload.

These are legitimate outcomes. The project should not manufacture a novelty claim to avoid them.

## 7. Threats to this gap analysis

| Threat | Effect | Mitigation |
|---|---|---|
| Search coverage gaps | A directly equivalent study may exist but was not indexed/found | Document queries; invite counterexamples; update the review when found |
| Paywalled work | Industrial or recent work may be invisible | Search preprints, author pages, vendor material; state the limitation |
| Terminology mismatch | The same idea may use different words ("offload detection", "fast-path inference") | Expand query vocabulary; ask domain experts |
| Grey literature | Vendor internal work may solve it without publication | Cannot verify; state as unknown |
| Scope creep | The gap may be split into many small, already-solved problems | Keep the combination and object of study explicit |
| Novelty bias | The author may overstate the gap | Use "provisional"; require a falsification test; welcome counterexamples |

## 8. Conclusion

The defensible claim is narrow:

> In the searched corpus, no directly equivalent study was identified that infers the stateful
> acceleration behaviour of an opaque commodity router from external observations with calibrated
> uncertainty and reproducible artifacts.

That is a **research-gap hypothesis**. Phase I does not prove it. Phase II should try to falsify it
by finding prior art, by testing whether the method works, and by reporting either outcome.
