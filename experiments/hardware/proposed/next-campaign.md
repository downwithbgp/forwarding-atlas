# Proposed first physical campaign

**Status:** Proposal only. No experiment is authorized or executed. The external D2 recovery gate and
the coexistence assessment currently block live work.

> **Phase IV-A supersedes this IPv4/IPv6 comparison** with the IPv6-native design in
> [`ipv6-r1.md`](ipv6-r1.md). This Phase III record is preserved as history; the IPv4 control is no
> longer the recommended experiment.

## 1. Recommendation

The first campaign should be a **bounded R1 path-discrimination experiment**: compare an IPv4 flow and
an IPv6 flow across a switch-only port pair and a SoC-traversing port pair, with first-packet versus
steady-state observation and independent ingress/egress capture.

This is more informative than a throughput benchmark and lower risk than an offload toggle or a FOE
write. It directly tests whether the current EdgeOS path treats IPv4 and IPv6 differently and whether
the observed difference is attributable to the SoC/PPE path rather than the embedded switch.

## 2. Hypothesis

**H-P3-01:** Under the current EdgeOS configuration, an eligible IPv4 TCP flow on the SoC-traversing
path shows a measurable first-packet/steady-state discontinuity consistent with hardware offload,
while a matched IPv6 TCP flow does not (or shows a different discontinuity), and the switch-only
control shows no such difference.

**Falsification:** the IPv4 and IPv6 flows show the same behavior on both port pairs, or the
switch-only control shows the same discontinuity, or the observation is explained by capture loss,
timestamp resolution or traffic-generation limits.

## 3. Exact envelope

| Item | Proposed value |
|---|---|
| Tier | R1 (traffic only; no configuration change) |
| Topology | T1: `eth0↔eth1` (SoC path) and `eth2↔eth3` (switch-only control); independent management |
| Stimuli | IPv4 TCP and IPv6 TCP, one flow each; first packet + 30 s steady state |
| Rate | ≤ 10 Mbps per flow; ≤ 2 flows; ≤ 120 s total per repetition |
| Repetitions | 3 per condition, randomized order |
| Capture | Both endpoints; positive control (expected egress) and negative control (wrong egress) |
| Observation | exact packet semantics, inter-packet timing, CPU/exception counters where supported |
| Configuration | No change; record the baseline hash and offload status |
| Abort | unexpected port, loop, loss > 1 %, router unresponsive, resource alarm, config drift |
| Recovery | Stop traffic; verify baseline; no state to roll back |
| Evidence | Raw captures stored locally; only sanitized summaries published |

## 4. Expected observations

| Condition | If hardware offload is active | If only software forwarding |
|---|---|---|
| IPv4, SoC path, first packet | Higher latency / CPU involvement | Similar to steady state |
| IPv4, SoC path, steady state | Lower CPU per packet; possible timing discontinuity | No discontinuity |
| IPv6, SoC path | Different from IPv4 if IPv6 is not offloaded | Same as IPv4 software path |
| Switch-only pair | No SoC/PPE discontinuity | No discontinuity |

The experiment cannot prove the PPE mechanism by itself. It can falsify an IPv6-offload claim and
narrow the candidate set. A follow-up R2 offload-toggle or R3 FOE-state observation would be needed for
mechanism evidence.

## 5. Prerequisites

1. The D2 recovery is cleared by its owner; the H7-P lock reports free.
2. A fresh read-only baseline is captured against the current configuration (redacted).
3. The owner authorizes the R1 window and the exact command manifest.
4. The isolated topology and independent capture are verified.
5. The positive/negative controls pass before the treatment.
6. No concurrent timing-sensitive campaign is active.

## 6. Why not a throughput benchmark

A throughput benchmark can show that the device is fast without showing which path executed the
packets. It does not distinguish the switch, the PPE, the CPU and the measurement apparatus. The R1
differential design produces a falsifiable path claim at lower risk.

## 7. Follow-up

If R1 shows a credible IPv4/IPv6 difference:

- R2: compare offload enabled vs disabled with a tested rollback.
- R3 (dedicated/recoverable device only): observe FOE state/exception reasons and test a narrowly
  scoped entry.

If R1 shows no difference, the IPv6-offload candidate is weakened and the next campaign should target
the QoS/queue or accounting candidates instead.
