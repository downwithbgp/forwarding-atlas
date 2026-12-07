# IPv6 hardware capability composition and acceleration matrix

**Scope:** Charter §16 and the modern-protocol acceleration matrix. Offline only.
**Rule:** a composition is only interesting if it produces additional **hardware-executed** IPv6
networking functionality, not just a new description of software work.

## 1. Compatibility matrix

| Composition | Compatible? | Why | Evidence |
|---|---|---|---|
| Proactive entry + route/neighbour invalidation | Conditional | Format can represent BIND; current path defers write; no hardware notification | `proactive-state.md` |
| IPv6 3T + selective exceptions | Conditional | 3T is defined but unwired; parser unknown | `three-tuple-vs-five-tuple.md` |
| SADR exact-match + egress selection | Conditional | Exact flow can cache a policy result; prefix lookup impossible | `sadr.md` |
| Outer IPv6 underlay + switch L2 | Conditional | Outer 5T candidate; inner frame not parsed by PPE | `evpn-vxlan.md` |
| IPv6 forwarding + accounting | Unproven | MT7621 `.has_accounting` false; vendor AC_BASE unresolved | `observability-multicast-qos.md` |
| IPv6 forwarding + QoS | Unproven | qid exists; MT7623 gate; no IPv6 DSCP mapping | `observability-multicast-qos.md` |
| CPU-assisted SRv6 + hardware transit | Unproven | CPU does SRH; post-decap transit not demonstrated | `srv6.md` |
| 3T + 5T coexistence | Unknown | No precedence/selection evidence | `three-tuple-vs-five-tuple.md` |
| V1 entry + V2/V3 fields | No | Different layouts/generations | `ipv6-foe.md` |
| IPv6 + IPv4 body in one entry | No | Union selects one body | `ipv6-foe.md` |

## 2. Mutually exclusive fields and modes

- 3T protocol word vs 5T ports share bytes 36–39.
- IPv4 body IB2 at byte 16 vs IPv6 body IB2 at byte 56.
- V1 80-byte vs V2 96-byte vs V3 128-byte layouts.
- `static` boundary entries vs dynamic entries.
- Flowtable-owned state vs controller-owned state.

No inspected source shows arbitrary recirculation or multiple hardware processing passes. Do not
compose operations that require a second PPE pass.

## 3. Modern IPv6 protocol acceleration matrix

| Protocol/operation | Hardware candidate | Current evidence | Verdict |
|---|---|---|---|
| IPv6 TCP/UDP transit | 5T exact match + L2 rewrite + egress | S2/S3 source-derived; S1 unknown | **Strongest candidate** |
| IPv6 non-TCP/UDP transit | 3T protocol-only | 3T defined, no caller | **Research lead** |
| IPv6 extension-header transit | 3T/5T after traversal | Parser unknown | **Unknown** |
| IPv6 fragmentation | Exception/software | No IPv6 fragment reason | **Software/unproven** |
| IPv6 multicast routing | None | No routing offload | **Software** |
| SRv6 End/End.X/End.DT6 | None | Software seg6local | **Software** |
| SRv6 outer transit | 5T/3T | SRH parser unknown | **Unknown** |
| VXLAN outer IPv6/UDP | 5T | Outer flow candidate | **Candidate, unproven** |
| VXLAN encap/decap | None | Software vxlan.ko | **Software** |
| EVPN remote MAC/VNI | None | Software FDB/FRR | **Software** |
| IPv6 SADR policy | Exact-match per flow | No policy awareness | **Conditional cache** |
| IPv6 QoS queue selection | qid | MT7623-gated | **Unproven** |
| IPv6 accounting | MIB/AC_BASE | MT7621 not enabled | **Unproven** |

## 4. Ranked opportunities

1. **IPv6 5T route offload** — strongest S2/S3 evidence; S1 must be measured.
2. **IPv6 3T protocol-only offload** — defined but unwired; potentially useful for non-TCP/UDP.
3. **Proactive exact-match state** — novel abstraction; needs a write path and invalidation.
4. **Post-decapsulation IPv6 forwarding** — potential SRv6/VXLAN composition; unproven.
5. **SADR exact-match policy cache** — useful only with generation-based invalidation.
6. **IPv6 queue selection** — fields exist; MT7623 gate.
7. **IPv6 accounting/observability** — high value; no MT7621 enablement.
8. **IPv6 multicast L2 replication** — switch-level, not routing.
9. **Extension-header exploitation** — high uncertainty.
10. **EVPN/VXLAN outer underlay acceleration** — narrow transit benefit.

## 5. Rejected compositions

- IPv6 NAT/mangling: explicitly unsupported.
- 3T as prefix/wildcard matching: contradicted by the exact-match structure.
- Full SRv6 endpoint offload: no SRH-aware primitive.
- VXLAN VNI/inner-frame hardware offload: no parser/field.
- MT7623 QoS code as MT7621 proof: generation conflation.
- Flow-label/traffic-class match: absent from the V1 route entry.
- Hardware IPv6 multicast routing: no evidence.

## 6. Verdict

The only composition with a plausible hardware-executed IPv6 benefit is **5T exact-match transit**
plus L2 rewrite/egress. Every richer composition depends on unproven parser behavior, a proactive
write path, accounting/QoS enablement or SRH/VXLAN recognition. Do not prioritize a composition
unless it produces additional useful hardware-executed networking functionality.
