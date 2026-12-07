# Proactive IPv6 forwarding-state feasibility

**Scope:** Campaign C. Offline analysis only; no FOE write, module load or live test.
**Companion:** `platforms/mediatek/mt7621/ipv6-foe.md`.

## 1. Question

Can software install a useful IPv6 forwarding entry **before** a packet arrives, outside the
ordinary conntrack/flowtable path, and keep it correct as routes, neighbours, policy and interfaces
change?

## 2. What the current Linux path does

1. A control-plane rule creates a software shadow entry:
   - `mtk_foe_entry_prepare()` builds the V1 entry;
   - `mtk_foe_entry_set_ipv6_tuple()` fills the tuple;
   - `mtk_foe_entry_commit()` hashes it and inserts it into `ppe->foe_flow`;
   - `entry->hash` is set to `0xffff`; the hardware entry is not written.
2. The first packet that misses/exception-hits the PPE reaches `mtk_ppe_check_skb()`.
3. `__mtk_ppe_check_skb()` matches the packet to the shadow entry and calls
   `__mtk_foe_entry_commit()`, which writes `ppe->foe_table`, timestamps it, executes barriers and
   clears the cache.
4. The hardware can then use the entry.

This is **reactive first-packet binding**, not proactive programming. It is a driver architecture, not
a demonstrated silicon requirement.

## 3. Can an entry be prepared without a preceding flow?

| Question | Answer | Evidence |
|---|---|---|
| Does the format represent a BIND entry? | Yes | IB1 state `BIND`, tuple/L2 fields |
| Does a public API write it before a packet? | No | `mtk_foe_entry_commit()` only creates a shadow; the writer is static |
| Can `__mtk_foe_entry_commit()` be called directly? | Only from kernel code; no exported API | static function; callers are the exception and L2-subflow paths |
| Does hardware require an unbound/packet-generated entry? | Unknown | no test; state machine suggests BIND is usable |
| Can a static entry persist? | The bit exists; boundary entries use it | no general persistent API; aging unknown |
| Can a unidirectional entry be represented? | Yes | one entry per flow rule; no reply synthesis |
| Can state persist independently of conntrack? | Not with the current path | flowtable lifetime owns the rule |

## 4. What proactive state would require

1. **Ownership:** a component that owns the entry, its table slot and its lifetime, separate from
   conntrack/flowtable.
2. **Validation:** a route, neighbour, interface and firewall decision before install; never install
   for an unresolved neighbour.
3. **Write path:** a safe call to the hardware writer, or a new API, with timestamp, cache clear and
   concurrency rules.
4. **Allocation:** boundary-slot avoidance, hash/collision handling, table capacity and eviction.
5. **Invalidation:** route withdrawal, next-hop change, neighbour change, interface down, policy
   change, firewall update, BGP withdrawal and provider failure.
6. **Observability:** a way to know whether the entry is installed and used, not merely present.
7. **Failure mode:** stale or ambiguous state must fall back to the CPU/drop, never misforward.

## 5. Lifecycle model (offline)

```
INTENT
  → validate route/neighbour/interface/firewall
  → choose key (3T/5T) and egress
  → allocate slot (avoid boundary/static)
  → prepare + write BIND
  → monitor dependency generation
  → on change: invalidate → revalidate → rewrite or remove
  → on failure: remove, clear cache, CPU/drop fallback
```

Rules:

- Every entry carries an ownership token and a dependency generation.
- A dependency change increments the generation; an entry from an older generation is invalid.
- A route/neighbour change must invalidate before a new entry is installed.
- A firewall/policy change must invalidate all entries that could bypass it.
- A global table flush is **not** a harmless rollback; it can disrupt other flows.
- The smallest recoverable experiment should own a bounded set of slots and restore them exactly.

## 6. Alternative programming models

| Model | Description | Evidence | Risk |
|---|---|---|---|
| Current flowtable offload | Reactive first-packet binding | implemented | stale state on policy/route change |
| Proactive exact-match cache | Controller derives entries from FIB/neighbour/policy | hypothesis | no write API; invalidation |
| Static/boundary entries | Use the static bit for persistent state | bit exists; boundary use | no general semantics |
| L2 subflow entries | Reuse the L2/subflow path | implemented for bridge | not IPv6 routing |
| Disable offload for guarded prefixes | Fail-closed software path | no hardware claim | loses acceleration |

None of the proactive models is established on MT7621.

## 7. Risks

- Stale forwarding after route/neighbour/policy change.
- Policy/firewall bypass.
- Resource exhaustion or hash collisions.
- Cache incoherence after a write.
- No notification from hardware on dependency change.
- No counter to distinguish installed from used.
- Interaction with the production flow table and other projects.

## 8. Verdict

**Representable, not implemented.** The V1 IPv6 entry can represent a BIND state, and the hardware
writer exists, but the current Linux path deliberately waits for a packet and owns state through
conntrack/flowtable. A proactive design needs a new write path plus an invalidation/ownership model.
It is a research lead for R3, not a capability. R3 must use a recoverable platform, not the shared
production ER-X, and must treat a global table flush as unacceptable.
