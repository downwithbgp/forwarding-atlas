# Experimental programming model

**Status:** Design abstraction only. The PPE is **not** established as a general programmable
match-action engine. This document describes a constrained IR for offline reasoning and future
experiment design.

## 1. Model

A policy is a tuple:

```
Policy = (packet_requirements, match, state, transform, dispatch, resources, obligations)
```

The model is deliberately narrower than a general match-action pipeline:

- matching is **exact-match** over a bounded tuple;
- no wildcard, prefix, ternary, range or arbitrary mask is assumed;
- the action set is the documented FOE transformation/dispatch set;
- unknown capability is never treated as supported;
- a policy that needs an unsupported primitive is rejected, not silently software-forwarded.

## 2. IR fields

### 2.1 Packet requirements

| Field | Values | Evidence |
|---|---|---|
| `l3` | `ipv4`, `ipv6` | Source-derived |
| `l4` | `tcp`, `udp`, `none` | Source-derived |
| `encap` | `none`, `vlan`, `pppoe` | Source-derived |
| `fragments` | `allow`, `exception`, `unknown` | Source-derived/unknown |
| `extension_headers` | `allow`, `exception`, `unknown` | Unknown for hardware parsing |

### 2.2 Match

| Field | Values | Notes |
|---|---|---|
| `ipv4_5tuple` | src/dst IP, src/dst port, protocol | Exact match |
| `ipv6_3tuple` | src/dst IP, next header | Exact match; MT7621 uncertain |
| `ipv6_5tuple` | src/dst IP, src/dst port, next header | Exact match; MT7621 uncertain |
| `vlan` | VLAN layer/ID | L2 rewrite context |
| `static` | boolean | Table-management flag; lifecycle unknown |

### 2.3 State

| Field | Values | Notes |
|---|---|---|
| `mode` | `dynamic`, `static`, `prebind` | Static/prebind semantics unknown |
| `direction` | `bidirectional`, `unidirectional` | Unidirectional is a hypothesis |
| `aging` | `default`, `keepalive`, `disabled` | Units unknown |
| `accounting` | `none`, `port_ag`, `mib` | MT7621 availability uncertain |
| `cache` | `default`, `cacheable` | Cache semantics unknown |

### 2.4 Transform

| Field | Values |
|---|---|
| `l2_rewrite` | `source_mac`, `destination_mac` |
| `ipv4_nat` | `source`, `destination`, `both` |
| `l4_port` | `source`, `destination`, `both` |
| `vlan` | `insert`, `remove`, `rewrite` |
| `pppoe` | `encap` |
| `tunnel_decap` | `dslite`, `6rd` |
| `dscp` | 0–63 |

### 2.5 Dispatch

| Field | Values |
|---|---|
| `destination` | `pse`, `switch`, `gmac`, `ppe`, `qdma`, `cpu`, `drop` |
| `queue` | queue ID / PSE QoS flag |
| `multicast_to_cpu` | boolean |

### 2.6 Resources

- FOE slots (after boundary reservation);
- cache entries;
- queue/scheduler resources;
- accounting/meter groups;
- CPU exception bandwidth.

### 2.7 Obligations

- TTL/hop-limit handling;
- MTU/fragmentation;
- checksum correctness;
- VLAN/PPPoE encapsulation;
- extension-header/fragment exceptions;
- loop/replication prevention;
- route/neighbour/VLAN invalidation;
- fail-closed behavior.

## 3. Support semantics

| Result | Meaning |
|---|---|
| `representable` | Every required primitive is implemented in the inspected source and applicable to the target; EdgeOS exposure may still be unknown. |
| `unsupported` | At least one required primitive is demonstrably unsupported or unsupported by the current driver. |
| `unknown` | At least one required primitive is uncertain, dormant, present-but-unused or potentially composable. |
| `invalid` | The policy is malformed or requests a field outside the model. |

| Capability status | Result |
|---|---|
| `exposed_by_stock_edgeos` / `implemented_elsewhere` | `representable` (EdgeOS exposure may still be unknown) |
| `present_but_unused` / `potentially_dormant` / `potentially_undocumented` / `potentially_composable` / `applicability_uncertain` | `unknown` |
| `unsupported_by_current_driver` / `demonstrably_unsupported` | `unsupported` |

**No silent fallback.** A policy that is `unsupported` or `unknown` must not be reported as
hardware-executed. A future implementation must either reject it or explicitly mark a software
fallback.

## 4. Examples

### 4.1 IPv4 NAPT + queue selection

```
match: ipv4_5tuple
transform: ipv4_nat, l4_port, l2_rewrite
dispatch: queue, dispatch_port
```

Primitives: `match-ipv4-5tuple`, `translate-ipv4-nat`, `translate-l4-port`, `rewrite-mac`,
`select-queue`, `foe-entry-create`. The IPv4 primitives are `implemented_elsewhere`; queue selection
is `potentially_dormant` (MT7623-gated). Result: **unknown**, with the queue path as the blocker.

### 4.2 Proactive IPv6 3-tuple

```
match: ipv6_3tuple
state: static_match
dispatch: dispatch_port
```

Unidirectional state, resources and obligations are IR attributes not yet interpreted by the
validator.

Primitives: `parse-ipv6-3t`, `match-ipv6-3tuple`, `match-static-entry`, `foe-entry-create`. IPv6 and
static state are `applicability_uncertain`. Result: **unknown**; not a supported policy.

### 4.3 VXLAN endpoint

```
match: ipv6_5tuple
transform: vxlan_decap
```

No primitive exists. Result: **unsupported**. Ordinary IPv6 transit is not VXLAN endpoint offload.

### 4.4 Multi-PPE

```
dispatch: multi_ppe
```

`multi-ppe` is `demonstrably_unsupported` for MT7621. Result: **unsupported**.

## 5. Compiler/validator

The offline validator (`tools/capability_validate.py`) maps a policy to primitive IDs and returns
`representable`/`unknown`/`unsupported`/`invalid`. It has no hardware backend and does not compile to
a live FOE write. It is a reasoning aid, not a driver.

Validator vocabulary (the examples above use these keys):

| Key | Primitive |
|---|---|
| `ipv4_5tuple` | `match-ipv4-5tuple` |
| `ipv6_3tuple` | `match-ipv6-3tuple` |
| `ipv6_5tuple` | `match-ipv6-5tuple` |
| `vlan_match` | `parse-vlan` |
| `static_match` | `match-static-entry` |
| `ipv4_nat` | `translate-ipv4-nat` |
| `l4_port` | `translate-l4-port` |
| `l2_rewrite` | `rewrite-mac` |
| `vlan_transform` | `vlan-insert-remove` |
| `pppoe` | `parse-pppoe` |
| `tunnel_decap` | `tunnel-decap` |
| `vxlan_decap` | `vxlan-decap` (absent; unsupported) |
| `dscp` | `dscp-remark` |
| `dispatch_port` | `dispatch-port` |
| `dispatch_cpu` | `dispatch-cpu` |
| `queue` | `select-queue` |
| `dynamic_entry` | `foe-entry-create` |
| `aging` | `foe-aging` |
| `accounting` | `foe-accounting` |
| `cache` | `foe-cache` |
| `multi_ppe` | `multi-ppe` (absent; unsupported) |

The validator flattens only `match`, `transform`, `dispatch` and `state`. `packet_requirements`,
`resources` and `obligations` are accepted by the IR but not interpreted by the current validator.

## 6. What this model does not claim

- That the PPE executes arbitrary match-action programs.
- That a representable policy is safe or correct on the production ER-X.
- That an unknown primitive is absent; only that it is not established.
- That EdgeOS exposes the required interface.
