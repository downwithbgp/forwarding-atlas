# Limitations

This document records the limitations of Phase I and of the methodology more generally. It is
deliberately conservative. A limitation that is named can be managed or tested; a limitation that is
hidden becomes an overclaim.

## 1. Phase I limitations

### 1.1 No physical experiments

Phase I is an off-device research foundation. No packet has been sent to the production EdgeRouter X,
no login has been attempted, and no configuration has been changed. Consequently:

- no claim in this repository is `experimentally-supported` on the target;
- all executable results are `synthetic` or generic-Linux namespace evidence;
- the platform inventory is document- and source-derived, not validated on the specimen;
- the measurement plan is a plan, not a calibration result.

### 1.2 The only ER-X is production

The available EdgeRouter X is the owner's production router. It is not an expendable test unit. There
is no dedicated lab ER-X, no spare unit and no confirmed isolated test VLAN/port. A physical phase
therefore requires either a dedicated device or a carefully authorized isolated configuration. This
is a hard constraint, not a scheduling inconvenience.

### 1.3 Limited equipment inventory

The confirmed local environment is the development host, a KVM virtual machine. No Raspberry Pi 4 was found attached
via USB, serial or PCI. The presence of other computers on the network was not probed, because that
would require network discovery that is outside the Phase I safety boundary. The inventory is
therefore incomplete by design.

Implications:

- no hardware timestamping or PTP hardware clock is available on the development host;
- the virtio NIC is not representative of a bare-metal measurement NIC;
- generator/receiver capacity and host scheduling jitter are uncalibrated;
- a physical phase needs an explicit equipment inventory and calibration, not an assumption that
  "the Pi is around somewhere".

### 1.4 Measurement-host limitations

The development host is a virtual machine with a virtio network device. Virtualisation adds scheduling and I/O
paths that can dominate sub-millisecond timing. The available timestamping capabilities are
software-only. Therefore:

- no nanosecond or microsecond accuracy claim is made;
- latency comparisons must be calibrated against a known bypass/loopback path;
- CPU and interrupt measurements may reflect the hypervisor as much as the device under test;
- capture loss and host scheduling jitter must be measured, not assumed away.

### 1.5 Public-source limitations

The platform inventory relies on public documentation, upstream Linux source, OpenWrt history and
vendor material. Public sources may be incomplete, outdated, ambiguous or applicable to a different
hardware revision. Vendor documentation may describe a feature without specifying the shipped
configuration. Upstream source may differ from the vendor kernel. The inventory labels each claim
accordingly.

### 1.6 Literature-search limitations

The literature review is systematic but not exhaustive. It uses a documented set of queries and
sources, but:

- search indexes have coverage gaps;
- paywalled work may be invisible;
- non-English work is underrepresented;
- vendor and standards material is not indexed like academic literature;
- the absence of a directly equivalent study is not proof of novelty.

The gap analysis is therefore a **provisional research-gap analysis**, not a novelty claim.

### 1.7 Synthetic DUT limitations

The synthetic DUT is a methodology test article. It is not a model of the MT7621. In particular:

- its rules, timers, hash function and resource limits are invented for testing;
- its determinism is a design choice, not a claim about hardware;
- its model family overlaps with the rule learner's hypothesis class, creating a circularity risk;
- the L\* learner operates on a small abstract alphabet and a bounded time domain;
- the synthetic results do not establish that the physical device is learnable, finite-state or
  deterministic.

The misspecification and ambiguity scenarios are intended to expose some of these limits, but they
cannot eliminate them.

### 1.8 Single-researcher and single-device limitations

The project currently has one researcher and one target device. There is no independent replication,
no inter-rater reliability for path classification, and no second hardware sample to estimate
device-to-device variation. A physical result from one ER-X would not automatically generalise to
other ER-X units, firmware versions or MT7621 implementations.

## 2. Methodological limitations

### 2.1 Observational equivalence

Different internal mechanisms can produce identical external observations. A learned model is a
predictive model, not a physical explanation. When two mechanisms are observationally equivalent on
the allowed stimulus domain, the project must report ambiguity rather than choose the more
interesting story.

### 2.2 Finite hypothesis classes

The rule learner can only identify a hypothesis that is in its class. If the true rule is outside
the class, the correct outcome is an inconsistency report, not a nearest-neighbour guess. The
synthetic misspecification scenario tests this, but the physical device may fail in ways the
synthetic scenario does not anticipate.

### 2.3 Bounded stimulus domains

Every experiment has a finite stimulus budget. A property may be identifiable in principle but not
within the budget. Results are therefore conditional on the tested domain. "Not observed" is not
"does not exist".

### 2.4 Active learning assumptions

L\* assumes a deterministic, resettable system with a finite input/output alphabet and reliable
membership queries. The synthetic DUT satisfies these assumptions by construction. A physical device
may have:

- long or non-resettable state;
- nondeterministic timing;
- observations that are missing or noisy;
- an input alphabet that is too large to enumerate;
- state that depends on real time rather than discrete ticks.

The Phase I implementation includes `unknown` observations but not a general probabilistic or
real-time model. Those are Phase II research topics.

### 2.5 Timing and causality

Latency is an indirect signal. A difference may be caused by the forwarding path, queueing,
interrupt coalescing, host scheduling, capture loss, or a combination. Causal attribution requires
controls and calibration. The project does not infer a path from a single latency sample.

### 2.6 Protocol complexity

IPv6 extension headers, fragmentation, SRv6 and VXLAN create a large combinatorial stimulus space.
Testing every combination is infeasible. The methodology uses a structured matrix, but interactions
may be missed. Invalid or ambiguous packets can also produce protocol-mandated drops that are not
implementation limitations.

### 2.7 Configuration-engine effects

EdgeOS configuration commits are not necessarily atomic, and the dataplane may not update
instantaneously. A physical experiment that changes configuration must separate configuration-engine
effects, control-plane convergence and dataplane state transitions. Phase I does not execute such
changes.

### 2.8 Observer effects

Track B instrumentation can change the behaviour it measures. Counters, debug logging, CPU load and
interrupt affinity can alter path selection or timing. The project requires paired
instrumentation-on/off experiments, but the synthetic DUT can only model observer effects
explicitly; it cannot validate the model against real hardware.

## 3. Evidence and publication limitations

- **No target evidence.** Nothing in this repository establishes how the production ER-X actually
  behaves.
- **No security testing.** The project does not test for vulnerabilities, and it does not authorize
  exploit development.
- **No production data.** Production addresses, topology, captures and credentials are excluded.
- **No third-party source code.** The repository cites public code but does not copy it
  unnecessarily.
- **No employer affiliation.** The project is independent; it does not represent any employer,
  laboratory or funder.
- **No peer review yet.** Phase I artifacts have not been peer-reviewed. Review comments may change
  claims, methods or conclusions.

## 4. What would reduce uncertainty

| Limitation | Mitigation |
|---|---|
| No dedicated ER-X | Acquire or borrow a dedicated unit; or design an isolated, owner-authorized test configuration with independent management and recovery. |
| No hardware timestamps | Use a NIC with hardware timestamping and a PTP-capable clock; calibrate against a known bypass. |
| No Pi 4 confirmed | Complete an equipment inventory; verify power, cooling, NIC and timestamping capabilities before planning. |
| No target evidence | Execute the Phase II gate; freeze predictions before observation. |
| Synthetic circularity | Add misspecified DUTs, independent model families and held-out stimuli; report ambiguity. |
| Single device | Test a second unit or a second platform; report device-to-device variation. |
| Search coverage | Expand databases, include non-English sources, ask domain experts, update the search log. |
| No replication | Publish artifacts and invite independent replication; record failed replications. |

## 5. What this phase must not conclude

Phase I must not conclude that:

- the MT7621 has any particular flow-table size, hash function, timeout or eligibility rule;
- EdgeOS behaves like upstream Linux or OpenWrt;
- the synthetic DUT's behaviour generalises to the ER-X;
- the absence of an observed effect in the synthetic experiments means the physical device lacks it;
- the methodology is novel merely because the literature search did not find an equivalent study;
- a path label from the synthetic DUT is a silicon-level explanation.

These are all `Unknown` or `Hypothesised` until the relevant evidence exists.
