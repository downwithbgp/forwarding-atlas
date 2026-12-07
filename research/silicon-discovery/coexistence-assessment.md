# Concurrent-project coexistence assessment

**Date:** 2026-12-07
**Scope:** Read-only inspection of local continuation and coordination records. No router contact,
no lock acquisition and no modification of another project's files.

## 1. What was inspected

| Project / record | Finding |
|---|---|
| `edgeos-srv6/docs/phase-h7/physical-mutation-lock.md` | Canonical host lock and union lock protocol for ER-X physical mutation. H7-P wrapper fails closed while the external D2 recovery marker is present. Records that SADR adopted the wrapper, vxlan/evpn declined adoption, and legacyless has no lock (recorded gap). |
| `edgeos-srv6/docs/phase-h7/d2-recovery-handoff.md` | External D2 recovery active as observed at 2026-12-04T14:56:44Z: the recovery marker reports `RECOVERY_REQUIRED`, with recovery locks and tooling present. Physical mutation, module load, SID installation and daemon activation on the ER-X are prohibited. Read-only discovery is permitted only where it does not interfere; the router must not be treated as a clean idle baseline. |
| `edgeos-srv6/docs/phase-h7/continuation.md` | H7 physical campaigns restored the then-current production baseline, but later production configuration changed during the session. Old physical verdicts are scoped to the old baseline. |
| `edgeos-srv6/docs/phase-h7/physical-campaign.md`, `ownership.md`, `standing-auth-status.md` | Physical ownership, window and restoration rules; a separate project's authorization does not transfer to this project. |
| `edgeos-ipv6-sadr/docs/hardware-qualification-plan.md` | Plan-only; separate authorization, maintenance window, abort/rollback owner. |
| `edgeos-vxlan/docs/issue-3-hardware-evidence.md`, `issue-3-hardware-validation-runbook.md` | Physical ER-X sessions/rules of engagement under the vxlan/EVPN programme. |

No credentials, private keys, production flow tables or topology details were read or copied.

## 2. Current coexistence conclusion

**Live reconnaissance is deferred.** The local record is not merely "another campaign may be
running": it records an external fail-closed recovery state whose owner is `edgeos-vxlan`, and the
H7-P wrapper's `check` is designed to return `RECOVERY:D2-RECOVERY-REQUIRED` while that state
exists. The state was observed on 2026-12-04; this assessment does not assume it is still current,
but it also cannot verify the current router state without the very SSH contact that requires a
verified observation interval. Contacting the router to check whether contact is safe would invert
the gate.

Therefore:

- No SSH connection, command, read-only query or packet was sent to the ER-X in this session.
- No host or router lock was acquired. No competing lock file was created.
- No other project's coordination or recovery file was modified.
- Deliverable 8 (live read-only reconnaissance report) is **deferred, not completed**.
- Offline source archaeology, EdgeOS-compatible source analysis, register/FOE reconstruction,
  codec work and candidate mining proceed.

This is the assignment's prescribed fallback: if coexistence cannot be established, continue
offline research rather than stopping the phase.

## 3. Resume gate for a future live session

A future read-only reconnaissance session requires all of:

1. The D2 owner (`edgeos-vxlan`) completes recovery and independently verifies a clean state.
2. A fresh read-only production baseline identity is captured from the then-current configuration
   using the minimum fields needed for comparison; secrets, keys and production topology are
   redacted, and no full configuration dump is published.
3. `edgeos-srv6/scripts/h7/physical_lock.py check` no longer reports
   `RECOVERY:D2-RECOVERY-REQUIRED`; the canonical host lock can be acquired for the whole session.
4. The owner confirms a maintenance/observation interval for this project. The H7 authorization does
   not transfer.
5. A pre-approved R0-only command manifest exists with exact commands, output caps, timeouts, remote
   enforcement and abort conditions; no register reads, no FOE-table dump and no debugfs access that
   requires module loading. Total initial observation is under one minute and individual commands
   ordinarily under five seconds. The existing risk tiers in
   [`../../docs/safety/physical-execution-gate.md`](../../docs/safety/physical-execution-gate.md)
   remain in force.
6. The observation record captures time, boot identity, firmware identity, concurrent campaigns,
   environment state, observer effects and sanitisation.

If any condition is missing, live work remains deferred.

## 4. Effect on this phase

- The source/architecture/FOE/capability work is independent of live access.
- The strongest candidates are selected so that their first discriminating experiments are
  low-risk and can be designed now, not executed now.
- The continuation record preserves the deferred live item and the exact resume gate.
