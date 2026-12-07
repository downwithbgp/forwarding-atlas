# IPv6 policy and SADR steering — correctness memo

**Scope:** Campaign G. Read-only inspection of `edgeos-ipv6-sadr`; no modification or live action.
**Question:** Can exact-match IPv6 FOE state preserve Linux routing-policy/SADR decisions, and what
must invalidate it?

## 1. Relevant project evidence

`edgeos-ipv6-sadr` implements native IPv6 source-address-dependent routing with:

- an RPDB global internal-whitelist table and per-provider tables;
- `from <source-prefix> lookup <table>` rules;
- per-prefix terminal `unreachable` guards and a provider-table terminal `unreachable default`;
- fail-closed ownership and rollback rules;
- an explicit statement that hardware offload correctness is unverified.

Its Phase VI-C target qualification found:

- no read-only FOE interface; acceleration state **UNKNOWN**;
- `CONFIG_RA_HW_NAT=y`, `CONFIG_HNAT_V2=y`, `CONFIG_RA_HW_NAT_IPV6=y`, `TBL_16K`, bind threshold 30,
  ~5 s idle ageout (unit undocumented);
- no policy/ACL stage in the HNAT build;
- a source policy/rule/table change does not move an already-bound flow until the entry is removed;
- a fail-closed guarantee therefore has an ageout-or-longer hole unless offload is disabled for the
  guarded prefixes/classes or the fast path is proven to re-evaluate policy.

This is the strongest available warning against treating a FOE entry as policy-aware.

## 2. What exact-match FOE state can represent

The V1 IPv6 5T entry can represent:

- full 128-bit source and destination;
- transport source/destination ports;
- the IB1 UDP/non-UDP bit;
- a fixed L2 rewrite and egress destination/queue.

It cannot represent:

- source-prefix or destination-prefix lookup;
- a routing-table identity;
- a firewall rule identity;
- a policy generation or epoch;
- a provider/neighbour validity state.

A controller can therefore cache the **result** of a policy decision for an exact flow, not the
policy itself.

## 3. Mapping a policy decision to an entry

```
SADR policy (RPDB) + route + neighbour + firewall
  → exact flow key (src, dst, proto, ports)
  → chosen egress/L2 rewrite
  → FOE entry (5T)
```

The entry is valid only while all of the following remain true:

- the source prefix still maps to the same provider table;
- the provider route and next hop are unchanged;
- the neighbour entry is valid and resolves to the same MAC;
- the egress interface/index and VLAN are unchanged;
- the firewall/policy still permits the flow;
- the provider has not failed or withdrawn the route.

## 4. Invalidation matrix

| Event | Required action | Current mechanism | Risk |
|---|---|---|---|
| Source-policy rule change | Invalidate all entries derived from the rule | None in hardware | Stale provider egress |
| Provider route withdrawal | Invalidate affected entries | Ageout only | Wrong-provider forwarding for ageout window |
| Next-hop change | Invalidate/reinstall | None | Stale L2 rewrite |
| Neighbour change | Invalidate/reinstall | None | Wrong MAC |
| Interface down/delete | Invalidate | None | Blackhole/misforward |
| Firewall update | Invalidate affected flows | None | Policy bypass |
| BGP withdrawal | Invalidate | None | Stale route |
| Table/rule reorder | Invalidate all affected | None | Wrong table result |
| Entry aging | Revalidate before reuse | Timestamp/age | Stale state after idle |

A global table flush is not an acceptable rollback: it can disrupt production forwarding and other
projects. The invalidation must be exact and owned.

## 5. Correctness model

1. **Decision snapshot:** record the policy/route/neighbour/firewall generation used to install the
   entry.
2. **Install only after validation:** never install for an unresolved neighbour or a missing route.
3. **Generation check:** every dependency change increments a generation; an entry from an older
   generation is invalid.
4. **Invalidate before rewrite:** remove the old entry, clear the cache, then install the new one.
5. **Fail-closed:** on any doubt, remove the entry and let the CPU/drop path handle the flow.
6. **Bounded ownership:** the controller owns only its exact entries; no global flush.
7. **Observability:** prove installation and use separately; an installed entry is not a used entry.

## 6. Alternatives

| Alternative | Benefit | Cost / limit |
|---|---|---|
| Disable offload for guarded prefixes/classes | Preserves fail-closed semantics | Loses acceleration for those flows |
| Exact-match policy cache with generation invalidation | Keeps acceleration | Requires a new write/invalidation path |
| Native source-specific FIB | No RPDB | Rejected by the SADR project; not a hardware fix |
| Rely on HNAT ageout | No new code | Ageout hole violates fail-closed |

## 7. Verdict

Exact-match FOE state can preserve a **per-flow** SADR decision, but it cannot express the policy or
invalidate itself. The current HNAT path has no policy stage and an ageout hole. A correct design
requires controller-owned entries, explicit dependency generations, exact invalidation and a
fail-closed fallback. This is a research lead, not a capability; it must not bypass firewall,
neighbour or routing correctness.
