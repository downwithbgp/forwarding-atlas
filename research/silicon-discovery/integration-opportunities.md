# Integration opportunities with existing projects

**Status:** Read-only assessment based on local project records. No project code, configuration or
state was modified. Project state is not assumed current; a live integration decision requires a
fresh review.

## 1. Scope and method

The owner's projects `edgeos-evpn`, `edgeos-srv6`, `edgeos-vxlan` and `edgeos-ipv6-sadr` were
inspected only through their local documentation and continuation records. The assessment asks where
MT7621 acceleration could reduce per-packet CPU involvement **without** changing control-plane
semantics. It is not an implementation plan.

The hardware facts come from the Phase III atlas and ledger:
[`../../platforms/mediatek/mt7621/foe.md`](../../platforms/mediatek/mt7621/foe.md),
[`../../platforms/mediatek/mt7621/silicon-applicability.yaml`](../../platforms/mediatek/mt7621/silicon-applicability.yaml)
and [`capability-ledger.yaml`](capability-ledger.yaml).

## 2. edgeos-evpn

### 2.1 Candidate operations

| Operation | Hardware candidate | Evidence | Blocker |
|---|---|---|---|
| Underlay IPv6 forwarding | Ordinary IPv6 transit / PPE flow | Upstream V1; MT7621 applicability uncertain | IPv6 hardware confirmation |
| Remote-MAC forwarding | FOE exact-match L2/L3 entry | No EVPN/VXLAN parsing evidence | VNI/inner-frame parsing absent |
| VLAN/VNI relationship | FOE VLAN rewrite | VLAN fields exist | VNI is not a VLAN |
| VXLAN encapsulation/decapsulation | None established | No VXLAN primitive | Not supported by evidence |
| Bridge FDB integration | Switch FDB/PPE L2 entry | DSA/switch and FOE L2 exist | Ownership and invalidation unclear |

### 2.2 Correctness constraints

- EVPN control-plane correctness must remain independent of acceleration.
- A MAC mobility or route withdrawal must invalidate any hardware state derived from it.
- Split-horizon and forwarding isolation must not be weakened by a hardware shortcut.
- Stale hardware state after a withdrawal is a correctness and security failure.
- Shared table/cache/queue resources must be accounted for across EVPN instances.

### 2.3 Verdict

Underlay IPv6 transit is the only plausible near-term acceleration. Remote-MAC/VNI/inner-frame
offload is not supported by the evidence. No EVPN implementation is modified.

## 3. edgeos-vxlan

### 3.1 Candidate operations

- Underlay IPv6/UDP forwarding of the outer flow.
- Inner Ethernet forwarding, if the inner frame is visible to the PPE (not established).
- VNI processing, encapsulation and decapsulation (not established).
- Remote-MAC handling and bridge/tunnel association (not established).

### 3.2 Risks

- A hardware entry that bypasses a VXLAN policy could leak traffic between VNIs.
- The switch and PPE may make different forwarding decisions for the same inner frame.
- MTU/encapsulation overhead must be preserved.
- A stale remote-MAC entry must not survive a control-plane withdrawal.

### 3.3 Verdict

Only outer-flow transit is plausible. No VXLAN offload claim is made. A future integration would need
a source-level VXLAN parser/entry-format proof first.

## 4. edgeos-srv6

### 4.1 What could be accelerated

| Operation | Hardware candidate | Evidence |
|---|---|---|
| Ordinary IPv6 forwarding of an SRv6-encapsulated packet | PPE IPv6 transit | Upstream V1; MT7621 uncertain |
| IPv6 extension-header parsing | CPU exception likely | CPU reason OPTION_HEADER |
| Segment endpoint processing | None established | No SRv6 primitive |
| Segment-list mutation | None established | No SRv6 primitive |
| Decapsulation | None established | No SRv6 primitive |
| Subsequent forwarding | Ordinary IPv6 transit | Same as above |

### 4.2 Verdict

Accelerating ordinary transit is **not** implementing SRv6 endpoint behavior. The Phase III evidence
does not support segment-list mutation, decapsulation or endpoint semantics in hardware. Any future
integration must preserve exact SRv6 semantics and fail closed to the CPU for unsupported cases.

## 5. edgeos-ipv6-sadr

### 5.1 Candidate operations

- Per-flow hardware state for selected source-dependent forwarding decisions.
- Exact-match FOE entries for a bounded set of source/destination tuples.
- Hardware counters for selected decisions.

### 5.2 Limits

- The FOE is an exact-match flow table, not a source-prefix policy table. Arbitrary source-address
  policy cannot be expressed without enumerating flows.
- A policy change must invalidate derived entries.
- A hardware shortcut must not bypass the SADR isolation or fail-closed requirements.
- The table capacity and collision behavior are unknown.

### 5.3 Verdict

Selected per-flow decisions could be represented as exact-match entries in a future design, but the
policy semantics and invalidation path must be defined first. No SADR implementation is modified.

## 6. Cross-project invariants

1. **Control plane wins.** Hardware state is a cache of a control-plane decision, never the source of
   truth.
2. **Withdrawal invalidates.** Route, neighbour, MAC, VLAN and policy changes must invalidate derived
   hardware state.
3. **Fail closed.** Unknown or unsupported cases go to the CPU or drop, not to a stale entry.
4. **No silent fallback.** A software-forwarded packet must not be reported as hardware-executed.
5. **No shared-resource surprise.** Table, cache, queue and accounting resources are shared across
   projects; an allocation must be bounded and observable.
6. **No live change without authorization.** This assessment does not authorize a router contact or
   a cross-project change.

## 7. Blockers and next steps

| Blocker | Needed evidence | Owner |
|---|---|---|
| MT7621 IPv6 hardware confirmation | Controlled IPv6 flow/FOE observation | Forwarding Atlas, future R3 |
| EdgeOS offload exposure | Offline source/binary inventory or authorized R0 | Forwarding Atlas |
| Hardware-state invalidation interface | Source/experiment | Forwarding Atlas + project owners |
| Table/cache/queue capacity | Offline model + future experiment | Forwarding Atlas |
| VXLAN/VNI/inner-frame parsing | Source proof; none exists | Forwarding Atlas |
| SRv6 endpoint semantics | Source proof; none exists | Forwarding Atlas + edgeos-srv6 |

No cross-project integration is implemented in Phase III.
