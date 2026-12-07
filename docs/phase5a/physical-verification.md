# Minimal physical verification proposal

## Purpose

Distinguish the competing field-ownership models without modifying the production
router or installing an experimental driver in this phase:

- **B1** missing implementation: IPv6 ports/protocol are never populated and are
  unusable.
- **B2** intentional hardware ownership: the PPE populates the lookup keys and the CPU
  preserves them.
- **B3** conditional ownership: population depends on packet type/parser mode/state.
- **B4** incorrect structure interpretation: the 32-bit port field is a flow-label or
  other mode-dependent representation.
- **B5** lifecycle defect: hardware populates the fields but software clears or
  corrupts them.

## Observations required

| Point | Observation |
|---|---|
| Before flow arrival | Entry is zero/invalid or a reserved static entry |
| After hardware learning | UNBIND entry exists; `pkt_type`, state, addresses, ports/protocol |
| Before CPU bind | Same entry at `HIT_UNBIND_RATE_REACH` (the CPU has not yet run the bind path) |
| After CPU bind | State BIND; keys unchanged; L2/IB2/action fields populated |
| Delivery | Native IPv6 packet forwarded correctly |
| Binding/hit | CPU reason, entry state, counters |
| Exceptions | `HAS_OPTION_HEADER`, `IPV6_5T_6RD_WITHOUT_TCP_UDP`, TTL/FIN, multicast |

The decisive comparison is the 80-byte entry **before** and **after** the CPU bind:
if the ports/protocol are nonzero before and unchanged after, B2 is supported; if they
are zero before and after, B1 is supported; if they change, B3/B5 is supported.

## Existing diagnostics

- `/proc/mt7621/hw_nat` only reports whether both HNAT hooks are installed. It does
  not expose entry state.
- `FoeDumpEntry`/`foe_table_show_entry` are debug prints for bound entries; they are
  not a transient UNBIND capture.
- `FoeGetAllEntries` (`foe_fdb.c`) walks `PpeFoeBase[hash_index]` directly and filters
  on caller-supplied `opt->entry_state`; it shares a dispatch with HW_NAT_BIND/UNBIND/
  INVALID. It may capture a longer-lived UNBIND entry without a kernel rebuild, but it
  is a table operation (R3), may miss transient state, and needs authorization.
- No existing supported diagnostic is sufficient for a guaranteed pre-bind snapshot.

## Minimal lab instrumentation

The least invasive first attempt is an authorized, state-filtered `FoeGetAllEntries`
dump in a lab; if it cannot capture pre-bind state, use the bounded instrumentation
below. A lab-only kernel build (not production, not this phase) may add a bounded,
disabled-by-default snapshot at two points:

1. `PpeRxHandler`, when `FOE_AI(skb) == HIT_UNBIND_RATE_REACH` and before the normal
   stack return, copy the 80-byte `PpeFoeBase[FOE_ENTRY_NUM(skb)]` into a small
   per-CPU ring buffer or seq_file record.
2. `PpeSetEntryBind`, after the state transition, copy the same entry again.

Each record should include the entry index, CPU reason, packet type, state, keys,
timestamp and a sequence number. Overhead is bounded (one 80-byte copy only on the
rate-reached bind event), the feature is off by default, and a recovery build removes
it. This is an instrumentation proposal, not an authorized change.

Do not add instrumentation to the production kernel, do not load a module, and do not
write the FOE table.

## Flow-label experiment

Only after source applicability is accepted, a separate lab experiment may:

- enable `BIT_IPV6_HASH_FLAB` in a lab build;
- generate IPv6 TCP/UDP and 6RD flows with controlled nonzero, zero and colliding
  flow labels;
- compare entry fields and hash distribution with the bit off;
- test `BIT_IPV6_HASH_GREK` interaction and 3T/extension-header exceptions.

No production-router bit change is authorized.

## 3-tuple experiment

On the same lab setup, send ICMPv6, Hop-by-Hop, Fragment Header and ESP packets and
capture the CPU reason plus the entry before binding. This determines whether a
non-TCP/UDP packet can genuinely enter a 3T hardware path or is always an exception.

## Success/falsification

- **B2 success:** hardware UNBIND entry has nonzero IPv6 ports/protocol before bind;
  CPU bind leaves them unchanged; hardware forwards.
- **B1 success:** entry keys are zero before and after; the hardware never populated
  them; a software patch may be justified.
- **B3 success:** keys differ by packet type/state/mode; a conditional model is needed.
- **B4 success:** the port field is a flow label under FLAB; the codec must expose both
  interpretations.
- **B5 success:** keys are populated then changed/cleared by the CPU; the correct
  patch is to preserve, not add, fields.
- **Falsification of any model:** wrong CPU reason, no entry index, no hardware
  forwarding, or an entry that cannot be read before binding.

## Safety

No live authorization is granted. The production ER-X is not contacted. The proposal
is offline design only.
