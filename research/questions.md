# Research questions

This document operationalises the central question and its subsidiaries. Each question has an ID, a
statement, the observations that could answer it, the tracks that can contribute, and a
falsification or discrimination criterion. The status field records what is currently established;
in Phase I most answers are **open** or **synthetic-only**.

The question IDs are stable and are referenced by the hypothesis registry and experiment
specifications.

---

## Q0 — Central question

> **To what extent can a predictive behavioural model of a commodity forwarding system be
> constructed using controlled packet stimuli and externally observable responses?**

**Operational form:** For a bounded stimulus domain (packet features, ingress, configuration
transitions, time and history), can we produce a model whose predictions on held-out stimuli are
accurate within a stated uncertainty, without using internal state or source code as evidence?

**Observations:** held-out packet outcomes, path-class predictions, timing distributions, model
ambiguity sets, calibration residuals.

**Tracks:** A primarily; B for uncertainty and observer-effect analysis; C for hypothesis generation
and comparison.

**Discrimination criterion:** A model is useful if it predicts held-out observations better than a
null model (for example, "all packets take the same path") under a pre-declared loss function and
uncertainty interval. It is not useful merely because it fits the training stimuli.

**Status:** open. Synthetic demonstration in progress.

---

## Q1 — Distinguishing switching, accelerated routing and software forwarding

> Can switching, accelerated routing and software forwarding be reliably distinguished from
> externally observable packet responses?

**Why it matters:** "Fast path" is not one mechanism. A device may switch in hardware, route in an
accelerated flow engine, or forward in software. Confusing these categories produces false
architectural claims.

**Observations:** output port and packet transformations; latency distributions; behaviour under
first-packet versus subsequent-packet stimuli; response to configuration that enables or disables a
candidate mechanism; resource-contention transitions; differences between bridged and routed
traffic.

**Tracks:** A, with B for counter corroboration and C for candidate mechanisms.

**Discrimination criterion:** A path classification is supported only if candidate explanations make
different predictions on a stimulus that is actually executed. A latency difference alone is not
sufficient unless the measurement path is calibrated and alternative explanations (queueing, host
scheduling, capture loss) are excluded.

**Status:** open. The synthetic DUT deliberately exposes a path label for ground truth; that label
is not available on the real device.

---

## Q2 — Inferring hardware-acceleration eligibility predicates

> Can the eligibility predicates for hardware acceleration be inferred from external behaviour?

**Why it matters:** The set of packets eligible for an accelerated path is a core behavioural
property. It may depend on frame length, protocol, extension headers, fragmentation, VLAN tags,
encapsulation, flow state and configuration.

**Observations:** path-class transitions as a function of packet features; first-packet versus
steady-state behaviour; table occupancy; configuration changes; differential responses to paired
stimuli that differ in one feature.

**Tracks:** A primarily; C for candidate feature lists; B for corroboration.

**Discrimination criterion:** A predicate feature is supported if changing only that feature changes
the predicted path class in a controlled experiment, with positive and negative controls, and if
competing explanations (MTU, parser rejection, flow-key change, measurement artefact) are ruled out.

**Status:** open. The synthetic DUT uses a parameterised predicate; recovering it is a methodology
test, not an MT7621 finding.

---

## Q3 — Stateful flow establishment and expiration

> Can stateful flow establishment and expiration behaviour be modelled?

**Why it matters:** Accelerated forwarding is usually flow-based. The first packet may be slow; a
flow may be installed, refreshed, aged out or evicted. A model that ignores state will mispredict
transitions.

**Observations:** first-packet versus subsequent-packet behaviour; inter-packet interval effects;
idle periods; re-establishment after expiry; behaviour after configuration changes; bidirectional
versus unidirectional traffic.

**Tracks:** A, with B for counter/timer corroboration and C for candidate timer mechanisms.

**Discrimination criterion:** A state model is supported if its predicted transition times and
post-transition outcomes match held-out observations within calibrated uncertainty. A timeout value
is not identified if the observations are equally consistent with several timeout/refresh policies.

**Status:** open. The synthetic DUT includes a tick-based idle timeout; the learner can recover it
only within the resolution of the chosen stimuli.

---

## Q4 — Resource constraints, table contention and hashing

> Can resource constraints, table contention and possible hashing behaviour be inferred?

**Why it matters:** A finite flow table, bounded associativity, hash collisions and eviction policies
can produce non-obvious interference between flows. Global occupancy may not explain all
observations; per-bucket contention may.

**Observations:** path transitions as the number of concurrent flows increases; interference between
specific flow pairs; recovery after flows expire; sensitivity to flow-key variation; throughput and
latency transitions; packet loss or reordering.

**Tracks:** A primarily; B for occupancy counters where available; C for candidate table designs.

**Discrimination criterion:** A capacity or collision hypothesis is supported if it predicts which
flows interfere and which do not, beyond a simple "table is full" model. A capacity estimate is
labelled an interval, not a point, unless the experiment resolves the boundary.

**Status:** open. The synthetic DUT includes set-associative hash buckets; the inference engine tests
whether collision structure can be recovered from black-box observations.

---

## Q5 — Protocol semantics versus implementation limitations

> Can differences between protocol semantics and implementation limitations be isolated?

**Why it matters:** A device may drop a packet because the protocol requires it, because the parser
does not support a valid extension, because the packet exceeds a configured size, or because the
accelerated path declines it. These are different findings.

**Observations:** differential behaviour of valid versus invalid packets; packets that are
semantically equivalent but syntactically different; extension-header permutations; fragmentation
cases; ICMPv6 versus UDP/TCP; IPv6 versus IPv4 controls.

**Tracks:** A, with C for parser/implementation hypotheses.

**Discrimination criterion:** A protocol-semantic explanation is supported only if the behaviour is
predicted by the relevant standard and is not better explained by a measured implementation limit.
An implementation-limit explanation requires a boundary experiment, not just a single rejection.

**Status:** open. No physical experiments.

---

## Q6 — Configuration changes and established forwarding state

> Can the effects of configuration changes on established forwarding state be predicted?

**Why it matters:** Changing a route, neighbour, firewall policy, VLAN or offload setting may
preserve, invalidate or silently bypass established accelerated state. The observable effect may be
delayed or hidden by existing flows.

**Observations:** behaviour of established flows before, during and after a configuration change;
new flows after the change; repeated changes; rollback; control-plane convergence; differences
between offload-enabled and offload-disabled configurations.

**Tracks:** A, with B for state counters and C for configuration-engine behaviour.

**Discrimination criterion:** A state-transition model is supported if it predicts both the
immediate and the delayed effects of a change on held-out flows, including cases where the change
does not affect them.

**Status:** open. The synthetic DUT models a flush-on-offload-change option; the real device's
behaviour is unknown.

---

## Q7 — Fundamental unidentifiability

> Which architectural properties are fundamentally unidentifiable using the available
> instrumentation?

**Why it matters:** A credible research programme must state what it cannot learn. Claiming to infer
silicon internals from packet timing is a common overreach.

**Candidate unidentifiable properties:** exact hash function, exact eviction policy, internal queue
occupancy, silicon-level arbitration, register values, firmware behaviour that has no external
effect, and mechanisms that are observationally equivalent under all allowed stimuli.

**Observations:** not directly observable; the analysis is an argument about the observation map,
the stimulus domain and observational equivalence.

**Tracks:** A (limits), B (whether instrumentation expands the observable domain), C (whether source
knowledge breaks the equivalence, without turning source knowledge into an observation).

**Discrimination criterion:** A property is *not* declared unidentifiable merely because one
experiment failed. The argument must show that no stimulus in the allowed domain can distinguish the
candidate models, or that the measurement uncertainty is larger than the predicted effect.

**Status:** open. The charter commits to reporting this explicitly.

---

## Q8 — Generalisation to other platforms

> Can the experimental methodology generalise to unrelated forwarding platforms?

**Why it matters:** A method that only works on one device is a case study, not a methodology. The
project should separate platform-specific findings from portable method.

**Observations:** the same experiment definitions and inference code applied to a second synthetic
DUT or, later, a different physical device; changes needed to the abstraction; transfer of
eligibility features and state models.

**Tracks:** A and C; B depends on the platform.

**Discrimination criterion:** The methodology generalises if the same schema, control discipline and
inference loop can be applied with only platform-specific stimulus adapters and hypothesis classes,
and if the method reports model misspecification rather than forcing a familiar model.

**Status:** open. Phase I provides one synthetic DUT and a platform-neutral schema; it does not prove
generalisation.

---

## Cross-cutting questions

### Q9 — Measurement validity

> Are the observed differences caused by the device under test, or by the measurement apparatus?

**Observations:** calibration runs with a known loopback or bypass; generator/receiver capacity;
timestamp resolution; clock drift; capture loss; host scheduling jitter; NIC offload effects;
interrupt coalescing; serialisation overhead.

**Status:** plan only. The development host has no hardware timestamping and is a virtual machine; this is a named
limitation, not a hidden assumption.

### Q10 — Model selection and uncertainty

> When multiple models fit the observations, how should the project represent and reduce ambiguity?

**Observations:** hypothesis elimination, posterior or version-space size, discriminating
experiments, held-out predictive accuracy.

**Status:** synthetic demonstration. The rule learner reports an ambiguity set; the L\* learner
reports the learned machine and its validation domain.

### Q11 — Reproducibility and provenance

> Can an independent researcher reproduce the result from the repository?

**Observations:** clean-environment test, deterministic seeds, run manifests, dependency versions,
pinned sources, documented commands.

**Status:** implemented for synthetic and namespace paths; physical provenance is future work.
