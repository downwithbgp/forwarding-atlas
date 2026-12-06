# Controls

Controls are not paperwork. They are how the project distinguishes a device behaviour from a
measurement artefact. Every experiment in the registry names at least one positive and one negative
control.

## 1. Control taxonomy

| Control | Purpose | Example |
|---|---|---|
| **Positive control** | Prove the observation path can see the expected effect. | A known-good packet is observed at the expected egress with the expected bytes. |
| **Negative control** | Prove the observation path can discriminate. | A packet sent to a different port/flow is not observed at the expected egress. |
| **Bypass baseline** | Measure the apparatus without the DUT. | Direct link or loopback at the same packet size/rate. |
| **Offload-disabled control** | Compare against a configuration where the candidate path is unavailable. | Same topology with offload disabled (only in an authorized physical phase). |
| **Matched-length control** | Remove serialization/MTU as an explanation. | Header variants padded to the same effective length. |
| **Matched-occupancy control** | Remove global table occupancy as an explanation. | Collision candidate vs non-collision pair at equal flow count/rate. |
| **No-op control** | Measure the effect of the act of changing configuration. | Same commit/rollback procedure with no semantic change. |
| **Unrelated-change control** | Prove a change is specific to the affected flow. | Change an unrelated route/prefix and verify the probe is unchanged. |
| **Capture-loss control** | Distinguish device drop from observer drop. | Sequence-numbered stream; compare sender/receiver/capture counters. |
| **Wrong-path control** | Detect leakage or misdirection. | Deliberate probe on a port where the packet must not appear. |

## 2. Positive-control rules

A positive control must:

- use the same observation point, filter and capture configuration as the experiment;
- traverse the same measurement path (same NIC, same host, same capture buffer) where possible;
- be repeated in every run, not only once at the start;
- be recorded in the run manifest.

A positive control that works only on a different path is not a control for the experiment.

## 3. Negative-control rules

A negative control must:

- be expected **not** to produce the effect under test;
- be distinguishable from "the experiment failed to run";
- exercise the same observation path as the experiment;
- have a plausible reason to be negative (wrong port, wrong protocol, ineligible flow, unrelated
  prefix).

If the negative control also produces the effect, the experiment is confounded, not successful.

## 4. Capture-loss and observation validity

A missing packet is ambiguous. Before treating it as a drop:

1. check the positive control at the expected egress;
2. check the negative control at the wrong egress;
3. check sender and receiver counters;
4. check capture drop counters and sequence gaps;
5. check whether the packet was fragmented, transformed or redirected;
6. check whether the capture filter matched the actual packet.

Only then is a drop a candidate device observation.

## 5. Isolation controls

- The lab topology is physically or logically isolated from production.
- No production addresses, prefixes, VLANs or credentials appear in the experiment.
- The measurement hosts have no default route to production during the experiment unless explicitly
  required and authorized.
- The DUT has independent management/console access.
- A rollback procedure is tested before a configuration-changing experiment.
- A watchdog or bounded session limit exists for long-running experiments.

## 6. Controls for configuration experiments

Configuration changes are the highest-risk experiments. Require:

- a no-op control (same commit/rollback procedure, no semantic change);
- an unrelated-change control (a change that should not affect the probe);
- an affected-flow positive control (the change should affect this flow);
- an independent observation point;
- a pre-change backup and a tested rollback;
- a stop condition for stale-state correctness violations;
- a named rollback owner and maintenance window.

## 7. Controls for model experiments

- **In-class positive control:** a synthetic DUT whose ground truth is in the learner's hypothesis
  class must be identified exactly.
- **Misspecification negative control:** a synthetic DUT outside the hypothesis class must produce
  an inconsistency or ambiguity report, not a confident exact match.
- **Held-out validation:** the learned model is tested on sequences not used for learning.
- **Seed control:** the same scenario across multiple deterministic seeds; report per-seed outcomes.
- **Noise control:** `unknown` observations must not be silently converted into negative outcomes.

## 8. What controls do not prove

A finite set of controls is evidence, not a proof of no leakage or no confounding. The report states
the control coverage and its limits. "No wrong-path packet was observed" is weaker than "the
positive and negative controls passed and the capture-loss rate was below the stated threshold."
