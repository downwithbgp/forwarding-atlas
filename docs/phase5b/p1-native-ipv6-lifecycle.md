# P1 — native IPv6 hardware lifecycle execution package

## Status

**Design only; blocked on diagnostic admission and topology.** R0 is complete. The shipping
FOE get-all diagnostic has been qualified offline: it exists in the kernel but is not
exposed by a device node or shipped utility, returns reconstructed tuples rather than raw
80-byte entries, and has no per-entry hit counter (`foe-diagnostic.md`). P1 therefore
requires an R3 admission for the lab-only aggregate get-all helper, an isolated native IPv6
path, R1 traffic authorization, R2 if temporary addressing changes the configuration, and
the H7-P union lock. No P1 traffic has been sent and no FOE entry has been read.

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
| G2 | Owner grants a new bounded interval and the sibling projects confirm no conflict. (R0's interval is closed and cannot be reused.) |
| G3 | R0 identity check matches the acquired shipping firmware. **Satisfied 2026-12-07.** |
| G4 | Separate R3 authorization for the lab-only aggregate get-all helper and temporary root-only device node; ABI qualification complete, node/helper not admitted. |
| R1 | Explicit traffic authorization for the exact P1 packet matrix and rate. |
| R2 | If temporary isolated addressing or switch configuration changes the ER-X configuration, an explicit R2 authorization, backup and tested rollback; otherwise the configuration must remain byte-identical. |
| Topology | Isolated native IPv6 path through the ER-X, with no production traffic. |
| Recovery | Maintenance window, local power, console and recovery package available. |
| Lock | H7-P union lock held for the whole session. |
| Threshold | The shipping binding-rate configuration is observed, never changed. |

P1 does not itself authorize R1 traffic, an R2 configuration change, an R3 table read, a
kernel replacement, module load, register write, FOE write, ACL installation, parser-mode
change or production instrumentation. The first hardware-state observation is R3 and is
not authorized by this document.

### 2.1 Diagnostic status

The shipping `FoeGetAllEntries` path is **not a ready-made diagnostic**:

- no `/dev/hwnat0` node and no udev rule are shipped;
- no userspace utility opens the character device or issues ioctl `0x04`;
- the kernel path returns reconstructed `hwnat_tuple` fields, not raw 80-byte entries;
- it has no buffer bounds check, no `copy_to_user`/`access_ok` and no table lock;
- it does not return the 5T transport protocol, a decoded flow-label value, `pcnt`,
  timestamps or hit counters (FLAB-mode label words are returned only as raw
  `sport`/`dport`).

The minimum first observation is an aggregate-only, root-only, read-only helper under R3,
described in `foe-diagnostic.md`. If that is not admitted, P1 stops at this boundary.
If byte-level raw-entry evidence is required, the lab-only instrumentation proposal in
`docs/phase5a/physical-verification.md` is a separate authorization and must not be
deployed.

## 3. Topology and endpoints

### Preferred topology

The ER-X is temporarily isolated from production in an owner maintenance window. Two
endpoints attach to two ER-X ports on an isolated native IPv6 segment:

```
Endpoint A --- ER-X port 1 --- [ER-X routing/PPE] --- ER-X port 2 --- Endpoint B
                                   |
                              management/console
                                   |
                              independent observer
```

- No production LAN and no default route to production; the experiment path carries IPv6
  only. IPv4 functionality on the production router remains enabled and is not disabled by
  P1.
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

### Smallest required topology change

No existing native IPv6 isolated experiment path was found. The existing H4/H5 lab VXLAN is
an overlay on the production underlay, not a native IPv6 path, and is not a substitute. A
production VLAN alone is not assumed sufficient for the shared PPE state.

If P1 cannot run on an already-isolated path, the smallest change requested for owner
approval is:

1. free two ER-X ports (for example, `eth2` and `eth3`; the owner must confirm which ports
   are non-critical);
2. temporarily remove those ports from the production switch/bridge and place them on a
   dedicated isolated L2 segment;
3. attach one endpoint to each port: the owner's Raspberry Pi 4 as the physical endpoint and
   the owner's Linux VM or development host through a dedicated bridge as the other;
4. assign only the documentation prefixes above, with no default route to production;
5. keep IPv4 configured and enabled on the router; the experiment sends no IPv4 traffic;
6. take a configuration backup and hash, and define the exact rollback before the change.

This is an R2 configuration change plus physical connectivity. If two suitable ports,
two endpoints, or the maintenance arrangement cannot be provided, P1 is blocked; return the
missing item rather than improvising a production-VLAN path.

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

**First execution (P1-1):** only F1 (TCP) and F4 (UDP). Do not run the remaining flows
until O0–O5 works for both first flows.

**Expansion (P1-2):** F2/F3 and F5/F6, after the first execution establishes that the
observation apparatus works.

| Flow | Protocol | A address | A port | B address | B port | Purpose |
|---|---|---|---|---|---|---|
| F1 | TCP | `2001:db8:fa01::1` | 40001 | `2001:db8:fa02::1` | 50001 | first execution, TCP |
| F2 | TCP | `2001:db8:fa01::1` | 40002 | `2001:db8:fa02::1` | 50002 | expansion, TCP tuple 2 |
| F3 | TCP | `2001:db8:fa01::1` | 40003 | `2001:db8:fa02::1` | 50003 | expansion, TCP tuple 3 |
| F4 | UDP | `2001:db8:fa01::1` | 40004 | `2001:db8:fa02::1` | 50004 | first execution, UDP |
| F5 | UDP | `2001:db8:fa01::1` | 40005 | `2001:db8:fa02::1` | 50005 | expansion, UDP tuple 2 |
| F6 | UDP | `2001:db8:fa01::1` | 40006 | `2001:db8:fa02::1` | 50006 | expansion, UDP tuple 3 |

The packet manifest records the full 128-bit address and the 16-bit port separately.

- Payload: 128 bytes, containing a monotonic `flow_id` and sequence number.
- Rate: 20 packets per second per flow for up to 60 s; if no bind event is observed, one
  retry at 100 packets per second for up to 30 s. Do not exceed 100 packets per second per
  flow. Do not change the binding threshold.
- Repetitions: first execution one run each of F1 and F4. Expansion adds the remaining
  tuples; do not reuse a tuple until its entry is confirmed aged or invalidated.
- Total traffic is small (tens of thousands of packets), low-rate and bounded.
- The shipping `.config` default is `CONFIG_RA_HW_NAT_BINDING_THRESHOLD=30`; this is not
  assumed to be the runtime value. The actual `PPE_BIND_LMT_0`/`PPE_BIND_LMT_1` values are
  recorded under R3 before traffic if readable. If they are not readable, the observed
  packet count at `HIT_UNBIND_RATE_REACH` is recorded as the empirical bind point. Do not
  change the threshold.

## 5. Observation protocol

Use the exact protocol in `docs/phase5a/physical-verification.md` for raw-entry work, and
the reconstructed get-all limitations in `foe-diagnostic.md`. The O0–O5 labels below are the
owner's P1 evidence labels; they map to the canonical observation points as follows:

| P1 evidence label | Canonical `physical-verification.md` point |
|---|---|
| O0 | O0 (pre-flow baseline) |
| O1 | delivery evidence (canonical O4 delivery component; observed before bind, no hit claim) |
| O2 | canonical O1/O2 (UNBIND entry) |
| O3 | canonical O2 (pre-bind key equality) |
| O4 | canonical O3 (BIND preservation) |
| O5 | canonical O4/O5 (hit and aging) |

Where a raw snapshot is used, record both labels. Where only get-all is used, the canonical
raw-entry point is unavailable and the observation is reconstructed-field evidence.

`generation` in this document means the boot ID plus the observation time; the get-all
diagnostic does not expose a table generation counter, so repeated reads and the
configuration/boot identity are used instead.

The minimum record for each flow is:

| Point | Observation | Acceptance |
|---|---|---|
| O0 | Verified absence or baseline state before traffic | no live entry for the tuple; record boot ID, generation/time and no experiment traffic |
| O1 | Correct ingress and egress packet delivery | independent sender/receiver evidence with exact packet semantics, sequence and checksum; delivery only |
| O2 | Hardware-created UNBIND entry | get-all state 1 entry with `hash_index` and `pkt_type`, same generation; reconstructed fields. The CPU reason is not exposed by get-all; if no separate raw/lab observation is authorized, record it unavailable and treat the hardware-created attribution as inferred from the state-1 entry and flow correlation. |
| O3 | Exact lookup-key population | exact numerical equality for source/destination addresses, ports and `prot` where returned; 5T transport protocol is not returned, so it is marked unverified; nonzero is not equality |
| O4 | Preservation through binding | same `hash_index` and generation; state 2; key fields unchanged; CPU-owned fields recorded separately; get-all has no generation counter, so repeated reads are required |
| O5 | Hardware forwarding use and subsequent aging | aging: state/removal at the shipping aging configuration; hit: only the accepted evidence in the physical-verification protocol; get-all has no hit counter, so a run without other hit evidence is delivery-only and inconclusive for hardware hits |

A get-all observation is a **reconstructed tuple**, not a raw 80-byte entry. Do not claim
byte-level DMA evidence from it. Every observation records `hash_index`, generation/boot ID,
state, `pkt_type`, flow ID, capture ID and, where available, the CPU reason; otherwise the
CPU reason is marked unavailable. A torn read, an inconsistent scan, a generation mismatch
or a missing required field is inconclusive. Raw 80-byte snapshots are available only if the
separate lab-only instrumentation is authorized; otherwise the get-all tuple is the
evidence.

The get-all array is **compacted**: array position is not the table slot. Use the tuple's
`hash_index` field (set by the kernel loop to the scanned slot 0–16,383) for index
continuity. There is no table generation counter; the generation definition above is the
substitute.

Known-absent fields (5T transport protocol, decoded flow label and per-entry hit counter) are
recorded as unverified/inconclusive. They do not by themselves stop a run; a run is stopped
by a torn/inconsistent observation or an actual command/admission failure.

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
| C5 diagnostic consistency | two full scans agree on counts/key fields, or the difference is reported | get-all has no lock; it cannot provide an atomic snapshot |

Do not use an offload-enable/disable toggle as a control in P1; it is a configuration change
and requires R2. Do not use IPv4 traffic; P1 is IPv6-only. IPv4 remains enabled on the
router.

## 8. Decision table

| Q1 creation | Q2 exact keys | Q3 preserved | Q4 hit | Q5 aging | Conclusion |
|---|---|---|---|---|---|
| yes | yes | yes | yes | yes | reconstructed-field consistency for the tested lifecycle; **B2 not established** without the raw UNBIND/entry evidence |
| yes | no | — | — | — | inspect B1/B4/B5; do not write a CPU fill patch |
| yes | yes | no | — | — | B5 or a bind-writing defect; preserve observations |
| yes | yes | yes | no | — | delivery observed; hardware hit unproven |
| no | — | — | — | — | P1 baseline fails; do not proceed to P2/P3 |
| — | — | — | — | no | lifecycle inconsistent; do not claim the ownership model |

A single flow cannot establish a general capability. The conclusion is scoped to the tested
firmware, configuration, packet classes and generation. A get-all "yes" is not raw DMA
proof and cannot establish B2; B2 requires the raw-entry protocol. A get-all "no" for 5T
protocol is not a hardware negative.

## 9. Execution sequence

1. **Offline preparation.** Build the packet manifests, receiver validator, evidence
   templates and analysis scripts; dry-run the harness in Linux namespaces. This is allowed
   now and does not contact the router.
2. **Gate G2.** New owner grant and sibling confirmations; acquire the H7-P union lock.
3. **Gate G3.** Re-use the R0 identity record; verify it still matches the current firmware.
4. **Gate G4/R3.** Admit the lab-only read-only helper in aggregate and controlled-match
   modes, plus the temporary device node; run the no-traffic aggregate observation. If not
   admitted, stop.
5. **Baseline.** Record configuration hash, boot ID, generation/time, interface state and
   topology; confirm no experiment traffic.
6. **First execution.** Run F1 (TCP) and F4 (UDP); use controlled-match mode for O2–O4 and
   record O0–O5 for each. Do not run F2/F3/F5/F6 until both first flows work.
7. **Expansion.** Only after the first execution works, run F2/F3/F5/F6.
8. **Aging.** Stop traffic; observe O5 at the shipping aging configuration; send the
   generation control C3.
9. **Teardown.** Stop traffic, remove experiment-owned state, restore the pre-window
   topology, verify the configuration hash and release the lock.
10. **Analysis.** Compare exact keys where supported, classify each flow, record
    inconclusive fields and write a sanitized report. Private captures remain outside the
    repository.

## 10. Stop conditions

- any sibling project holds a conflicting lock or reports an active physical campaign;
- D2 recovery marker reappears or its closure is not current;
- the H7-P `check` is not free;
- the R0 identity does not match the acquired firmware;
- the R3 helper/node is not admitted, or the get-all helper cannot allocate/return safely;
- the get-all ABI, state filter or consistency method is not established;
- a snapshot is torn or generation-mismatched, or a diagnostic command/admission fails;
- an entry index is reused without generation tracking;
- configuration drift, unexpected traffic, packet loss above tolerance, router
  unresponsiveness or a management-path failure;
- any request to change the binding threshold, parser mode, kernel or module.

On a stop, cease traffic, preserve evidence, withdraw only experiment-owned state, release
the lock and report the exact condition. Do not improvise a recovery or bypass a lock.

## 11. Evidence bundle

- H7-P owner record and window timestamps;
- R0 transcript and identity check;
- configuration hash, boot ID, generation/time and topology diagram;
- packet manifests, send logs, receiver captures and sequence validation;
- get-all aggregate counts and reconstructed tuples (no keys in published evidence);
- two full scans per state, with any difference reported as non-atomic;
- raw 80-byte snapshots only if the separate lab-only instrumentation is authorized;
- diagnostic ABI/consistency qualification (`foe-diagnostic.md`);
- aging and generation-control records;
- analysis output and decision table;
- every stop event and its disposition.

Only sanitized summaries and original analysis are committed. Raw captures, production
addresses and private topology remain outside the repository.

## 12. What P1 cannot establish

- raw byte-level field ownership or DMA evidence from get-all;
- the 5T transport protocol from get-all;
- per-entry hardware hit evidence from get-all;
- IPv6 3-tuple capability (P2);
- flow-label mode semantics (P3);
- proactive or pre-bind programming;
- throughput, latency or capacity;
- behavior on a different firmware, kernel or configuration;
- behavior outside the owner-granted window;
- that a delivered packet traversed the PPE when no hit evidence exists.

## 13. Safety

No P1 traffic, table read, helper deployment, device-node creation or configuration change
is authorized by this document. P1 is an execution package for a future gate. The production
ER-X is not contacted, isolated or reconfigured in this phase. No production-kernel
instrumentation is proposed; any lab-only instrumentation is a separate authorization and a
separate recoverable platform.
