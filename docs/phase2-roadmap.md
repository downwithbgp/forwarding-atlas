# Phase II roadmap (proposed)

**Status:** Proposal only. **No physical experiment is authorized.** Phase II begins only after the
owner reviews the Phase I package, passes the physical execution gate and authorizes a specific
device, topology, risk tier and window.

Phase I produced the method, synthetic evidence, platform inventory, measurement plan and safety
framework. Phase II asks whether the method survives contact with a real forwarding device.

**Refined ordering:** [`physical-experiment-plan-v2.md`](physical-experiment-plan-v2.md) supersedes the
stage ordering below. It moves measurement-host calibration ahead of every DUT measurement and makes
port-pair differentiation a prerequisite for any offload claim. The gates and risk tiers in this
document remain in force and are not relaxed.

## Phase II-C status

Phase II-C is an off-device qualification attempt, not a physical experiment. Its frozen layered
learner failed the withheld confirmatory evaluation (sensitivity 0.85, false-positive rate 0.15), so
the methodology does not qualify and no physical programme is authorized by it. The confirmatory set
is synthetic: no independent confirmatory real-packet qualification was completed and no baseline
learner was run on the withheld set. See [`phase2c/continuation.md`](phase2c/continuation.md),
[`phase2c/closure-review.md`](phase2c/closure-review.md) and
[`../analysis/phase2c-confirmatory.md`](../analysis/phase2c-confirmatory.md).

## 1. Objective

Construct and validate a predictive behavioural model of the MT7621-based EdgeRouter X using
controlled packet stimuli and externally observable responses, with calibrated uncertainty and an
honest account of what cannot be identified.

The objective is not to "prove" a particular internal mechanism. It is to determine what the
external evidence supports, what it leaves ambiguous, and what is unidentifiable with the available
instrumentation.

## 2. Preconditions

| Precondition | Status | Evidence needed |
|---|---|---|
| Owner authorization | **Not granted** | Signed authorization record per the physical gate |
| Dedicated/isolated device | **Not confirmed** | Dedicated ER-X or isolated test ports/VLAN + independent management |
| Equipment inventory | **Incomplete** | Pi 4 availability, NIC timestamping, PTP/clock, capture hosts |
| Measurement calibration | **Plan only** | Bypass baseline, timestamp resolution, clock drift, capture loss |
| Frozen predictions | **Not frozen** | Commit/timestamp predictions before the first physical observation |
| Rollback/recovery | **Not tested** | Config backups, exact rollback, independent console |
| Responsible disclosure | **Policy ready** | Apply immediately if a security-sensitive finding appears |

If any precondition is missing, Phase II is blocked or limited to R0 read-only inventory.

## 3. Stages and gates

### P2.0 — Read-only inventory and measurement calibration (R0/R1)

**Goal:** establish the device identity and the measurement baseline without changing forwarding
configuration.

- Confirm model, board revision, firmware, kernel, package inventory and interface topology.
- Read-only capture of the relevant configuration and counters.
- Establish the isolated topology and independent management.
- Calibrate the generator/receiver and capture path on a bypass/direct link.
- Measure timestamp resolution, clock offset/drift, capture loss, host jitter and NIC offload
  effects.
- Record the measurement uncertainty budget.

**Gate:** calibration report accepted; isolation attested; no production traffic or configuration
change.

### P2.1 — Port-pair differential controls (R1)

**Goal:** separate the embedded switch fabric from the SoC/PPE/CPU paths before testing offload.

- Compare matched stimuli on `eth1↔eth2` (switch-only candidate) and `eth0↔eth1` (SoC-traversing
  candidate).
- Use known L2 versus routed L3 traffic.
- Verify positive and negative capture controls.
- Measure latency/loss with the calibrated apparatus.

**Gate:** the switch-versus-SoC contrast is understood well enough that later "fast path" results
cannot be attributed to the wrong block.

### P2.2 — Packet-structure matrix (R1)

**Goal:** infer candidate eligibility boundaries.

- Frame size and payload invariance.
- IPv6 extension headers and fragmentation.
- VLAN, VXLAN and SRv6/SRH.
- UDP, TCP, ICMPv6, traffic class, flow label, hop limit.
- Matched-length and valid/invalid controls.

**Gate:** at least one feature boundary is either identified or shown to be unidentifiable within
the tested domain; no physical claim beyond the evidence.

### P2.3 — Temporal state (R1)

**Goal:** model first-packet, warm-up, idle expiry, re-establishment and burst/bidirectional effects.

- First-packet/warm-up sequences.
- Idle-interval sweeps with interval-censored analysis.
- Burst and reverse-traffic controls.
- Control-plane interference checks (ND, routing, timers).

**Gate:** a state model or an explicit ambiguity/unidentifiability result; timing claims within the
calibrated uncertainty.

### P2.4 — Resource limits and hashing (R1/R2)

**Goal:** test finite table capacity, occupancy, candidate collisions and load-dependent transitions.

- Flow-count sweeps with a fixed probe flow.
- Candidate collision sets based on source-derived hypotheses and key-field variation.
- Matched-occupancy controls.
- Throughput/latency/loss/reordering curves with a bypass baseline.
- Track B counters if the device exposes them.

**Gate:** capacity/collision claims are interval estimates with controls; negative results are
preserved; load experiments stay within the authorized envelope.

### P2.5 — Configuration canaries (R2, isolated device only)

**Goal:** test how configuration changes affect established state.

- Offload enable/disable with established flows.
- Route, neighbour, firewall, VLAN and encapsulation changes.
- No-op and unrelated-change controls.
- Rollback and stale-state correctness checks.

**Gate:** isolated device, full backup, tested rollback, independent management, stop-on-correctness-
violation. The production ER-X is not used.

### P2.6 — Model comparison and replication (R1)

**Goal:** compare frozen predictions with observations and attempt independent replication.

- Freeze Track A predictions before comparing with Track C implementation evidence.
- Compare rule-learning and L\* models on held-out stimuli.
- Report ambiguity, misspecification and unidentifiability.
- Repeat on a second device or platform if available.
- Publish the negative results.

**Gate:** a predictive model with held-out accuracy and uncertainty, or a defensible negative/
unidentifiability result; independent review.

## 4. Equipment requirements

| Item | Phase I status | Phase II need |
|---|---|---|
| Dedicated ER-X or isolated test device | Not available/confirmed | Required for R2; strongly preferred for R1 |
| Raspberry Pi 4 | Not confirmed attached | Candidate endpoint; verify `ethtool -T` and calibration |
| Hardware-timestamping NIC | Not available on the development host | Required for sub-microsecond claims |
| PTP-capable clock/network | Not available | Required for two-host one-way delay |
| Independent capture host | Namespace-only so far | Required for physical observation |
| Calibrated generator/receiver | Plan only | Required before timing/throughput claims |
| Console/independent management | Not applicable to Phase I | Required for any configuration canary |
| Recovery media/backups | Not applicable | Required for R2/R3 |

## 5. Success criteria

Phase II succeeds if it produces one or more of:

1. a predictive model of the tested device's forwarding behaviour with stated domain, uncertainty
   and held-out accuracy;
2. a rigorous ambiguity result showing which mechanisms are observationally equivalent under the
   available stimuli;
3. an unidentifiability result showing what cannot be determined with the available instrumentation;
4. a reproducible negative result that refines or falsifies the Phase I hypotheses;
5. an independently reviewed evidence package that another researcher can reproduce.

A result that says "the method did not work on this device, for these reasons" is a success if it is
honest and reproducible.

## 6. Stop conditions

- Wrong-path/leakage or loss of independent management.
- Production service degradation or unexplained configuration change.
- Stale accelerated state violating a policy (correctness failure).
- Resource pressure, thermal/power anomaly or capture loss beyond the calibration.
- Any deviation from the authorized experiment or traffic envelope.
- A security-sensitive finding requiring responsible disclosure.

Stop, preserve evidence, restore the baseline and report.

## 7. Non-goals

- Production router optimisation or deployment.
- Firmware development, module loading or register-level exploitation.
- Exploit development or vulnerability weaponisation.
- Third-party network testing without authorization.
- A universal model that claims to explain all MT7621 behaviour.
- A novelty claim based only on a failed literature search.

## 8. Deliverables

- Owner-authorized physical experiment package with manifests and calibration records.
- Updated platform inventory with experimentally supported / contradicted / unknown labels.
- Model artifacts and held-out validation.
- Negative, ambiguous and unidentifiable results.
- Responsible-disclosure record, if applicable.
- Publication-readiness re-audit.

## 9. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| No dedicated device | R2 blocked; production risk | Use R0/R1 only; acquire/borrow a dedicated unit |
| No hardware timestamps | Timing claims unresolved | Use same-host differential design or obtain timestamping NIC |
| Vendor firmware divergence | Upstream source misleads | Freeze Track C hypotheses; test on target; label source-derived |
| Observer effects | False path inference | Instrumentation on/off paired experiments |
| Model misspecification | False confidence | Validation pass; ambiguity reporting; independent replication |
| Production impact | Safety/ethical breach | Physical gate; isolated device; bounded execution |
| Security-sensitive finding | Disclosure risk | Stop, preserve minimal evidence, follow responsible disclosure |

## 10. Relationship to Phase I

Phase I artifacts that Phase II will use directly:

- [`../experiments/specifications/registry.yaml`](../experiments/specifications/registry.yaml) —
  experiment definitions and controls.
- [`../research/methodology/measurement-plan.md`](../research/methodology/measurement-plan.md) —
  calibration and uncertainty.
- [`../research/methodology/instrumentation-feasibility.md`](../research/methodology/instrumentation-feasibility.md) —
  tool capabilities.
- [`../platforms/mediatek/mt7621/open-questions.md`](../platforms/mediatek/mt7621/open-questions.md) —
  platform unknowns.
- [`safety/physical-execution-gate.md`](safety/physical-execution-gate.md) — authorization gate.
- [`publication-readiness.md`](publication-readiness.md) — publication audit.
- [`../analysis/phase1-synthetic-results.md`](../analysis/phase1-synthetic-results.md) — synthetic
  methodology evidence.

## 11. Approval

Phase II is **not approved**. A named owner, device, risk tier, window and rollback plan must be
recorded before any physical work. The first authorized action should be read-only inventory, not
packet generation.
