# Physical execution gate

**Status:** Defined. A single owner-authorized, read-only R0 inspection was executed on
2026-12-07 (`docs/phase5b/r0-record.md`); it recorded kernel, firmware and HNAT hook status
only. No R1 or higher-risk physical execution is authorized.
**Applies to:** any future experiment that sends traffic to, configures, observes or otherwise
touches a physical router or switch.
**Phase I:** historically, the production EdgeRouter X had not been contacted, logged into,
reconfigured or used to generate traffic; Phase I executed only synthetic and isolated
Linux-namespace experiments.

---

## 1. Purpose

The production EdgeRouter X is not an expendable research specimen. A physical experiment can
change forwarding state, interrupt service, expose production topology or create a security risk.
This gate makes the conditions for physical work explicit and auditable before any packet is sent.

The gate is deliberately conservative. It is easier to approve a bounded read-only inventory than a
configuration-changing experiment. Each risk tier requires its own authorization; passing a lower
tier does not authorize a higher one.

## 2. Scope

This gate applies to:

- the owner's production EdgeRouter X and any future dedicated or borrowed router;
- any device connected to the owner's production network;
- any experiment that generates, captures or redirects traffic;
- any configuration change, firmware action, module load, register access or offload change;
- any instrumented observation (Track B) on a physical device.

It does not apply to the synthetic DUT or to disposable Linux network namespaces that are isolated
from production and contain no production addresses or traffic. Those remain covered by the
repository's test discipline and the contribution rules.

## 3. Phase I prohibitions

The following are prohibited in Phase I and remain prohibited unless a later, explicit authorization
says otherwise:

- router login or remote interrogation;
- production packet generation or injection;
- port, VLAN, bridge or interface configuration changes;
- firmware installation, upgrade, downgrade or recovery-mode operation;
- kernel module loading or unloading;
- register, MMIO or debugfs access on the production device;
- offload configuration changes;
- production traffic capture or mirroring;
- stress testing, flooding, high-rate traffic or resource exhaustion;
- any action that can interrupt, degrade or reconfigure production service;
- any contact with a third-party network or device without its owner's authorization.

## 4. Gate principles

1. **Owner authorization.** The owner must authorize the specific experiment, device, risk tier,
   window and rollback owner. A generic "you may test the router" is not sufficient.
2. **Isolation.** Prefer a dedicated device. If the production device must be used, isolate the test
   ports/VLANs/prefixes and verify that test traffic cannot reach production.
3. **Least privilege.** Use read-only access where possible. Do not load modules, change firmware or
   touch registers unless the experiment cannot be done otherwise and the risk tier explicitly
   allows it.
4. **Bounded execution.** Every experiment has a maximum rate, flow count, duration, byte count and
   abort condition. A watchdog or independent session limit is required for long runs.
5. **Independent observation.** Capture at the expected and wrong egress points. A positive control
   must prove the observation path works; a negative control must prove it can discriminate.
6. **No production impact.** If the test could affect production service, the answer is no, or a
   maintenance window with a tested rollback and independent management path.
7. **Evidence retention.** Record the device identity, configuration, commands, traffic, captures,
   hashes, timestamps and deviations. Do not retain production payloads or sensitive topology.
8. **Stop and recover.** A stop condition is not negotiable. Stop, preserve evidence, restore the
   baseline and report. Do not improvise around a failed fail-closed check.

## 5. Risk tiers

| Tier | Examples | Mutation | Minimum gate |
|---|---|---|---|
| **R0 — Read-only inventory** | identity, firmware, interfaces, routes, counters, configuration dump | None | Owner authorization; independent management; evidence handling plan |
| **R1 — Isolated functional probe** | low-rate traffic on isolated ports/VLANs; no configuration change | Traffic only | R0 + isolation attestation + bounded traffic + independent observation + positive/negative controls |
| **R2 — Configuration canary** | route/neighbour/firewall/VLAN/offload toggle; established-flow transitions | Configuration | R1 + maintenance window + full backup + tested rollback + named rollback owner + stop conditions |
| **R3 — High-risk experiment** | firmware, modules, registers, stress, global offload, production-adjacent changes | High | R2 + separate explicit owner authorization + dedicated device preferred + recovery media + independent observer + post-run verification |

**The production ER-X is not authorized for R2 or R3 in Phase I.** A future R2/R3 experiment should
use a dedicated device. If no dedicated device exists, the experiment is blocked or deferred.

## 6. Preflight checklist

All items must be checked and recorded before execution.

### 6.1 Authorization and identity

- [ ] Owner authorization record signed and dated (Section 7).
- [ ] Device model, serial/board identity, firmware version, kernel version and package inventory
      recorded (read-only).
- [ ] Risk tier, experiment IDs, expected duration and maximum traffic envelope recorded.
- [ ] Independent management/console path verified.
- [ ] Rollback owner, maintenance window and contact path recorded.
- [ ] The production-service impact assessment is attached; if impact is possible, the experiment is
      R2/R3 and requires the corresponding gate.

### 6.2 Isolation

- [ ] Dedicated device, or isolated test ports/VLANs/prefixes with no production reachability.
- [ ] Test addresses use documentation/ULA space, not production addresses.
- [ ] Test traffic cannot leak to providers or production networks; a negative control verifies this.
- [ ] Capture points see the expected and wrong egress paths; capture filters are recorded.
- [ ] No production credentials, keys or topology are present in the experiment workspace.
- [ ] The measurement hosts have no unintended default route to production during the run.

### 6.3 Backup and rollback

- [ ] `config.boot`, firewall/rules, routes, interfaces, VLANs, offload settings and package
      inventory backed up off-device.
- [ ] Hashes of the backups recorded.
- [ ] Exact rollback commands/configuration prepared and reviewed.
- [ ] Rollback tested on the same device or an equivalent device.
- [ ] Recovery media/console access available for R2/R3.
- [ ] A watchdog or bounded session limit exists for long-running experiments.
- [ ] A post-run baseline comparison is defined.

### 6.4 Measurement validity

- [ ] Generator/receiver capacity calibrated on a bypass/direct link.
- [ ] Timestamp resolution, clock offset/drift and capture loss measured or bounded.
- [ ] NIC offload, GRO/LRO, interrupt coalescing and CPU affinity recorded.
- [ ] Packet sizes/rates within the calibrated envelope.
- [ ] Positive and negative controls included in every run.
- [ ] The analysis plan and uncertainty budget are recorded before execution.

### 6.5 Safety envelope

- [ ] Maximum packet rate, flow count, duration and bytes recorded.
- [ ] CPU, memory, temperature/power and link utilisation limits recorded.
- [ ] Abort thresholds defined (loss of management, wrong-path packet, unexplained config change,
      resource pressure, capture failure, service degradation).
- [ ] On-call/owner contact available during the window.
- [ ] No unattended CI or automated trigger can start the experiment.

## 7. Authorization record

```text
Experiment ID(s): ________________________________________________
Device:            ________________________________________________
Serial/board:      ________________________________________________
Firmware/kernel:   ________________________________________________
Risk tier:         R0 / R1 / R2 / R3
Scope:             ________________________________________________
Traffic envelope:  max rate ____ pps, max flows ____, max bytes ____, max duration ____
Isolation:         dedicated device / isolated ports-VLANs / other: ____________________
Independent mgmt:  console / separate management path: _______________________________
Capture points:    ________________________________________________
Rollback owner:    ________________________________________________
Window:            start __________________ end __________________
Stop conditions:   ________________________________________________
Approved by:       ____________________  Role: ____________________
Date/time:         ________________________________________________
Signature/hash:    ________________________________________________
```

An authorization is scoped to the listed experiment IDs, device, tier and window. It does not
authorize a different experiment, device, firmware or risk tier.

## 8. Independent observation

- At least one observation point must be independent of the device's own counters/logs.
- The expected egress and at least one wrong egress must be observed.
- A positive control must be observed at the expected point in every run.
- A negative control must be absent at the wrong point.
- Capture loss must be measured and reported; a capture failure invalidates drop inference.
- For timing claims, the calibration in
  [`../../research/methodology/measurement-plan.md`](../../research/methodology/measurement-plan.md)
  applies.

## 9. Stop conditions

Stop immediately and preserve evidence on:

- a wrong-path or wrong-provider packet, or an unexplained capture at a sensitive point;
- loss of independent management/console;
- an unplanned configuration change, package change or reboot;
- a stale accelerated flow that violates a new policy (correctness failure);
- abnormal CPU, memory, temperature, power or link behaviour;
- capture loss above the pre-declared threshold;
- any sign of production service degradation;
- any deviation from the authorized experiment or traffic envelope.

Do not continue "to get one more data point". The gate's default is fail-closed.

## 10. Recovery

1. Stop test traffic and disconnect test endpoints if necessary.
2. Preserve captures, logs and the run manifest before changing state.
3. Restore the backed-up configuration and verify the device identity.
4. Reboot only if the recovery plan requires it; verify independent management first.
5. Compare the post-recovery state with the baseline (routes, rules, interfaces, packages, offload).
6. Verify production reachability and service health with the owner.
7. Record the recovery steps, deviations, hashes and timestamps.
8. Report the outcome, including a failed recovery or unexplained residue.

## 11. Evidence and reporting

The run report must include:

- device identity, firmware/kernel and configuration hash;
- authorization record and risk tier;
- exact commands and experiment IDs;
- traffic envelope and actual traffic;
- capture points, filters, loss counters and hashes;
- positive/negative control results;
- observations, uncertainty and negative results;
- deviations, stop events and recovery;
- what the result does and does not establish.

A finite experiment is evidence, not a proof of no leakage or no impact. The report says so.

## 12. Relationship to other documents

- [`../../research/charter.md`](../../research/charter.md) — scope and scientific commitments.
- [`../../research/questions.md`](../../research/questions.md) — research questions.
- [`../../experiments/specifications/registry.yaml`](../../experiments/specifications/registry.yaml) —
  experiment definitions and controls.
- [`../../platforms/mediatek/mt7621/open-questions.md`](../../platforms/mediatek/mt7621/open-questions.md) —
  platform questions that a physical phase must resolve.
- [`responsible-disclosure.md`](responsible-disclosure.md) — security-sensitive findings.
- [`../publication-readiness.md`](../publication-readiness.md) — publication audit.
- [`../phase2-roadmap.md`](../phase2-roadmap.md) — proposed physical phase.

## 13. Current status

**The gate is not passed.** No physical experiment is authorized. The production ER-X remains
untouched. Phase II planning must begin with an equipment inventory and an owner authorization, not
with a packet.
