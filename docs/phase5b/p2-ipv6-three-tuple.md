# P2 — IPv6 three-tuple capability specification

## Status

**Design only. Not authorized.** P2 is the first proposed unconventional acceleration
campaign. It executes only after P1 establishes the native IPv6 5-tuple lifecycle baseline.
It requires a separate 3-tuple authorization, R3 table observation (reconstructed get-all
and/or separate raw instrumentation), an isolated topology and the H7-P shared lock. No P2
traffic has been sent and no eligibility check has been modified.

**Current actual findings:** P1 has not executed; no `IPV6_3T_ROUTE` observation exists.
This specification is unchanged and is not admitted.

## 1. Question

Can selected non-TCP/UDP IPv6 traffic produce a usable hardware three-tuple forwarding
entry that matches on source address, destination address and next header, and is actually
used for forwarding?

Sub-questions:

| ID | Question |
|---|---|
| P2-Q1 | Does the hardware create an `IPV6_3T_ROUTE` UNBIND entry for a simple non-TCP/UDP packet without extension headers? |
| P2-Q2 | Is `ipv6_3t_route.prot` populated by hardware with exact equality to the controlled next header? |
| P2-Q3 | Does the CPU bind preserve the address and protocol keys? |
| P2-Q4 | Is the BIND entry used for forwarding with independent hit evidence? |
| P2-Q5 | Can multiple eligible packet flows share one hardware entry without changing forwarding or security semantics? |
| P2-Q6 | Do extension-header classes produce a usable 3-tuple entry, or the documented `HAS_OPTION_HEADER` exception? |

P2-Q6 is a later stage. It does not reopen the baseline while Q1–Q5 are unresolved.

## 2. Packet classes and stages

### Stage A — ICMPv6 baseline

- ICMPv6 Echo Request/Reply, next header 58, no extension headers.
- Documentation addresses `2001:db8:fa01::1` and `2001:db8:fa02::1`.
- Payload with a monotonic flow ID and sequence number; the Echo identifier is varied to
  create distinguishable flows that share the 3-tuple key.
- 128-byte payload, no fragmentation, no VLAN, no tunnel.

### Stage B — one additional justified next header

After Stage A is understood, one additional non-TCP/UDP next header may be investigated.
The choice must be justified in writing before traffic: a protocol with a well-formed,
inspectable packet and a plausible forwarding use. ESP (50) and a controlled experimental
next-header value are candidates; neither is selected by this document. The justification
must state why the class is useful, how the packet is constructed and how its semantics are
validated. Do not add a class merely because it is easy to generate.

### Stage C — extension-header classes

Hop-by-Hop, Destination Options, Routing and Fragment headers are tested only after Stage A
establishes a baseline. They are expected to raise `HAS_OPTION_HEADER`; the test determines
whether that expectation is correct. A null result is informative: it bounds the 3-tuple
path.

## 3. Hypotheses

- **H2-1:** the PPE creates an `IPV6_3T_ROUTE` UNBIND entry for a simple ICMPv6 flow with
  no extension header.
- **H2-2:** the entry's source address, destination address and `prot` equal the controlled
  ingress values exactly.
- **H2-3:** the CPU bind preserves those keys.
- **H2-4:** the BIND entry is used for forwarding, with independent hit evidence.
- **H2-5:** two ICMPv6 flows with the same addresses and protocol but different Echo
  identifiers share one 3-tuple entry; flows with different addresses or protocols do not.
- **H2-6:** extension-header packets do not produce a usable 3-tuple entry.

## 4. Traffic matrix

| Flow | Packet class | Source | Destination | Variation | Purpose |
|---|---|---|---|---|---|
| T1 | ICMPv6 Echo | `2001:db8:fa01::1` | `2001:db8:fa02::1` | identifier 0x1001 | 3T baseline |
| T2 | ICMPv6 Echo | `2001:db8:fa01::1` | `2001:db8:fa02::1` | identifier 0x1002 | sharing test with T1 |
| T3 | ICMPv6 Echo | `2001:db8:fa01::2` | `2001:db8:fa02::1` | identifier 0x1003 | different source address |
| T4 | Stage B class | `2001:db8:fa01::1` | `2001:db8:fa02::1` | justified next header | second protocol class |
| T5 | Hop-by-Hop + ICMPv6 | `2001:db8:fa01::1` | `2001:db8:fa02::1` | extension header | negative/Stage C |
| T6 | TCP control | `2001:db8:fa01::1` port 40001 | `2001:db8:fa02::1` port 50001 | TCP | 5T positive control |

- Rate: 20 packets per second for up to 60 s; one retry at 100 packets per second for up to
  30 s only if no bind event is observed. Do not change the binding threshold.
- Three repetitions, randomized order, fresh identifiers where possible.
- T5 is not mixed with T1–T3 in the same run; a negative control must not be attributed to
  the treatment.

## 5. Observations

Use the exact protocol in `docs/phase5a/physical-verification.md`. For each flow record:

- pre-flow entry state and generation (P1 definition: boot ID + observation time; get-all
  has no generation counter);
- CPU reason where available; get-all does not expose it, so record it as unavailable;
- reconstructed get-all tuple and/or raw 80-byte entry if separately authorized; entry
  index from the tuple's `hash_index`; generation where available;
- packet type (`IPV6_3T_ROUTE` or `IPV6_5T_ROUTE`), state (`UNBIND`/`BIND`);
- exact source address, destination address and `prot`;
- independent egress packet semantics;
- hit evidence from the accepted list in `docs/phase5a/physical-verification.md` (a
  supported per-flow counter, an R2 differential, an authorized lab trace or an explicit
  BIND-hit CPU reason; not `pcnt` or the BIND timestamp);
- aging/invalidation and entry reuse.

A nonzero `prot` is not enough. A `prot` that equals the controlled next header only by
coincidence is not enough. The value must be the controlled next header and the entry must
match the controlled addresses.

## 6. Sharing test

The 3-tuple key has no transport identifier. Sharing is expected but must be characterized:

1. Run T1 and T2 concurrently. Record whether one entry or two entries exist. If one entry
   is used, verify that both Echo identifiers are delivered separately and that neither
   flow is dropped, duplicated or misrouted.
2. Run T1 and T3. Different source addresses must produce different keys; verify separate
   entries or an explicit collision disposition.
3. Run T1 and T4. Different next headers must produce different keys; verify the packet type
   and `prot`.
4. If T1 and T2 share an entry, verify that the forwarding treatment (route, egress, L2
   rewrite, policy) is identical for both. If the treatment would differ, a shared entry is
   a semantic violation, not a capability.
5. Do not install an ACL, classifier or policy rule to differentiate the flows. The existing
   hardware behavior is the object of study.

## 7. Controls

| Control | Expected | Purpose |
|---|---|---|
| C0 pre-flow absence | no live entry | establishes the baseline |
| C1 TCP 5T control | a 5T entry is created | confirms the PPE path is working |
| C2 non-matching tuple | no match to the target entry | negative packet-semantic control |
| C3 extension-header packet | `HAS_OPTION_HEADER` or no 3T entry | bounds the Stage C claim |
| C4 capture completeness | sent/received sequence counts agree | excludes capture loss |
| C5 generation tracking | no old entry matches a new flow | excludes reuse artifacts |

## 8. Decision table

| Q1 creation | Q2 exact prot | Q3 preserved | Q4 hit | Conclusion |
|---|---|---|---|---|
| yes | yes | yes | yes | 3-tuple path supported for the tested class |
| yes | no | — | — | representation/ownership question; do not modify eligibility |
| yes | yes | no | — | bind defect; preserve snapshots |
| yes | yes | yes | no | delivery only; hardware hit unproven |
| no | — | — | — | no usable 3-tuple path for the tested class |

A null result for ICMPv6 does not prove that no non-TCP/UDP class can work. It bounds the
tested class and firmware.

## 9. Authorization and constraints

- P1 must be complete and its baseline accepted before P2 starts.
- Separate 3-tuple and R3 authorization; isolated lab topology; H7-P lock.
- Do not modify packet eligibility checks, parser mode, binding threshold or flow-label
  mode before the existing hardware behavior is established.
- Do not combine P2 with the P3 flow-label experiment.
- Do not use extension headers as a baseline; they are Stage C only.
- Do not claim transport-independent forwarding from one ICMPv6 flow.
- No production-kernel instrumentation; any lab-only snapshot remains a separate
  authorization.

## 10. What P2 cannot establish

- that arbitrary non-TCP/UDP IPv6 traffic is hardware-forwarded;
- that encrypted or extension-header traffic is eligible;
- that shared hardware state is safe under different policy treatments;
- flow-label semantics (P3);
- behavior on another firmware or configuration.

## 11. Safety

No P2 traffic, table read or eligibility change is authorized by this document. P2 is a
specification for a future gate.
