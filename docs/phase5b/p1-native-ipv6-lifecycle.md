# P1 — native IPv6 hardware lifecycle execution package

## Status

**Design only. Not authorized.** P1 is the first physical campaign after R0. It requires an
owner-granted observation interval, an R3 authorization for raw table observation, an
isolated topology and the H7-P shared lock. No P1 traffic has been sent and no table has
been read.

## 1. Scientific question

Does native IPv6 TCP/UDP traffic cause the PPE to create a hardware-owned UNBIND entry,
populate the IPv6 lookup fields, preserve them through the CPU bind, and then use the BIND
entry for forwarding, with aging and invalidation consistent with the proposed ownership
model?

Five sub-questions:

| ID | Question |
|---|---|
| P1-Q1 | Does native IPv6 TCP and UDP traffic produce hardware-learned UNBIND entries? |
| P1-Q2 | Are the expected lookup fields populated by hardware with exact equality to the controlled ingress tuple? |
| P1-Q3 | Are those fields preserved during binding? |
| P1-Q4 | Is the resulting BIND entry actually used for forwarding? |
| P1-Q5 | Do aging and invalidation behave consistently with the proposed ownership model? |

P1 is deliberately narrower than a performance benchmark. It observes the lifecycle of a
small number of controlled flows; it does not measure throughput, latency or capacity.

## 2. Authorization and gates

| Gate | Requirement |
|---|---|
| G2 | Owner grants the bounded interval and the sibling projects confirm no conflict. |
| G3 | R0 identity check matches the acquired shipping firmware. |
| G4 | Separate R3 authorization for the raw table diagnostic; diagnostic ABI and consistency qualified. |
| R1 | Explicit traffic authorization for the exact P1 packet matrix and rate. |
| R2 | If temporary isolated addressing changes the ER-X configuration, an explicit R2 authorization, backup and tested rollback; otherwise the configuration must remain byte-identical. |
| Topology | Isolated IPv6-only path through the ER-X, with no production traffic. |
| Recovery | Maintenance window, local power, console and recovery package available. |
| Lock | H7-P union lock held for the whole session. |
| Threshold | The shipping binding-rate configuration is observed, never changed. |

P1 does not itself authorize R1 traffic, an R2 configuration change, an R3 table read, a
kernel replacement, module load, register write, FOE write, ACL installation, parser-mode
change or production instrumentation. If the shipping diagnostic cannot provide a raw,
consistent pre/post-bind entry, P1 stops at the diagnostic boundary; the lab-only
instrumentation in `docs/phase5a/physical-verification.md` is a separate proposal.

## 3. Topology and endpoints

### Preferred topology

The ER-X is temporarily isolated from production in an owner maintenance window. Two
endpoints attach to two ER-X ports on an isolated IPv6-only segment:

```
Endpoint A --- ER-X port 1 --- [ER-X routing/PPE] --- ER-X port 2 --- Endpoint B
                                   |
                              management/console
                                   |
                              independent observer
```

- No production LAN, no default route to production, no IPv4.
- Documentation prefix `2001:db8:fa01::/64` on the A side and
  `2001:db8:fa02::/64` on the B side; endpoint addresses `...::1` and `...::2`.
- No VLAN, PPPoE, extension header, fragmentation or multicast in the baseline.
- The ER-X configuration is unchanged from the pre-window baseline except for the temporary
  isolated addressing required by the owner-approved topology. Any such change must be
  explicit in the authorization, backed up and reversed at teardown.
- Management access uses the independent path; it does not carry experiment traffic.

If the owner does not approve temporary isolation, P1 remains blocked. A production-VLAN
VXLAN or an overlay tunnel is not a substitute for a native IPv6 path; the outer tunnel
would change what the PPE sees.

### Candidate endpoints

| Endpoint | Evidence | Role | Caveat |
|---|---|---|---|
| Development host | one virtio NIC, software timestamps, namespaces, capture tools | controller, generator, capture, analysis | paravirtual; not an independent physical host |
| Owner's existing Linux VM | 20 CPUs, ~50 GB RAM, virtio NIC, software timestamps | second endpoint or controller, if attached to the isolated segment | currently on the production LAN; an isolated attachment requires owner approval |
| Owner's Raspberry Pi 4 | 2 GB, ARM64, wired Ethernet, local console | independent physical endpoint or capture witness | currently assigned to printing; owner confirmation and a maintenance arrangement are required |
| Capture tap / SPAN | not confirmed | independent packet capture | preferred, not required for basic semantic validation |

No endpoint is reconfigured or contacted in this phase. The development host and the
owner's Linux VM are sufficient for a first run if the owner confirms an isolated
attachment; the Raspberry Pi 4 improves independence but is not a precondition for R0 or
for the P1 design.

## 4. Traffic matrix

All flows are native IPv6, well-formed, unfragmented and without extension headers.

| Flow | Protocol | A address | A port | B address | B port | Purpose |
|---|---|---|---|---|---|---|
| F1 | TCP | `2001:db8:fa01::1` | 40001 | `2001:db8:fa02::1` | 50001 | 5T lifecycle, TCP tuple 1 |
| F2 | TCP | `2001:db8:fa01::1` | 40002 | `2001:db8:fa02::1` | 50002 | 5T lifecycle, TCP tuple 2 |
| F3 | TCP | `2001:db8:fa01::1` | 40003 | `2001:db8:fa02::1` | 50003 | 5T lifecycle, TCP tuple 3 |
| F4 | UDP | `2001:db8:fa01::1` | 40004 | `2001:db8:fa02::1` | 50004 | 5T lifecycle, UDP tuple 1 |
| F5 | UDP | `2001:db8:fa01::1` | 40005 | `2001:db8:fa02::1` | 50005 | 5T lifecycle, UDP tuple 2 |
| F6 | UDP | `2001:db8:fa01::1` | 40006 | `2001:db8:fa02::1` | 50006 | 5T lifecycle, UDP tuple 3 |

The packet manifest records the full 128-bit address and the 16-bit port separately.

- Payload: 128 bytes, containing a monotonic `flow_id` and sequence number.
- Rate: 20 packets per second per flow for up to 60 s; if no bind event is observed, one
  retry at 100 packets per second for up to 30 s. Do not exceed 100 packets per second per
  flow. Do not change the binding threshold.
- Repetitions: three distinct tuples per protocol (F1–F3 TCP, F4–F6 UDP), each run once in
  randomized order. Each tuple is an independent repetition. Do not reuse a tuple until its
  entry is confirmed aged or invalidated.
- Total traffic is small (tens of thousands of packets), low-rate and bounded.
- The actual `PPE_BIND_LMT_0`/`PPE_BIND_LMT_1` values, if readable under R3, are recorded
  before traffic. If they are not readable, the observed packet count at
  `HIT_UNBIND_RATE_REACH` is recorded as the empirical bind point. No upstream threshold is
  assumed.

## 5. Observation protocol

Use the exact protocol in `docs/phase5a/physical-verification.md`. The minimum record for
each flow is:

| Point | Observation | Acceptance |
|---|---|---|
| O0 | pre-flow entry state and table generation | no live entry for the tuple, or a stable previous-generation entry identified |
| O1 | first packet, `HIT_UNBIND`, raw 80-byte entry | hardware-created UNBIND entry; exact key equality; same generation |
| O2 | `HIT_UNBIND_RATE_REACH`, pre-bind raw entry | same index and generation as O1; exact key equality; `state=UNBIND` |
| O3 | after `PpeSetEntryBind`, raw entry | same index and generation; `state=BIND`; key fields unchanged; only documented CPU fields changed |
| O4 | BIND forwarding | independent egress packet semantics plus hit evidence from the accepted list in `docs/phase5a/physical-verification.md` |
| O5 | aging/invalidation | entry state/removal at the shipping aging configuration; no stale match for a new generation |

Every raw snapshot records the entry index, table generation, CPU reason, flow ID and
capture ID. A snapshot with no raw bytes, a torn read, a generation mismatch or a missing
CPU reason is inconclusive.

## 6. Independent packet-semantic validation

Endpoint B (and an optional capture witness) validates every received packet:

- IPv6 version, source and destination addresses;
- next header and transport protocol;
- source and destination ports;
- payload `flow_id` and sequence number;
- checksum validity where applicable;
- no extension header, no fragmentation, no unexpected VLAN or tunnel;
- egress interface and L2 rewrite consistent with the isolated topology.

The sender records the exact packet manifest and send times. Capture loss is measured
against the sequence numbers. If loss exceeds 0.1 % or any unexpected packet appears, stop
and report; do not attribute the result to the PPE.

Delivery is a separate observation from creation, binding and hit. A correct egress packet
does not prove that the BIND entry was used.

## 7. Controls

| Control | Expected | Purpose |
|---|---|---|
| C0 pre-flow absence | no live entry for the tuple | establishes O0 |
| C1 non-matching tuple | no match to the target entry | negative packet-semantic control |
| C2 extension-header packet | `HAS_OPTION_HEADER` or no 5T entry | confirms the baseline excludes extension headers; not a P1 treatment |
| C3 aging/new generation | old entry not used for a new flow | tests invalidation and generation tracking |
| C4 capture completeness | received count equals sent count within the stated tolerance | detects capture or forwarding loss |
| C5 diagnostic consistency | double-read agreement or documented quiescence | prevents torn-snapshot conclusions |

Do not use an offload-enable/disable toggle as a control in P1; it is a configuration change
and requires R2. Do not use IPv4 traffic; P1 is IPv6-only.

## 8. Decision table

| Q1 creation | Q2 exact keys | Q3 preserved | Q4 hit | Q5 aging | Conclusion |
|---|---|---|---|---|---|
| yes | yes | yes | yes | yes | B2 supported for the tested native IPv6 5T lifecycle |
| yes | no | — | — | — | inspect B1/B4/B5; do not write a CPU fill patch |
| yes | yes | no | — | — | B5 or a bind-writing defect; preserve snapshots |
| yes | yes | yes | no | — | delivery observed; hardware hit unproven |
| no | — | — | — | — | P1 baseline fails; do not proceed to P2/P3 |
| — | — | — | — | no | lifecycle inconsistent; do not claim the ownership model |

A single flow cannot establish a general capability. The conclusion is scoped to the tested
firmware, configuration, packet classes and entry generation.

## 9. Execution sequence

1. **Offline preparation.** Build the packet manifests, receiver validator, evidence
   templates and analysis scripts; dry-run the harness in Linux namespaces. This is allowed
   now and does not contact the router.
2. **Gate G2.** Owner grant and sibling confirmations; acquire the H7-P union lock.
3. **Gate G3.** Execute the R0 manifest; verify kernel/firmware correspondence.
4. **Gate G4.** R3 authorization; qualify the raw table diagnostic and its consistency
   method.
5. **Baseline.** Record configuration hash, boot ID, table generation, interface state and
   topology; confirm no experiment traffic.
6. **Run.** Execute F1–F6 in randomized order; record O0–O4 for each.
7. **Aging.** Stop traffic; observe O5 at the shipping aging configuration; send the
   generation control C3.
8. **Teardown.** Stop traffic, remove experiment-owned state, restore the pre-window
   topology, verify the configuration hash and release the lock.
9. **Analysis.** Compare exact keys, classify each flow, record inconclusive results and
   write a sanitized report. Private captures remain outside the repository.

## 10. Stop conditions

- any sibling project holds a conflicting lock or reports an active physical campaign;
- D2 recovery marker reappears or its closure is not current;
- the H7-P `check` is not free;
- the R0 identity does not match the acquired firmware;
- the raw diagnostic ABI, bounds, state filter or consistency method is not established;
- a snapshot is torn, generation-mismatched or lacks a CPU reason;
- an entry index is reused without generation tracking;
- configuration drift, unexpected traffic, packet loss above tolerance, router
  unresponsiveness or a management-path failure;
- any request to change the binding threshold, parser mode, kernel or module.

On a stop, cease traffic, preserve evidence, withdraw only experiment-owned state, release
the lock and report the exact condition. Do not improvise a recovery or bypass a lock.

## 11. Evidence bundle

- H7-P owner record and window timestamps;
- R0 transcript and identity check;
- configuration hash, boot ID, table generation and topology diagram;
- packet manifests, send logs, receiver captures and sequence validation;
- raw 80-byte snapshots with entry index, CPU reason and generation;
- diagnostic ABI/consistency qualification;
- aging and generation-control records;
- analysis output and decision table;
- every stop event and its disposition.

Only sanitized summaries and original analysis are committed. Raw captures, production
addresses and private topology remain outside the repository.

## 12. What P1 cannot establish

- IPv6 3-tuple capability (P2);
- flow-label mode semantics (P3);
- proactive or pre-bind programming;
- throughput, latency or capacity;
- behavior on a different firmware, kernel or configuration;
- behavior outside the owner-granted window;
- that a delivered packet traversed the PPE when no hit evidence exists.

## 13. Safety

No P1 traffic, table read or configuration change is authorized by this document. P1 is an
execution package for a future gate. The production ER-X is not contacted, isolated or
reconfigured in this phase. No production-kernel instrumentation is proposed; any lab-only
instrumentation is a separate authorization and a separate recoverable platform.
