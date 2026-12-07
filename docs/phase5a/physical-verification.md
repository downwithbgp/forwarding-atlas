# Exact physical verification protocol

## Status

Design only. No live authorization is granted. The production ER-X is not contacted and
no diagnostic is executed. Table access and lab instrumentation require separate R3
authorization after an owner-granted observation window.

## Purpose

Distinguish the competing field-ownership models without modifying the production router
or installing an experimental driver in this phase:

- **B1** missing implementation: the hardware does not populate the IPv6 lookup fields.
- **B2** intentional hardware ownership: the PPE populates the lookup keys and the CPU
  preserves them.
- **B3** conditional ownership: population depends on packet type, parser mode or state.
- **B4** incorrect structure interpretation: the 32-bit port field is a flow-label or
  other mode-dependent representation.
- **B5** lifecycle defect: the hardware populates the fields but software clears or
  corrupts them.

The earlier inference that the fields are zero because the CPU never writes them is
withdrawn. The absence of a CPU write is not evidence of a zero value. The protocol below
is designed to observe the value, not to infer it from the writer.

## 1. Observation unit and identity

An observation is a tuple:

```
(entry_index, entry_generation, flow_id, cpu_reason, raw_80_bytes, capture_id)
```

- `entry_index` is the FOE index supplied by the hardware or returned by the diagnostic.
  It is not sufficient identity: indices are aged, reused and subject to collisions.
- `entry_generation` is a monotonic generation for the table epoch. It changes when the
  table is cleared, the driver is reloaded, the router reboots or the configuration
  changes. A snapshot from another generation cannot be compared with the current flow.
- `flow_id` is the experiment's own identifier for the controlled tuple. It is carried in
  the packet payload, not in a header field whose value would change the lookup key.
- `cpu_reason` is the hardware reason reported with the packet, for example
  `HIT_UNBIND`, `HIT_UNBIND_RATE_REACH` or `HAS_OPTION_HEADER`. `HIT_PRE_BIND` is relevant
  only if pre-bind is enabled; it is unset in shipping.
- `raw_80_bytes` is the unmodified table entry. A decoded structure is secondary and
  cannot replace the raw bytes.
- `capture_id` links the snapshot to an independent ingress/egress packet record.

A flow is identified by its controlled ingress lookup key, not by its FOE index. The key
is:

- **5T:** ingress interface/VLAN, source address, destination address, source port,
  destination port and transport protocol (or the packet type that encodes it).
- **3T:** ingress interface/VLAN, source address, destination address and next header.

For a routed IPv6 flow the ingress and egress address tuple are normally the same. For a
NAT or tunnel flow they are not; the comparison must use the original ingress key, not
the rewritten egress tuple.

## 2. Exact-equality rule

The primary acceptance rule is **exact equality**, not nonzero:

| Field | Expected source | Equality test |
|---|---|---|
| IPv6 source address | controlled ingress packet | byte-for-byte in the documented entry word order, after the documented `ntohl` mapping; record both raw and decoded |
| IPv6 destination address | controlled ingress packet | same |
| Transport source port | controlled ingress packet | exact 16-bit numeric value |
| Transport destination port | controlled ingress packet | exact 16-bit numeric value |
| Transport protocol / next header | controlled ingress packet | exact value; no inference from the presence of ports |
| Packet type | controlled packet class | exact `IPV6_5T_ROUTE` or `IPV6_3T_ROUTE`, not merely "IPv6" |
| Entry state | observation point | exact `UNBIND` or `BIND`, not "valid" |
| Entry index | hardware/CPU reason | exact match to the reported index |

A value is not accepted because it is nonzero, plausible or consistent with the source.
A swapped source/destination port, a truncated address, a stale entry or a different
generation is a failure. If the hardware representation masks or compresses a field (for
example, a 20-bit flow label in a 32-bit field), the observation must state the
representation and compare against the expected representation; it is not an exact match
to the full transport tuple.

CPU-owned action fields are not part of the key comparison. Their changes are expected at
bind and are recorded separately.

## 3. Observation points

| Point | When | Required evidence | What it does not prove |
|---|---|---|---|
| O0 | before the flow | target slot is invalid/reserved/absent, or a stable previous-generation entry is identified | nothing about the flow |
| O1 | first packet(s), before bind | CPU reason `HIT_UNBIND`; hardware-supplied index; raw entry; `state=UNBIND` | entry creation by hardware is not yet separated from a pre-existing entry |
| O2 | at `HIT_UNBIND_RATE_REACH`, before the CPU bind path | same entry index; raw pre-bind bytes; exact key equality; generation | binding has not occurred |
| O3 | after `PpeSetEntryBind` | same index and generation; `state=BIND`; key fields unchanged; only documented CPU fields changed | forwarding has not been shown |
| O4 | during BIND forwarding | independent egress packet semantics plus hardware-hit evidence | delivery alone does not prove PPE traversal |
| O5 | after aging or invalidation | entry state/removal; no stale match for a new generation; reuse/collision disposition | a single observation does not characterize the whole aging curve |

O2 and O3 must use the same entry generation. If the entry is evicted, reused or replaced
between them, the comparison is invalid, even if the index is the same.

> The P1 execution package uses the owner-defined O0–O5 evidence labels. See
> [`docs/phase5b/p1-native-ipv6-lifecycle.md`](../phase5b/p1-native-ipv6-lifecycle.md) §5 for
> the mapping to these observation points. Where only the shipping get-all diagnostic is
> used, the canonical raw-entry points above are unavailable and the observation is
> reconstructed-field evidence.

## 4. Diagnostic qualification

### 4.1 `/proc/mt7621/hw_nat`

The proc file reports whether both HNAT hooks are installed. It does not expose entries,
keys, states, counters or IPv6 eligibility. It cannot answer B1–B5.

### 4.2 Bound-entry debug prints

`FoeDumpEntry`/`foe_table_show_entry` print bound entries. They are not a transient
UNBIND capture, may decode fields, and may not be reachable in shipping. They are not
sufficient for O2.

### 4.3 `FoeGetAllEntries`

Before this diagnostic is used as evidence, establish all of the following from source and
a lab build:

- the exact ioctl command number, argument struct layout and ABI version;
- whether the output is a raw entry array, a decoded structure or a filtered subset;
- the buffer length, entry count, output bounds and `copy_to_user` behaviour;
- the state filter semantics: whether `UNBIND`, `BIND`, `INVALID` and reserved states can
  be selected, and whether the filter is applied before or after copying;
- whether the call locks the table, walks it without a lock, or races with bind/age;
- whether it can return a transient UNBIND entry or only a longer-lived snapshot;
- whether any read path writes the table, changes state or consumes a clear-on-read
  counter.

`FoeGetAllEntries` shares a dispatch with bind/unbind/invalid operations and walks
`PpeFoeBase[hash_index]`. A table walk is not atomic. It may miss a transient state, may
copy a torn entry, and may decode fields. Until the ABI and consistency are proven, it is
a candidate diagnostic, not evidence. It is a table operation and requires R3
authorization. The shipping path is reconstructed, not raw; its specific limitations are
recorded in [`docs/phase5b/foe-diagnostic.md`](../phase5b/foe-diagnostic.md).

## 5. Snapshot consistency

The PPE writes the DMA-backed table concurrently with the CPU. A single `memcpy` is not an
atomic observation. A snapshot is accepted only if one of these holds:

1. **Quiescent entry:** the entry is not being created, bound, aged, hit or reused during the
   read, and the key region, state and timestamp are stable before and after. A full-byte
   identity check is permissible here.
2. **Key-region double-read agreement:** for a live entry, two consecutive reads of the key
   region (addresses, ports/protocol and packet type), separated by the platform's documented
   cache invalidate/barrier sequence, are byte-identical and have the same entry index, type,
   state and generation. Volatile bind metadata (`pcnt`, `time_stamp`) may change between
   reads; record each value separately and do not require it to be identical. The
   cache/barrier sequence must be documented and qualified under G4; if it is not, a live
   snapshot is inconclusive unless the entry is quiescent.
3. **Sequence/lock proof:** the diagnostic exposes a sequence counter or lock that provably
   covers the entry copy.

If none holds, the snapshot is **inconclusive**. Do not average, merge, reconstruct or
choose the "more plausible" of two torn reads. Do not infer a field value from a decoded
print when the raw bytes were not captured.

For a table walk, consistency is per entry. A globally consistent table snapshot is not
assumed unless the implementation proves it (for example, by stopping the PPE or by a
documented table lock). The observation record must state which consistency method was
used and its limitation.

## 6. Flow identity, generation, aging, reuse and collisions

- Give every probe flow a unique `flow_id` and a fresh tuple. Do not reuse a tuple until
  the previous entry is confirmed aged or invalidated.
- Record the table generation and the flow start time. A BIND entry from an older
  generation is not evidence for the current flow.
- Observe aging at the shipping configuration; do not change timers. Record the elapsed
  time and the entry state at each observation.
- After aging, send a new flow with the same tuple but a new `flow_id`. If it matches the
  old entry, the old entry was not invalidated; if it creates a new entry, record the new
  index and generation.
- Collisions: if two controlled flows map to the same index, record both flow identities,
  the index, the state and which flow the hardware reports. A shared index is not proof
  that the hardware matched the wrong flow; it is a collision that must be dispositioned.
- Reuse: an index that previously held flow A and now holds flow B is not evidence about
  flow A. The old generation is closed.

## 7. Path proof

Packet delivery and a BIND entry are **not** proof that the tested packets traversed the
PPE. They are separate observations:

- **Delivery:** the egress capture shows the expected packet semantics.
- **Creation:** a hardware-created UNBIND entry exists with the expected key.
- **Binding:** the CPU transitioned the same entry to BIND without changing the key.
- **Hit:** the BIND entry was actually used for forwarding.

A hardware-hit observation must be one of:

- a supported per-flow counter or accounting block whose ownership and per-flow semantics
  are established for this firmware (not currently established on MT7621);
- an offload-enabled/offload-disabled differential with identical packet semantics and a
  tested rollback (a configuration change, requiring R2);
- an independently authorized lab trace;
- a CPU reason that explicitly reports a BIND hit, if such a reason exists and is observed.

Do **not** use the UNBIND `pcnt` or the CPU-written BIND timestamp as a BIND hit counter:
`pcnt` exists only in the UNBIND view and its bits are reinterpreted at bind, and the BIND
timestamp is written by the CPU at bind. If none of the accepted observations is available,
report "delivery observed; hardware hit unproven". Do not upgrade a delivery observation
into a path claim.

## 8. Decision rules

| Model | Supported when | Falsified or weakened when |
|---|---|---|
| B2 hardware ownership | O2 raw UNBIND entry exists with exact key equality; O3 BIND preserves the key; O4 hit evidence; no CPU key write | key mismatch, entry absent, key changes at bind, or hit unproven |
| B1 missing implementation | a hardware-created UNBIND entry (CPU reason and index) has raw key fields exactly zero across consistent snapshots, and O3 remains zero | a nonzero or mode-dependent key appears; the "zero" is only a decoded/software-filled value |
| B3 conditional ownership | keys differ reproducibly by packet type, parser mode or state, with the condition recorded | the difference is explained by a torn read, a different flow or a different generation |
| B4 representation | the port field holds a flow label or another mode-dependent representation under the documented mode; the codec exposes both views | the field is identical to the transport tuple under both views |
| B5 lifecycle defect | keys are populated before bind and then changed or cleared by the CPU | the change is a documented bind field, not a key; or the snapshot is torn |

Any of the following makes the observation **inconclusive**, not a negative result:

- no raw 80-byte snapshot;
- a decoded structure without raw bytes;
- an inconsistent or torn snapshot;
- a missing CPU reason or entry index;
- an entry-index reuse without generation tracking;
- no hit evidence for a path claim;
- a firmware/kernel mismatch with the acquired artifact.

## 9. Minimum lab instrumentation

If the shipping diagnostic cannot provide a raw, consistent pre/post-bind entry, the
minimum instrumentation is a lab-only build — not the production kernel — with a bounded,
disabled-by-default raw snapshot at two points:

1. `PpeRxHandler`, when `FOE_AI(skb) == HIT_UNBIND_RATE_REACH` and before the normal stack
   return, copy the 80-byte `PpeFoeBase[FOE_ENTRY_NUM(skb)]`.
2. `PpeSetEntryBind`, after the state transition, copy the same entry again.

Each record must include the entry index, CPU reason, packet type, state, table
generation, flow identifier, timestamp and a sequence number. To satisfy the consistency
rule, the instrumentation must either capture the key region twice within the bounded
record (with the platform's documented barrier) or record it at a point where the key region
is provably stable, and record volatile bind metadata separately. The copy is bounded to the
rate-reached bind event; the feature is off by default; the recovery build removes it. This
is an instrumentation proposal, not an authorized change. Do not add it to the production
kernel, do not load a module, and do not write the FOE table.

## 10. Flow-label and 3-tuple experiments

The flow-label experiment and the 3-tuple experiment use this protocol. They are specified
separately in `docs/phase5b/p3-flow-label-discrimination.md` and
`docs/phase5b/p2-ipv6-three-tuple.md`. Neither is authorized by this document.

## 11. Safety

No live authorization is granted. The production ER-X is not contacted. No table,
register, ACL or FOE write is performed. Table access and lab instrumentation require a
separate R3 authorization and a recoverable, isolated platform. A missing or inconsistent
snapshot is reported as inconclusive, not as evidence for any model.
