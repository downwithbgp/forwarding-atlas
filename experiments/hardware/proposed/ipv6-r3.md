# R3 proactive IPv6 entry-programming proposal

**Status:** Proposal only. No part is authorized or executed. R3 requires a recoverable/dedicated
MT7621 platform, not the shared production ER-X, plus separate owner authorization and cleared
D2/H7-P gates.

## 1. Question

Can software install a valid IPv6 BIND forwarding entry **before** the first packet, outside
conntrack/flowtable, and have the hardware use it with correct route, neighbour, firewall and policy
invalidation?

This is the strongest proactive-state hypothesis, but it is **not** justified until R1 shows a
credible IPv6 hardware path and the actual entry layout/driver ownership is identified.

## 2. Exact silicon applicability

- S1 (MT7621 silicon) is **UNKNOWN**.
- S2 (upstream V1 IPv6 5T) is source-derived.
- S3 (MT7621-specific upstream selection) is source-derived but unmeasured.
- The vendor-compatible 4.14.54 path is IPv4-only.
- R3 is the experiment that would establish S1 for a specific entry/flow, not a general proof.

Do not proceed if the actual EdgeOS/driver entry-layout identity remains uncertain. The charter
forbids building a live programming backend while entry-layout identity is unresolved.

## 3. Platform eligibility

| Platform | Eligible? | Reason |
|---|---|---|
| Shared production ER-X | **No** | Production forwarding and other projects share the hardware; a global flush is not a rollback |
| Dedicated/recoverable MT7621 | **Conditional** | Owner-provided, console/power recovery, isolated topology, no production traffic |
| Emulated/other SoC | **No** | Not MT7621 evidence |

If no recoverable device is available, R3 remains blocked even if R1 succeeds.

## 4. Driver and table ownership

Before any write, establish:

- which driver owns the PPE table on the target (vendor EdgeOS vs upstream `mtk_ppe` vs another);
- the entry size and table size actually configured (64 B/4K vendor vs 80 B/16K upstream are
  source configurations, not measurements);
- the table base and allocation owner;
- which slots are reserved (upstream MT7621 boundary list 12/25/38/51/76/89/102 per 128);
- the hash seed/mode, cache control and cache-clear semantics;
- whether the driver has a live flow table that would overwrite the entry.

**No write until these are established.** A source-derived assumption is not enough for R3.

## 5. Register/field identity

The proposal must pin, for the exact target:

| Item | Required evidence |
|---|---|
| `MTK_PPE_GLO_CFG` | Enable/busy/multicast/TTL drop state |
| `MTK_PPE_FLOW_CFG` | IPv6 3T/5T/6RD bits and IPv4 bits |
| `MTK_PPE_TB_CFG` | Entry size, entry count, hash/scan mode |
| `MTK_PPE_TB_BASE` | Table base and ownership |
| `MTK_PPE_HASH_SEED` | Seed value |
| `MTK_PPE_CACHE_CTL` | Enable/clear semantics |
| IB1/IB2 fields | V1 layout at the exact target |
| Entry body | 3T/5T/6RD offsets and reserved words |

The offline codec (`tools/foe_codec.py`) and intent report (`tools/ipv6_intent.py`) are the
representation baseline; they are not a hardware backend.

## 6. Cache coherence and write ordering

`__mtk_foe_entry_commit()` in the upstream driver:

1. writes the timestamp into IB1;
2. copies the body;
3. executes `wmb()` and `dma_wmb()`;
4. writes the IB1 state;
5. clears the PPE cache.

A proactive write must follow an equivalent, source-justified ordering. Unknown cache operations,
DMA barriers or table-base changes are out of scope. Do not use `/dev/mem`, arbitrary `devmem` or an
unverified debug interface.

## 7. Entry lifecycle

```
INTENT
  → identify exact flow (src, dst, proto, ports)
  → validate route, neighbour, interface, firewall
  → choose a non-boundary slot; record ownership
  → prepare IB1/IB2/L2; write BIND
  → confirm cache clear and table state through a supported path
  → monitor dependency generation
  → on route/neighbour/interface/policy/provider/BGP change:
        invalidate the exact entry → clear cache → revalidate → rewrite or remove
  → on failure: remove owned entry → CPU/drop fallback
```

The entry must carry an ownership token and a dependency generation. An entry from an older
generation is invalid.

## 8. Controlled topology

- Isolated IPv6-only topology with two endpoints and a recoverable MT7621.
- Independent management and console/power recovery.
- One target flow, one entry, one bounded table slice; no production traffic.
- Independent ingress/egress capture and a supported counter/exception observation.
- A negative control flow that must miss the entry.
- A stale-entry control after route/neighbour withdrawal.

## 9. Expected packet semantics

| Condition | Expected |
|---|---|
| Positive flow matches the installed entry | Egress on the intended port with the intended L2 rewrite; hop limit decremented; no duplicate |
| Negative flow (wrong tuple/port/VLAN) | Miss to CPU/software; no hardware use |
| Route withdrawn | Entry invalidated; no stale forwarding; fail-closed |
| Neighbour changed | Entry invalidated/reinstalled; no wrong MAC |
| Firewall deny | No bypass; packet dropped or CPU-path denied |
| Entry aged/cleared | No stale forwarding; CPU/drop fallback |

## 10. Independent hardware-execution evidence

Require converging evidence:

- packet capture at ingress and egress;
- supported counter/exception movement;
- table occupancy/entry state through a supported interface;
- a negative control that does not move the same evidence;
- absence of a software forwarding path for the positive flow (or a measurable path difference).

Latency alone, CPU load alone, throughput alone or a populated table alone is not proof.

## 11. Invalidation and firewall preservation

Mandatory invalidation events: route change, next-hop change, neighbour change, interface down/index
change, firewall/policy update, provider failure, BGP withdrawal, table/rule reorder.

The entry must not be installed before the firewall/neighbour/routing decision. A policy change must
invalidate affected entries before they can bypass the new policy. A global table flush is **not** a
harmless rollback; it can disrupt production and other projects.

## 12. Failure detection and abort

Stop immediately on:

- unexpected egress, loop, duplicate or wrong MAC;
- stale forwarding after withdrawal;
- firewall bypass;
- table/cache/resource anomaly;
- router unresponsive or recovery state change;
- baseline/config drift;
- another campaign becoming active.

Preserve evidence; do not improvise recovery.

## 13. Independent recovery and restoration

- Independent console/power path and a named recovery owner.
- Baseline: boot identity, firmware identity, configuration hash, interface/route/VLAN state,
  offload/table state.
- Own only the exact experimental entries; invalidate them and clear the cache.
- Restore any table allocation/register value changed by the experiment.
- Re-read the baseline and verify forwarding.
- If another actor changed the production configuration, do not restore an obsolete copy; report the
  drift.

## 14. Smallest recoverable footprint

One entry, one flow, one bounded table slice, one register configuration delta. No global table
flush, no global offload toggle, no module replacement, no firmware change.

## 15. Prerequisites

1. R1 shows a credible IPv6 hardware path.
2. Entry-layout, table ownership, register identity and firmware identity are established.
3. A recoverable/dedicated MT7621 is available.
4. D2 recovery is cleared by its owner; H7-P reports free.
5. Owner authorizes the exact R3 envelope, commands, abort rules and recovery.
6. Independent capture/observation and negative controls pass first.
7. No concurrent timing-sensitive campaign is active.

## 16. Non-claims

No R3 step is executed in Phase IV-A. No proactive IPv6 hardware capability is claimed. The proposal
does not authorize a production ER-X write, a global flush, a module load or a firmware change.
