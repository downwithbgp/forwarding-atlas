# Forwarding Atlas — Research Charter

**Version:** 0.1.0 (Phase I)
**Date:** 2026-12-06
**Status:** Research foundation. No physical experiments have been executed. No results from the
production device are reported.
**Owner and maintainer:** Vadim Petrov

This charter is a plan and a set of commitments. It is not a report of findings. Where it states a
platform fact, the fact must be traceable to a public source or labelled owner-reported. Where it
states a hypothesis, the hypothesis must be falsifiable.

---

## 1. Mission

Establish a rigorous, open, reproducible methodology for constructing **predictive behavioural
models of commodity forwarding hardware** from externally observable evidence, without requiring
proprietary silicon documentation, vendor SDKs or privileged hardware instrumentation.

The first specimen is a MediaTek MT7621-based Ubiquiti EdgeRouter X running EdgeOS 3.0.1. The
research question is deliberately broader than one device: the methodology should be transferable to
other forwarding platforms, and the limits of inference should be stated explicitly.

This is a scientific investigation, not a router optimisation project. The project values
falsifiable hypotheses, controlled experimentation, reproducibility, uncertainty quantification and
intellectual honesty above impressive-sounding conclusions.

## 2. Central research question

> **To what extent can a predictive behavioural model of a commodity forwarding system be
> constructed using controlled packet stimuli and externally observable responses?**

A predictive model is a function that maps an externally specified situation — packet, ingress,
configuration, history and time — to a distribution over externally observable outputs, together
with an explicit statement of uncertainty. It is not a claim about the physical implementation
unless separate evidence supports that claim.

## 3. Subsidiary questions

The central question is decomposed in [`questions.md`](questions.md). In summary:

1. Can switching, accelerated routing and software forwarding be reliably distinguished from the
   outside?
2. Can the eligibility predicates for hardware acceleration be inferred?
3. Can stateful flow establishment and expiration behaviour be modelled?
4. Can resource constraints, table contention and possible hashing behaviour be inferred?
5. Can differences between protocol semantics and implementation limitations be isolated?
6. Can the effects of configuration changes on established forwarding state be predicted?
7. Which architectural properties are fundamentally unidentifiable using the available
   instrumentation?
8. Can the experimental methodology generalise to unrelated forwarding platforms?

## 4. Scope

### 4.1 In scope

- Black-box and instrumented inference of forwarding behaviour on commodity Ethernet routers and
  switches, with an IPv6-first experimental design.
- A sourced architectural inventory of the MediaTek MT7621 platform, explicitly separating what is
  documented, source-derived, experimentally supported, hypothesised, contradicted and unknown.
- A reproducible methodology for stimulus design, controls, observation schemas, run manifests,
  uncertainty analysis and model selection.
- A synthetic DUT that exercises the methodology without touching production hardware.
- A safety and authorization framework for a future, separately authorized physical phase.
- Public, citable artifacts: documentation, data, code and negative results.

### 4.2 Out of scope

- Router performance tuning, firmware development, package development for EdgeOS, or deployment.
- Exploit development, vulnerability weaponisation, or bypassing security controls.
- Production traffic capture, production packet generation, port/VLAN changes, firmware
  installation, module loading, register access, offload reconfiguration, stress testing or service
  interruption during Phase I.
- Vendor SDKs, proprietary development tools, confidential documentation, or vendor cooperation as
  a precondition.
- Purchasing additional hardware. The inventory is limited to equipment already available.
- Claims about silicon-level behaviour that are not supported by evidence appropriate to that
  claim.
- General Internet measurement, scanning of third-party networks, or testing devices without
  explicit authorization.
- A universal model of "the network". The unit of analysis is a device (or a defined subsystem)
  under a stated configuration and environment.

### 4.3 First specimen

The first specimen is the owner's production EdgeRouter X. It is **not** an expendable research
unit. Phase I does not contact it. The device's presence establishes the research target; it does
not authorize experiments. A future physical phase requires either a dedicated device or a
separately authorized, isolated test configuration with a recovery plan.

## 5. Scientific commitments

1. **Falsifiability.** Every substantive hypothesis has an observation that would count against it.
   Hypotheses that cannot be falsified with available instrumentation are labelled as such and are
   not treated as findings.
2. **Controls.** Positive controls demonstrate that an effect can be observed; negative controls
   demonstrate that absence of an effect is not an artefact of the measurement path. A missing
   observation is not automatically evidence of a missing behaviour.
3. **Uncertainty.** Measurement uncertainty, observation loss, timing resolution and model
   ambiguity are reported. The project does not claim nanosecond or microsecond accuracy without
   calibration evidence.
4. **Reproducibility.** Experiments have versioned definitions, deterministic seeds where
   applicable, run manifests, dependency and environment records, and a documented analysis path.
5. **Negative results.** Failed hypotheses, null results and ambiguous outcomes are preserved. They
   are evidence about the limits of the method.
6. **Provenance.** Source-derived claims cite a specific public artifact and, where possible, a
   pinned commit or version. Observations cite a run manifest. Synthetic results are labelled
   synthetic.
7. **No manufactured results.** A deliverable may be marked incomplete. It may not be completed with
   invented data, invented citations or an unsupported conclusion.
8. **Pre-registration where practical.** For a physical experiment, the hypothesis, stimuli,
   controls, expected observations and stopping conditions are frozen before execution, with a
   timestamp and commit hash. Exploratory analysis is labelled exploratory.
9. **Blinding honesty.** If prior knowledge makes blinding impossible, the report says so. An
   experiment is not described as blinded when the analyst knows the expected outcome.
10. **Scope discipline.** The complete device is not the silicon. The silicon is not the driver. The
    driver is not EdgeOS. These distinctions are maintained in every claim.

## 6. Evidence tracks

The project maintains three distinct investigation tracks. They may inform one another, but their
evidence is not silently merged.

### Track A — Black-box inference

**Allowed evidence:** packet inputs, packet outputs, timing, externally visible packet
transformations, and the experimental configuration that the observer deliberately sets.

**Excluded as evidence within this track:** internal counters, register contents, driver
implementation details, debug logs that reveal internal state, and vendor source code. Such
information may generate hypotheses, but a Track A conclusion must stand on external observation
alone.

**Principal risks:** observer effects, capture loss, timing resolution, stimulus artefacts, and
observational equivalence between different internal mechanisms.

### Track B — Instrumented inference

**Allowed evidence:** CPU utilisation, interrupt activity, forwarding counters, driver telemetry,
system logs and other supported instrumentation, subject to an explicit observer-effect analysis.

**Requirements:** state what is measured, at what resolution, with what overhead, and whether the
act of measurement can change the observed path. Track B results are not automatically Track A
results.

### Track C — Implementation archaeology

**Allowed evidence:** publicly available Linux drivers, OpenWrt patches, vendor documentation,
datasheets, GPL source releases and other lawful public artifacts.

**Requirements:** identify what the source says, what version or commit it applies to, and what it
does not establish. Upstream Linux behaviour is not equivalent to EdgeOS behaviour. A source-derived
expectation is not an observation.

### Cross-track discipline

- A Track C hypothesis may be frozen and timestamped before a Track A experiment, so that prediction
  and observation can be compared.
- A Track B measurement may explain a Track A anomaly, but the explanation is labelled as
  instrumented evidence.
- When tracks disagree, the disagreement is the finding. It is not resolved by preferring the more
  convenient track.

## 7. Phase boundaries

### Phase I — Research foundation (this phase)

- Build the local repository, charter, literature review, hypothesis registry, platform inventory,
  methodology, safety framework and synthetic demonstration.
- Execute only synthetic and isolated Linux namespace experiments.
- Do not contact the production ER-X.
- Do not publish the research package or create a release without owner review.

**Exit criteria:** the Phase I deliverables in the README are present and internally consistent; the
test suite passes; the synthetic inference demonstration either recovers the synthetic rules or
reports ambiguity/inconsistency honestly; the publication-readiness audit is complete; and the
physical-execution gate is defined.

### Phase II — Authorized physical characterization (proposed, not authorized)

- Requires an explicit owner authorization, a dedicated or isolated device, verified network
  isolation, bounded execution, independent observation, abort conditions and a recovery procedure.
- Begins with low-risk, read-only or narrowly scoped experiments. Offload reconfiguration, firmware
  changes and stress tests require separate, higher authorization.
- The Phase II roadmap is in [`../docs/phase2-roadmap.md`](../docs/phase2-roadmap.md).

### Publication gate

Publication is a separate decision from technical completion. Before publication, the repository
must pass the audit in [`../docs/publication-readiness.md`](../docs/publication-readiness.md):
credentials, personal information, production addresses/topology, sensitive captures, third-party
intellectual property, attribution, unsupported claims and employer-confidential material.

## 8. Definitions

| Term | Working definition |
|---|---|
| **Forwarding behaviour** | The externally observable relationship between a packet stimulus, ingress, configuration, history and time, and the resulting output(s), drops, transformations and timing. |
| **Path** | A distinguishable forwarding mechanism or sequence of mechanisms, inferred from observable differences. A path label is a model variable, not a proven physical location. |
| **Accelerated path** | A forwarding mechanism whose observable behaviour differs from the baseline software path under matched conditions. The term does not by itself prove that a particular silicon block handled the packet. |
| **Eligibility predicate** | A predicate over packet, ingress, configuration and state that determines whether a flow or packet is eligible for an accelerated path. |
| **Flow** | A set of packets that the device treats as sharing forwarding state, provisionally identified by a stated key (for example, an IPv6 5-tuple plus encapsulation context). The true key is a hypothesis. |
| **Observation** | A recorded external outcome: egress port, packet bytes, drop, timing, or an explicitly modelled unknown. |
| **Model** | A mathematical object mapping histories and stimuli to predicted observations with uncertainty. |
| **Predictive equivalence** | Two models produce the same observable predictions on the tested domain. It is not proof of physical identity. |
| **Unidentifiability** | A property that cannot be determined from the available observations, even with unlimited repetitions, because the observation map is not injective or the property is outside the observable domain. |
| **Observer effect** | A change in the system's behaviour caused by the measurement apparatus or by the act of observation. |
| **Synthetic DUT** | A deterministic software device with hidden rules, used to test the inference methodology. It is not a model of the MT7621. |

## 9. Governance

- **Owner:** Vadim Petrov. The owner controls publication, physical execution and any change to the
  safety boundary.
- **Decision records:** consequential engineering or scientific decisions are recorded in
  [`../docs/adr/`](../docs/adr/). ADRs state the context, options, decision and consequences.
- **Hypothesis registry:** hypotheses have stable IDs and statuses in
  [`hypotheses/registry.yaml`](hypotheses/registry.yaml). Status changes require evidence and a
  commit message that identifies the evidence.
- **Experiment definitions:** versioned under [`../experiments/`](../experiments/). A run records the
  definition hash, code commit, environment and seed.
- **Review:** substantial changes receive an independent review pass for correctness, safety,
  evidence labels and reproducibility. Review is not a substitute for replication.
- **Retention:** negative results and failed runs are retained in the repository history. Large
  captures or generated artifacts may live outside the repository if the manifest records their
  hash and location; production data is never committed.

## 10. Safety, ethics and law

- The production ER-X is not an expendable test unit. It remains untouched in Phase I.
- No experiment may target a device or network without explicit authorization from its owner.
- No credentials, private keys, personal information, production addresses, topology or sensitive
  captures may be committed.
- Any security-sensitive behaviour discovered later follows the responsible-disclosure policy in
  [`../SECURITY.md`](../SECURITY.md).
- The project complies with applicable law and the terms of use of the systems it studies. Where
  those terms are unclear, the default is not to test.
- The project does not imply sponsorship or endorsement by any employer, laboratory, vendor or
  standards body.

## 11. Independence and licensing

Forwarding Atlas is an independent personal research project. It is not affiliated with or endorsed
by ESnet, Lawrence Berkeley National Laboratory, the U.S. Department of Energy, Ubiquiti Inc.,
MediaTek Inc., or any other organisation.

Software is Apache-2.0; original documentation is CC BY 4.0; original publishable data is CC0-1.0.
See [`../LICENSES/README.md`](../LICENSES/README.md).

## 12. Revision history

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-12-06 | Initial Phase I charter. No physical experiments executed. |
