# Hardware-execution verification methodology

**Status:** Phase III design. No physical experiment is executed. The methodology is for a future
authorized campaign and is not a claim about the current device.

## 1. The question

How do we distinguish a hardware-executed operation from:

- CPU forwarding;
- driver-managed emulation;
- software flow caching;
- switch-only forwarding;
- a measurement artifact;
- reduced logging or changed firewall behavior;
- packet loss or a traffic-generation bottleneck;
- incorrect forwarding?

No single metric is sufficient. High throughput does not prove PPE execution. Low CPU utilization does
not prove correct forwarding. A populated FOE entry does not prove that packets use it. An apparent
latency improvement may originate in the measurement apparatus.

## 2. Evidence hierarchy

| Level | Evidence | What it can support | What it cannot |
|---|---|---|---|
| E1 | Exact packet semantics at ingress and egress | The transformation happened | Which block did it |
| E2 | Independent ingress/egress capture + positive/negative controls | The path is not a measurement artifact | The internal mechanism |
| E3 | Hardware-enabled vs disabled comparison | The hardware state is necessary for the effect | Which hardware block |
| E4 | FOE state/occupancy observation | An entry exists/used | That a specific packet used it |
| E5 | CPU exception/reason observation | The CPU path was or was not taken | The full hardware path |
| E6 | Counter/MIB observation | A counted event occurred | Causality without controls |
| E7 | CPU load/cycles per packet | The CPU did less work | Correctness or the mechanism |
| E8 | Packet-size/flow-count/repetition sensitivity | A hardware resource is implicated | The exact resource |

A claim should combine at least E1 + E2 + one of E3–E5. A performance-only claim is not a
hardware-execution claim.

## 3. Required controls

- **Positive control:** a packet that must be observed at the expected egress; proves the observation
  path works.
- **Negative control:** a packet that must not appear at a wrong egress; proves the path can
  discriminate.
- **Hardware on/off:** the same flow with the hardware feature enabled and disabled; the difference
  must be attributable to the feature, not to load or configuration drift.
- **First packet vs steady state:** separates establishment from accelerated forwarding.
- **Port-pair control:** switch-only (`eth2↔eth3`) vs SoC-traversing (`eth0↔eth1`) for path
  discrimination.
- **Flow-count/size sweep:** distinguishes table/cache/queue effects from per-packet CPU work.
- **Repeated runs:** at least three independent repetitions; report variance.

## 4. Alternative explanations to exclude

| Observation | Alternative explanation | Control |
|---|---|---|
| High throughput | Traffic generator or capture bottleneck | Independent capture, generator calibration |
| Low CPU | Reduced logging, batching, or a different path | Same logging/config, CPU/exception counters |
| Populated FOE | Entry exists but packets use another path | FOE index/exception observation, disable control |
| Latency drop | Measurement clock/queue artifact | Calibrated timestamps, bypass baseline |
| Packet loss | Incorrect forwarding or overload | Exact packet accounting, bounded rate |
| Changed firewall behavior | Policy bypass | Firewall/isolation checks, fail-closed control |
| Switch-only speed | L2 switch, not PPE | Port-pair control, SoC path comparison |

## 5. Procedure

1. **Pre-register** the hypothesis, stimuli, controls, expected observations, falsification criterion,
   resource budget and abort conditions.
2. **Qualify the apparatus** on a bypass/direct link: timestamp resolution, clock offset/drift,
   capture loss, host jitter, NIC offloads.
3. **Establish the baseline**: device identity, firmware, configuration hash, interface/route/VLAN
   state, offload status.
4. **Run positive and negative controls** before the treatment.
5. **Run the treatment** with the hardware feature enabled; capture at both ends.
6. **Run the control** with the feature disabled or the flow made ineligible.
7. **Repeat** the pair at least three times; randomize order where practical.
8. **Analyze** exact packet semantics, path differences, FOE/exception/counter evidence and
   uncertainty.
9. **Stop** on any abort condition; preserve evidence; recover.
10. **Report** what was established, what was not, and the competing explanations that remain.

## 6. Candidate-specific falsification

| Candidate | Falsified if |
|---|---|
| C-001 Proactive IPv6 | No IPv6 FOE entry is created, or packets do not use it, or a stale entry forwards after withdrawal |
| C-002 QoS queue selection | No queue/priority difference is observable under a single-variable change, or the change is explained by the switch |
| C-003 Accounting | Counters do not change with accelerated traffic, or the counter source is not the PPE |
| C-004 Static state | A static entry ages or is ignored, or it cannot be installed before traffic |
| C-005 Policy steering | Packets do not reach the expected destination, or a loop/duplicate appears |
| C-006 Observability | No supported interface exposes the reason/counter without per-packet CPU work |
| C-010 Tunnel reuse | The packet is not transformed as expected, or the transformation is ordinary IPv6 transit only |

## 7. Reporting

- State the evidence level for every claim.
- Preserve negative and ambiguous results.
- Do not upgrade a source-derived expectation to an experimental result.
- Do not use the Phase II-C classifier as a gate; question-specific verification is independent.
- If a security-sensitive finding appears, preserve the evidence and follow the responsible-disclosure
  policy; do not publish exploit-enabling detail.
