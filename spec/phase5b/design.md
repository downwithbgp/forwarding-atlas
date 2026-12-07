# Phase V-B design — closure, admission and campaign designs

## Workstreams

### A — Closure review and corrected record

The closure review compares PR #6 against its base and checks four surfaces:

1. the PR description and merge instruction;
2. the executive report and current-facing Phase V-A documents;
3. the capability ledgers (reclamation and IPv6/silicon);
4. the README status section.

The review removes current-facing statements that the IPv6 lookup fields are zero because
the CPU does not write them. The corrected statement is narrower: the CPU does not write
the fields; hardware creates the UNBIND entry and its lookup keys; the CPU binds the same
entry and preserves them; the exact values are unobserved. The original hypothesis and its
withdrawal remain in the historical review/analysis records.

### B — Exact physical-verification protocol

The protocol defines an observation as a raw 80-byte entry read with a known entry index,
CPU reason, flow identity and generation. A field is accepted only when it equals the
controlled ingress value exactly, in the documented representation. Nonzero is not
equality. A snapshot is accepted only when its consistency can be established against
concurrent PPE DMA writes. A missing or torn snapshot is inconclusive.

The diagnostic hierarchy is:

1. shipping `/proc/mt7621/hw_nat` — hook status only, not entry evidence;
2. debug prints — bound-entry prints, not transient UNBIND evidence;
3. `FoeGetAllEntries` — a direct table walk whose ABI, filtering, decoding and consistency
   must be established before it is evidence;
4. lab-only bounded raw snapshot at the bind path — the minimum instrumentation if the
   shipping diagnostic cannot provide raw, consistent pre/post-bind entries.

### C — Coordination and observation window

The existing mechanism is the H7-P shared physical-mutation wrapper in the sibling
`edgeos-srv6` project. It holds the canonical host lock, the SADR lock, the router-native
lock and the EVPN locks in a fixed order, and fails closed on the external D2 recovery
marker. The wrapper serializes cooperating actors; it does not grant authorization.

The ER-X owner/maintainer grants the bounded interval. The D2 owner (`edgeos-vxlan`), the
H7-P owner (`edgeos-srv6`), SADR (`edgeos-ipv6-sadr`) and the unlocked Legacyless project
must each confirm that they have no physical campaign or lock conflict in the window.
Absence of a marker or a free host lock is not a substitute for those confirmations.

### D — R0 reconnaissance

R0 is limited to the verified manifest in `docs/phase5a/r0-manifest.md`. The execution
record maps each command to its expected identity and states the limitation. A firmware
or kernel mismatch stops the run. The hook-status read is not evidence of IPv6 offload,
entry creation, binding or forwarding.

### E — P1/P2/P3 campaign designs

P1 is the baseline native-IPv6 lifecycle campaign. It uses the corrected protocol and
separates four observations:

- packet delivery;
- entry creation (UNBIND, hardware-created);
- entry binding (CPU transition to BIND);
- actual hardware hits (entry hit evidence, not delivery alone).

P2 is the address/protocol-only 3-tuple campaign. It starts with well-formed packets
without extension headers and treats ICMPv6 as the first class. Extension-header classes
are deferred. Sharing is tested only after a single-flow baseline exists.

P3 is the flow-label discrimination campaign. It is deferred until P1 establishes
baseline learning. It treats four outcomes separately: hash-input change, lookup-key
change, parser change and no meaningful change. Cross-match tests, not FOE index alone,
decide between them.

### F — Readiness

Readiness separates:

- confirmed equipment (development host, ER-X, firmware/recovery artifacts, H7-P lock);
- candidate endpoints (the owner's Linux VM and Raspberry Pi 4);
- unconfirmed equipment (second physical host, capture tap, independent console);
- recovery prerequisites (maintenance window, local power, USB-TTL console, TFTP host,
  configuration backup, tested rollback).

No purchase is proposed. The production ER-X is not isolated in this phase.

## Decision gates

| Gate | Decision | Evidence |
|---|---|---|
| G0 | Closure review passes | corrected documents, full qualification, signed commits, CI |
| G1 | Protocol accepted | exact-equality rules, consistency rules, inconclusive rules |
| G2 | Observation window granted | owner grant plus sibling confirmations; H7-P check free |
| G3 | R0 admissible | G2 plus the verified manifest; no table/register/switch access |
| G4 | P1 physical access and raw-table evidence admissible | G3 plus R3 authorization, diagnostic qualification, isolated topology and recovery readiness |
| R1 | P1 traffic authorized | exact packet matrix and rate |
| R2 | P1 configuration authorized, if temporary isolated addressing changes the config | backup, tested rollback and owner approval |
| G5 | P1 admissible | G4 plus R1 and, where required, R2 |
| G6 | P2 admissible | G5 plus a completed P1 baseline and a 3T-specific authorization |
| G7 | P3 admissible | G5 plus a lab-only mode-change authorization and a recoverable platform |

## Evidence labels

- **BINARY-OBSERVED** — instruction, string or table present at a recorded address.
- **SOURCE-CORRESPONDED** — matching vendor source and binary control flow.
- **INFERRED** — a consistent interpretation not physically observed.
- **UNOBSERVED** — no raw entry snapshot exists.
- **INCONCLUSIVE** — a snapshot exists but equality, identity or consistency cannot be
  established.

## Safety invariants

- No live contact before G2.
- No table/register/switch access before G4.
- No production instrumentation at any gate.
- No lock clearing or foreign-state modification at any gate.
- No new R1–R5 authorization in this phase.
