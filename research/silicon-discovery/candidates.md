# Strongest-candidate deep dives

**Status:** Offline analysis of the top five candidates in
[`capability-ledger.yaml`](capability-ledger.yaml). No experiment is executed.

## C-001 — Proactive IPv6 3-tuple/5-tuple FOE state

**Mechanism.** Software installs a V1 IPv6 3T/5T entry before an ordinary flow is established,
selects an egress and L2 rewrite, and relies on the PPE lookup for subsequent packets. A
unidirectional entry would avoid the reply entry; a persistent entry would use static/prebind state.

**Evidence.** Upstream V1 defines types 4/5 and an IPv6 hash; `mt7621_data` declares
`offload_version 1` and the V1 format. The local vendor path rejects `AF_INET6` and has no IPv6
layout; its debugfs names are not an implementation.

**Competing explanations.** Upstream IPv6 support may be for MT7623/MT7622; MT7621 may lack the
parser; proactive state may be impossible or unsafe; static entries may be reserved slots.

**Falsifiable experiment.** A controlled IPv6 flow first (positive control), then a pre-installed
entry with a deliberately stale/incorrect rewrite (negative control). The claim fails if no entry is
created, packets do not use it, or a stale entry forwards after withdrawal.

**Risk.** R3; dedicated/recoverable device; route/neighbour invalidation and fail-closed behavior are
mandatory.

## C-002 — Per-flow hardware queue selection / QoS

**Mechanism.** Set FOE `qid`/`fqos` (and possibly `dscp`) to select a queue or PSE QoS port; the QTX
scheduler/queue registers provide weights/rates. This is queue selection, not full QoS.

**Evidence.** The 2018 and vendor Kconfigs gate `NET_MEDIATEK_HW_QOS` on MT7623; the FOE fields and
QTX/QDMA helpers exist; MT7621 marketing advertises HQoS. The vendor `mtk_ppe_scheduler` writes
`val` instead of the computed `reg`, so the helper is not trusted.

**Competing explanations.** MT7621 lacks the queue hardware; the port is incomplete; MT7621 uses a
different queueing architecture; the code is shared/dead; a defect or policy.

**Falsifiable experiment.** A single flow class, one queue-ID change, independent egress observation,
positive/negative controls and a rollback. The claim fails if no queue/priority difference appears or
the difference is explained by the embedded switch.

**Risk.** R3; priority inversion/starvation; no EdgeOS exposure.

## C-003 — Per-flow/group hardware accounting

**Mechanism.** Assign a flow to `port_ag`/`port_mg`, then read byte/packet counters from `AC_BASE` or
the PPE MIB. This could provide observability without per-packet CPU work.

**Evidence.** Vendor `mtk_offload.c` reads `AC_BASE + ag*0x10` and sets `port_ag` from a 6×7
`ag_map`; upstream has MIB serial registers and `.has_accounting` for MT7622/MT7629, not MT7621.

**Competing explanations.** `AC_BASE` is a board/CPLD agent; the MT7621 MIB exists but is disabled;
the vendor path is dead or ER-X-specific.

**Falsifiable experiment.** A read-only counter comparison with controlled traffic, only through a
supported interface. The claim fails if counters do not move with the flow or the source is not the
PPE.

**Risk.** R0/R1 if a supported interface exists; otherwise R3. No unsupported register reads.

## C-004 — Static/prebind persistent forwarding state

**Mechanism.** Use `static`/`prebind` to keep an entry across aging or reserve it for a specific
purpose; combine with proactive IPv6 state.

**Evidence.** IB1 has static/prebind/state fields; upstream marks MT7621 boundary entries static; the
vendor code has a static field but no complete policy.

**Competing explanations.** Static is only a table-management flag; hardware aging still applies; the
entry may be reserved for boundary slots.

**Falsifiable experiment.** Compare a static entry, a dynamic entry and a boundary slot over idle
periods; observe whether the static entry ages or forwards. The claim fails if it ages or is ignored.

**Risk.** R3; stale-state safety.

## C-005 — FOE destination and policy steering

**Mechanism.** Use `dp`/`destination_port` to send a flow to PSE, GSW, GMAC, PPE, QDMA, CPU or DROP;
combine with `port_mg`/`port_ag` for accounting and a specific L2 rewrite.

**Evidence.** Vendor IB2 defines the destination values and the driver sets `dp`; upstream exposes a
destination-port field. The switch/PPE boundary and port numbering are not established.

**Competing explanations.** The values are board/switch-specific; some destinations are reserved;
composition can loop or duplicate traffic.

**Falsifiable experiment.** A destination matrix with independent egress capture, loop prevention,
TTL/MTU checks and a fail-closed control. The claim fails if packets do not reach the expected
destination or a loop/duplicate appears.

**Risk.** R3; loop/replication safety; shared-resource contention.

## Rejected alternatives

The false leads F-001–F-008 in the ledger (multi-PPE, wildcard matching, full VXLAN/SRv6/GRE offload,
MT7623 QoS as MT7621 proof, 16K table, 64-vs-80 silicon claim, vendor IPv4-only as silicon IPv6
proof, FOE as a general match-action engine) remain rejected with their evidence. They are not
reopened here.
