# Phase IV-A coexistence and recovery assessment

**Date:** 2026-12-07
**Scope:** Read-only inspection of the existing local coordination records. No router contact, no lock
acquisition and no modification of another project's files.

## 1. Recorded state

The Phase III assessment recorded, as observed on 2026-12-04:

- an external D2 `RECOVERY_REQUIRED` state owned by another project;
- a fail-closed H7-P physical-mutation lock that reports recovery required while that state exists;
- the rule that physical mutation, module load, SID installation and daemon activation on the ER-X are
  prohibited;
- read-only discovery only where it does not interfere, and the router must not be treated as a clean
  idle baseline.

Phase IV-A did not re-contact the router or the lock owner. The currency of the recorded state is
therefore **not assumed**; it must be re-verified at any future gate. What is established is that no
Phase IV-A artifact depends on a live observation.

## 2. What Phase IV-A did

- Read public source, OpenWrt/Linux history, issue threads and sibling-project documents.
- Extended the offline FOE codec, applicability matrix, ledger and intent prototype.
- Wrote R1/R3 proposals and safety/coexistence notes.
- Did **not** create, clear, replace or bypass any lock.
- Did **not** modify `edgeos-srv6`, `edgeos-vxlan`, `edgeos-ipv6-sadr` or any other project's
  coordination files.
- Did **not** contact the ER-X, send packets, read registers, write FOE state, load a module or change
  configuration.

## 3. Current conclusion

**Live work remains deferred.** The D2 state and H7-P lock are recorded as active blockers. Phase IV-A
does not claim they are currently free, and does not claim they are currently engaged; it treats them
as the gate requires until the owning project establishes otherwise through its existing mechanism.

The offline research is independent of live access. The strongest next physical step is R1, but it
cannot run until the resume gate is satisfied.

## 4. Resume gate

A future live session requires all of:

1. The D2 owner completes recovery and independently verifies a clean state.
2. A fresh read-only baseline is captured from the then-current configuration, with secrets and
   production topology redacted.
3. `edgeos-srv6/scripts/h7/physical_lock.py check` no longer reports
   `RECOVERY:D2-RECOVERY-REQUIRED`; the canonical host lock can be acquired for the whole session.
4. The owner confirms a maintenance/observation interval and authorizes the exact tier, topology and
   command/experiment manifest.
5. The observation record captures time, boot identity, firmware identity, concurrent campaigns,
   environment state, observer effects and sanitisation.
6. No concurrent timing-sensitive campaign is active.

For R3, add:

7. A recoverable/dedicated MT7621 platform; the shared production ER-X is not eligible.
8. Exact entry-layout, table-ownership, register and firmware identity.
9. Independent recovery path and a named recovery owner.
10. Separate R3 authorization; R1 authorization does not transfer.

## 5. Effect on the Phase IV-A deliverables

- R1 and R3 are proposals, not executions.
- No live observation exists; S6 (owner device) remains UNKNOWN.
- The ADR/safety/verification records remain authoritative; this document does not replace them.
- If any gate condition is missing, live work remains deferred and offline work continues.

## 6. No competing mechanism

Phase IV-A did not invent a substitute authorization, a new lock, a recovery marker or a
project-specific exception. An authorization granted to another project does not transfer to
Forwarding Atlas. A global table flush is not treated as a harmless rollback.
