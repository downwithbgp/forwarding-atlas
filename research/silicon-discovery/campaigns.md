# Campaign assessments — tunnels, observability, composition, resources

**Status:** Phase III offline assessments. No campaign is executed. Candidate IDs refer to
[`capability-ledger.yaml`](capability-ledger.yaml).

## Campaign D — unconventional tunnel acceleration

### D.1 What must be separated

| Layer | Question | Evidence status |
|---|---|---|
| Ordinary IPv6 transit | Can an SRv6/VXLAN/GRE-encapsulated packet be forwarded as an IPv6 packet? | Plausible for plain IPv6 transit; not measured |
| Outer-header parsing | Does the PPE parse the tunnel header beyond IPv6? | No evidence for GRE/VXLAN; only DS-Lite/6RD names |
| Encapsulation/decapsulation | Can the PPE add/remove the tunnel header? | Only DS-Lite/6RD/rmt fields are named |
| Inner-frame processing | Can the PPE parse/forward the inner Ethernet/IP frame? | No evidence |
| Endpoint semantics | Segment-list mutation, VNI, remote MAC, SRv6 behavior | No evidence |

### D.2 Protocol-specific findings

- **GRE:** no inspected source implements GRE key parsing or decapsulation. The FOE has IPv4/IPv6
  GRE-key hash bits in upstream flow config, but that is a hash input, not a decapsulation engine.
- **IPv6 tunnels:** ordinary IPv6 forwarding of a tunneled packet may be accelerated if the outer
  IPv6 flow is eligible. Extension headers and tunnel-option headers can force the CPU path. This is
  transit forwarding, not tunnel endpoint acceleration.
- **VXLAN:** the outer IPv6/UDP flow can be forwarded as an ordinary flow. There is no evidence that
  the PPE parses the VXLAN header, VNI or inner Ethernet frame, or that it encapsulates/decapsulates.
- **EVPN:** remote-MAC/bridge/VNI operations are not represented in the FOE evidence. No EVPN
  offload claim is made.
- **SRv6:** ordinary IPv6 transit of an SRv6-encapsulated packet may be accelerated. Segment endpoint
  processing, segment-list mutation, decapsulation and subsequent forwarding are not established.
  Accelerating transit is not implementing SRv6 endpoint behavior.

### D.3 Verdict

Only **partial transit acceleration** is plausible. Full VXLAN/EVPN/SRv6/GRE tunnel acceleration is
not supported by the inspected evidence. Candidate C-010 is a low-rank composition lead, not a
protocol-offload claim.

## Campaign E — hardware observability without CPU forwarding

### E.1 Candidate observability sources

| Source | What it can show | Evidence | Risk |
|---|---|---|---|
| CPU reason / FOE index (RXD4) | Why a packet was exceptioned and which entry was involved | SOURCE-DERIVED | Only for exceptioned packets |
| Packet sampling bit | A sampled packet to the CPU | SOURCE-DERIVED | Control path unknown |
| Keepalive exceptions | Flow liveness | SOURCE-DERIVED | Generates CPU traffic |
| PPE MIB / AC_BASE | Byte/packet counts | SOURCE-DERIVED | MT7621 accounting gated/unclear |
| FOE debugfs | Entry state/occupancy | SOURCE-DERIVED | Driver/module access; not R0 |
| Switch counters | Port/L2 counters | SOURCE-DERIVED | Switch, not PPE |

### E.2 What it would enable

A useful observability mode would report accelerated flows without forcing every packet through the
CPU. The evidence supports the **existence** of reasons, indices and counters, not an EdgeOS-exposed
interface. The MT7621 accounting path is not enabled upstream; the vendor AC_BASE path is
UBNT-specific. Sampling control is not established.

### E.3 Verdict

Observability is a strong candidate (C-003/C-006) but needs a supported read interface first. Do not
use unsupported register reads or `/dev/mem`. A future R0/R1 experiment must rely on existing
interfaces, not module loading.

## Campaign F — hardware/software pipeline composition

### F.1 Composition hypotheses

1. Switch classification selects a port/VLAN.
2. The CPU port delivers the frame to the FE.
3. The PPE looks up the FOE entry.
4. The entry transforms L2/L3/L4 and selects a destination.
5. The destination is the switch, a GMAC, QDMA, the CPU or DROP.
6. The CPU exception path handles misses and policy.

The sources support the individual elements; the composition is not established. The switch may not
feed the PPE directly; the CPU port may be the only ingress. Reinjection/recirculation is a
hypothesis, not a documented path.

### F.2 Safety constraints for a future composition

- Loop prevention: a reinjected packet must not re-enter the same entry indefinitely.
- TTL/hop-limit: a loop must not preserve a decrementing TTL incorrectly.
- MTU: transformations must not create an oversized frame silently.
- Resource exhaustion: a loop or replication must be bounded by table/queue/CPU limits.
- Fail-closed: an unknown composition must go to the CPU or drop, not misforward.
- Isolation: a VLAN is not sufficient isolation for globally shared acceleration resources.

### F.3 Verdict

Composition is a research direction (C-005/C-011), not a capability. The first step is an
architecture/source mapping of switch and PPE destinations, not a physical pipeline experiment.

## Campaign G — hardware resource allocation

### G.1 Resource questions

| Resource | Question | Evidence |
|---|---|---|
| FOE table | 4K, 8K, 16K or other? | Conflicting sources; actual UNKNOWN |
| Entry size | 64 B or 80 B? | Format-specific; actual UNKNOWN |
| Hash/bucket | 2048×2? hash_offset? | Vendor/upstream differ; no MT7621 measurement |
| Cache | Size/associativity/invalidation? | Unknown |
| Static/boundary slots | Which slots are reserved? | Upstream skip list; vendor unknown |
| Flow lifetime | Aging/keepalive units? | Unknown |
| Install/invalidate cost | Software/hardware cost? | Unknown |
| Queue allocation | QDMA/QTX capacity? | MT7623-gated; MT7621 unknown |
| Accounting | Groups/counters? | Vendor UBNT vs upstream gated |

### G.2 Offline model

A resource model should track:

- usable slots after boundary reservation;
- hash/bucket occupancy and collision behavior;
- static vs dynamic vs prebind entries;
- cache-sensitive locality;
- flow lifetime and refresh cost;
- queue/accounting group consumption.

The model must not assume a table size or hash function. It should accept a configuration and
produce a range of outcomes, not a single prediction.

### G.3 Verdict

Resource allocation is important for any proactive/stateful capability (C-008/C-009) but is not a
standalone hardware feature. The first step is an offline allocator model and a capacity experiment
design, not table saturation.

## Cross-campaign ranking

| Campaign | Strongest candidate | Why | Next action |
|---|---|---|---|
| D — tunnels | C-010 | Narrow protocol scope, high uncertainty | Source-level protocol matrix |
| E — observability | C-003/C-006 | High practical value, supported-interface gap | Observability inventory |
| F — composition | C-005/C-011 | High potential, architectural uncertainty | Switch/PPE destination map |
| G — resources | C-008/C-009 | Correctness/capacity prerequisite | Offline allocator model |

No campaign is authorized for physical execution. The next executable work is offline.
