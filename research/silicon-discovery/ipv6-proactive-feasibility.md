# Proactive IPv6 hardware forwarding feasibility

**Status:** Phase III offline feasibility assessment. No IPv6 FOE entry is installed. The candidate is
C-001 in [`capability-ledger.yaml`](capability-ledger.yaml).

## 1. Question

Can the PPE hold useful IPv6 forwarding state that software installs **proactively**, before ordinary
connection tracking creates a flow, and can that state be unidirectional or persistent?

## 2. Evidence

| Source | Observation |
|---|---|
| Upstream V1 (`mtk-v1-80`) | Defines IPv6 3-tuple (type 4), 5-tuple (type 5) and 6RD (type 7); `mtk_foe_entry_set_ipv6_tuple`; hash covers IPv6 words and ports. |
| Upstream `mt7621_data` | `offload_version = 1`, `ppe_num = 1`, V1 80-byte format; no IPv6-specific exclusion in the data. |
| Vendor `kernel_e50` 4.14.54 | IPv4 HNAPT/HNAT only; `mtk_flow_offload` rejects `AF_INET6`; debugfs names IPv6 types but the struct has no IPv6 layout. |
| 2018 OpenWrt | IPv4 HNAPT/HNAT only; DT compatible `mediatek,mt7623-hnat`. |
| FOE lifecycle | INVALID/UNBIND/BIND/FIN states, static bit, timestamp/keepalive, aging. |

The upstream declaration is evidence that the **driver** models MT7621 as V1; it is not evidence that
the MT7621 IPv6 parser works. The vendor IPv6 names are not an implementation.

## 3. Requirements for a useful proactive state

1. **Representation:** an entry type that encodes the IPv6 match (3-tuple or 5-tuple) and the L2
   rewrite/egress.
2. **Creation:** software can write a valid entry before a packet arrives, without conntrack.
3. **Direction:** unidirectional or bidirectional state; a reply entry may or may not be required.
4. **Persistence:** static/prebind state or controlled aging/keepalive.
5. **Dependency tracking:** route, neighbour, VLAN and MAC changes invalidate or update the entry.
6. **Safety:** unknown/exception traffic goes to the CPU; stale entries never silently misforward.
7. **Capacity:** table occupancy and collision behavior are bounded and observable.
8. **Correctness:** TTL/hop-limit, MTU, extension headers, fragments and checksum semantics are
   preserved.

## 4. Candidate mechanism

A future controller could:

1. derive a small set of IPv6 forwarding entries from the FIB/neighbour state;
2. install them as BIND entries with the appropriate L2 rewrite and destination;
3. mark them static only if the lifecycle is understood;
4. invalidate them on route/neighbour/VLAN/MAC change;
5. keep the CPU exception path as the fail-closed fallback;
6. never claim hardware execution without packet-semantic and counter evidence.

This is a **hypothesis**, not a supported interface. It requires IPv6 hardware confirmation first.

## 5. Competing explanations

- The MT7621 lacks the IPv6 parser; upstream V1 IPv6 is for MT7623/MT7622.
- The IPv6 entry can represent only conntrack-created flows, not proactive state.
- Static entries still age or are reserved for boundary slots.
- The hardware cannot invalidate a stale entry on a route/neighbour change.
- The table is too small or the hash/collision behavior makes proactive state unreliable.

## 6. Risks

- **Stale forwarding:** a withdrawn route or changed neighbour could be ignored by the hardware.
- **Security:** a stale entry could bypass a policy change or isolate a flow incorrectly.
- **Resource exhaustion:** proactive entries could consume table/cache capacity.
- **Protocol semantics:** hop-limit, extension headers, fragments and MTU may be mishandled.
- **No notification:** the hardware has no known FIB/neighbour-change notification.
- **Observability:** without counters, a populated entry does not prove packets use it.

## 7. Verification plan (future, not executed)

1. Confirm the IPv6 3T/5T hardware behavior with a controlled flow before any proactive install.
2. Use the offline codec to validate the entry bytes and reserved bits.
3. Run an R3 experiment on a dedicated/recoverable device:
   - positive control: a known IPv6 flow that the hardware is expected to forward;
   - negative control: a deliberately stale/incorrect entry that must not forward;
   - independent ingress/egress capture;
   - CPU/exception and counter observation;
   - route/neighbour withdrawal and restoration;
   - rollback and full table invalidation.
4. Stop on any ambiguous forwarding, loop, stale-state or resource alarm.

## 8. Verdict

**Plausible but unproven.** The representation exists in upstream V1; the MT7621 IPv6 parser and the
proactive lifecycle do not. The first discriminating step is a source/offline comparison and a
minimal IPv6 flow test, not a proactive FOE write.
