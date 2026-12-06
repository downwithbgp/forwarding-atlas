# Stimulus and control matrix

This is the human-readable map of the experiment registry. The full per-experiment definitions are
in [`registry.yaml`](registry.yaml). The matrix is **incremental**: later stages depend on earlier
measurement-validity and control gates.

## 1. Packet structure

| Dimension | Levels | Experiment(s) | Primary hypotheses |
|---|---|---|---|
| Ethernet frame size | 64, 128, 256, 512, 1024, 1518, 9000 B | EXP-PKT-001 | H-001, H-009 |
| Payload content | zeros, pseudo-random, repeating, header-like | EXP-PKT-001 | H-001 |
| VLAN tagging | untagged, single, double | EXP-PKT-003 | H-007 |
| IPv6 traffic class | 0, 46, 255 | EXP-PKT-004 | H-001, H-014 |
| IPv6 flow label | 0, 1, pseudo-random, constant | EXP-PKT-004 | H-001, H-005 |
| IPv6 hop limit | 1, 2, 64, 255 | EXP-PKT-004 | H-014 |
| UDP / TCP / ICMPv6 | three protocol families | EXP-PKT-004 | H-014 |
| IPv6 extension headers | none, hop-by-hop, destination, routing, fragment, combinations | EXP-PKT-002 | H-006, H-014 |
| Fragmentation | atomic, first, non-first, reassembled | EXP-PKT-002 | H-006 |
| SRv6/SRH | none, 1/2/4 segments | EXP-PKT-003 | H-007 |
| VXLAN | none, VXLAN | EXP-PKT-003 | H-007 |
| IPv4 control | separately identified, not primary | future control | H-019 |

**Design note:** matched-length controls are mandatory. A difference that can be explained by
serialization or MTU is not evidence of an eligibility rule.

## 2. Temporal behaviour

| Dimension | Levels | Experiment(s) | Primary hypotheses |
|---|---|---|---|
| First packet | packet index 1..16 | EXP-TEMP-001 | H-002, H-015 |
| Flow warm-up | 1, 2, 3, 4, 8, 16 packets | EXP-TEMP-001 | H-002 |
| Inter-packet interval | minimum-safe to 100 ms | EXP-TEMP-001, EXP-TEMP-003 | H-002, H-005 |
| Idle expiration | 1 ms to 300 s | EXP-TEMP-002 | H-005 |
| Re-establishment | after idle, after flush, after config change | EXP-TEMP-002, EXP-CFG-001 | H-005, H-008 |
| Burst behaviour | burst size 1..128 | EXP-TEMP-003 | H-002, H-018 |
| Bidirectional vs unidirectional | forward-only, matched reverse, low-rate reverse | EXP-TEMP-003 | H-002, H-005 |

**Design note:** a long idle interval may exceed the authorization window. The experiment reports an
interval-censored estimate, not a false point value.

## 3. Resource behaviour

| Dimension | Levels | Experiment(s) | Primary hypotheses |
|---|---|---|---|
| Concurrent flows | 1 to 16,384 | EXP-RES-001 | H-003, H-013 |
| Flow-key family | 5-tuple, flow-label, destination | EXP-RES-001 | H-003, H-004 |
| Occupancy/activity ratio | all-active, half-active, mostly-idle | EXP-RES-001 | H-003 |
| Candidate hash collisions | candidate-collision, matched non-collision, bucket variants | EXP-RES-002 | H-004 |
| Key-field variation | ports, addresses, flow label, protocol | EXP-RES-002 | H-004 |
| Throughput transitions | 1% to 110% of calibrated link rate | EXP-RES-003 | H-009, H-013 |
| Latency distributions | ECDF/quantiles at each rate | EXP-RES-003 | H-009 |
| Packet loss/reordering | sequence accounting | EXP-RES-003 | H-013 |

**Design note:** the candidate hash is a hypothesis, not a known fact. A negative collision result
does not prove the table is unhashed; it may mean the candidate hash is wrong.

## 4. Configuration semantics

| Dimension | Levels | Experiment(s) | Primary hypotheses |
|---|---|---|---|
| Offload enabled/disabled | before/after/during established flow | EXP-CFG-001 | H-008 |
| Routing change | affected vs unaffected prefix | EXP-CFG-002 | H-008 |
| Neighbour change | reachable/unreachable, stale entry | EXP-CFG-002 | H-008 |
| Firewall policy change | allow/deny transition | EXP-CFG-002 | H-008 |
| VLAN change | tag/untag/port membership | EXP-CFG-002 | H-007, H-008 |
| Encapsulation change | VXLAN/SRv6 on/off | EXP-CFG-002 | H-007, H-008 |
| Offload-enabled vs offload-disabled | matched topology and traffic | EXP-CFG-001 | H-002, H-003, H-008 |

**Design note:** a stale accelerated flow that violates a new policy is a correctness finding, not
merely a performance result. It requires immediate stop and preservation of evidence.

## 5. Measurement validity and controls

| Dimension | Levels | Experiment(s) | Primary hypotheses |
|---|---|---|---|
| Loopback/direct-link baseline | known path | EXP-MEAS-001 | H-009, H-012 |
| Instrumentation on/off | counters, capture, both | EXP-MEAS-001 | H-012 |
| Host load | idle, busy, isolated CPU | EXP-MEAS-001 | H-009, H-013 |
| Positive control | known-good packet | EXP-CTRL-001 | H-016 |
| Negative control | wrong port/protocol | EXP-CTRL-001 | H-016 |
| Capture loss | sequence gaps/counters | EXP-CTRL-001 | H-016 |

**Design note:** a timing difference smaller than the calibrated uncertainty is not reported as an
effect. Absence of a packet at one observation point is not a drop unless the positive and negative
controls pass.

## 6. Model experiments

| Scenario | Learner | Expected outcome | Experiment |
|---|---|---|---|
| Baseline synthetic DUT | hypothesis elimination | exact rule recovery | EXP-MODEL-001 |
| Baseline synthetic DUT | L\* | behaviourally equivalent Mealy machine | EXP-MODEL-001 |
| Ambiguous synthetic DUT | both | non-singleton ambiguity set, no fabricated single answer | EXP-MODEL-001 |
| Misspecified synthetic DUT | hypothesis elimination | inconsistency, not a confident wrong answer | EXP-MODEL-001 |
| Noisy observer | both | `unknown` observations preserved; reduced confidence | EXP-MODEL-001 |

## 7. Execution order and gates

```text
G0  Measurement validity (EXP-MEAS-001, EXP-CTRL-001)
      |
G1  Packet-structure boundaries (EXP-PKT-001..004)
      |
G2  Temporal state (EXP-TEMP-001..003)
      |
G3  Resource limits (EXP-RES-001..003)
      |
G4  Configuration semantics (EXP-CFG-001..002)
      |
G5  Model comparison and ambiguity reporting (EXP-MODEL-001)
```

A gate fails if its controls do not pass, if the apparatus limit is not established, or if the
authorization does not cover the next stage. A failed gate is a result; it is recorded, not skipped.
