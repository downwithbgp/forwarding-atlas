# Observation-window request and execution record

## Status

**GRANTED AND USED — 2026-12-07T21:55:00Z through 22:25:00Z.** R0 executed at
`2026-12-07T21:56:58Z–21:57:06Z`. Admission probe `free`; H7-P lock acquired and released
normally; all four commands returned 0. Results are in [`r0-record.md`](r0-record.md).

This document preserves the pre-execution coordination snapshot and the request that the
owner granted. The sections below are historical except for the post-execution notes.

## 1. Pre-execution coordination snapshot (2026-12-07T21:04Z)

**Authorization basis.** The owner's instruction at that time stated that the existing
conditional R0 authorization remained valid. That was the basis for treating R0 as the only
candidate physical action; it was not itself a grant of an interval. The owner later granted
the bounded interval and the four admitted commands, and R0 executed within it.

Observed on 2026-12-07 at 21:04 UTC from the controller host:

| Item | Observation | Meaning |
|---|---|---|
| D2-R12 restoration | Owner-reported as verified in the current assignment; no independent closure record was re-inspected | Background fact only. It was not a current observation-window grant. |
| H7-P canonical host lock | Free; no owner record at `${XDG_RUNTIME_DIR:-/run/user/$UID}/edgeos-physical-mutation.lock` | The lock was not held at this instant. A free lock is not authorization. |
| H7-P `check` | **Not run at the snapshot** | It contacts the router and briefly acquires the router-native lock. It was run inside the granted window and returned `free`. |
| SADR lock | Not probed at the snapshot | `/run/sadr-qualification.lock` is root-owned. The H7-P probe later reported `free`. |
| EVPN / VXLAN | No physical lock held on the controller at the observed instant | Active development was recorded in the sibling project. No exclusive interval was inferred from silence. |
| SRv6 / H7-P | No physical lock held at the observed instant | The wrapper remained the serialization mechanism. |
| Legacyless | No lock mechanism | Recorded gap; the owner's grant covered the interval and no conflicting activity was found. |
| This project's interval | None at the snapshot | Later granted by the owner and used; see the status above. |

The absence of a marker, the absence of a lock holder, a historical lock release and a free
host lock are each insufficient. The owner must grant the interval, and each sibling project
must confirm that it has no conflicting physical work in that interval.

## 2. Existing mechanism and owners

- **Granting authority:** the ER-X owner/maintainer (the maintainer of this repository).
  The owner grants the bounded interval and the specific R0 command set.
- **Serialization mechanism:** the H7-P shared physical-mutation wrapper in the sibling
  `edgeos-srv6` project. It holds, in fixed order:
  1. the canonical host lock under `${XDG_RUNTIME_DIR:-/run/user/$UID}`;
  2. the root-owned SADR qualification lock;
  3. the router-native SRv6 lock;
  4. the EVPN D1/D2 locks;
  5. the EVPN instance/runtime locks.
  It fails closed while the external D2 marker reports `RECOVERY_REQUIRED`.
- **Sibling owners:** `edgeos-vxlan`/`edgeos-evpn` for D2 and EVPN physical state;
  `edgeos-srv6` for the H7-P wrapper and router-native lock; `edgeos-ipv6-sadr` for the
  SADR qualification lock; Legacyless for its unlocked configuration transactions.

The wrapper serializes cooperating actors. It does not grant authorization, and holding it
does not make an experiment safe.

## 3. Concrete R0 request

| Field | Requested value |
|---|---|
| Project | `forwarding-atlas` |
| Purpose | Phase V-B R0 identity and HNAT hook-status reconnaissance |
| Risk tier | R0 (read-only) |
| Proposed duration | 15 minutes exclusive, including admission and teardown; exact UTC start/end to be named by the owner |
| Lock holder | `physical_lock.py run --project forwarding-atlas --purpose "Phase V-B R0 identity and hook status"` |
| Router contact | One SSH session, read-only, no configuration mode |
| Traffic | None |
| Configuration change | None |
| Table/register/ACL access | None |
| Module load / kernel change | None |

### Admitted commands

Only the verified manifest in `docs/phase5a/r0-manifest.md` is requested:

```
uname -r
cat /proc/version
cat /etc/version
cat /proc/mt7621/hw_nat
```

The first three identify the kernel and firmware. The fourth reports only whether both HNAT
hooks are installed. No table dump, arbitrary register read, `/sbin/switch` command,
`devmem`, module load or configuration command is requested.

### Evidence to be retained

- controller-side start/end timestamps and the H7-P owner record;
- exact command transcript and exit statuses;
- output byte counts and SHA-256 values;
- the observed kernel and firmware strings;
- a statement of any command that is absent, denied or returns an unexpected format.

No configuration dump, production address, host key or credential is retained.

### Stop conditions

- the owner grant or any sibling confirmation is missing;
- the H7-P `check` is not free, or reports the D2 recovery marker;
- the SSH identity or host key differs from the expected management path;
- the device is in configuration mode or any prompt indicates a pending commit;
- a command is not in the manifest, requests a password, or produces unexpected output;
- any sibling project reports an active physical campaign or lock conflict.

Stop immediately, release the lock, preserve the transcript and report the blocker. Do not
retry by bypassing the lock.

## 4. Owner confirmation granted

The owner granted the interval and the four commands on 2026-12-07, with the window
`2026-12-07T21:55:00Z–22:25:00Z`. The grant included the H7-P admission probe, the union
lock, normal release, the two passive availability observers, and the owner's confirmation
that the other research agents were not conducting physical work on the ER-X. The list
below is preserved as the admission record.

A sufficient grant is a written record (a repository commit or an issue comment) that names:

1. the UTC start and end of the exclusive interval;
2. the project (`forwarding-atlas`), purpose and the four admitted commands;
3. the lock holder (`physical_lock.py run --project forwarding-atlas`) and the fact that it
   will hold the canonical host, SADR, router-native and EVPN locks for the whole session;
4. authorization for the H7-P `check` probe, which briefly contacts the router and acquires
   the router-native lock as an admission step;
5. confirmation that the D2 recovery is closed for the current generation and that no armed
   transaction remains;
6. confirmation that the sibling projects — EVPN/VXLAN, SRv6/H7-P, SADR and Legacyless —
   have no physical campaign, lock, configuration transaction or timing-sensitive work in
   the interval;
7. confirmation that no maintenance, upgrade, reboot or recovery action is scheduled in the
   interval;
8. the owner's acknowledgment that R0 is read-only and will not change configuration,
   traffic or hardware state.

The owner's 2026-12-07 authorization satisfied this record. The owner explicitly waived the
need for additional sibling-agent confirmations unless new conflicting activity appeared;
none was found at execution time.

## 5. Admission checklist — completed

- [x] Owner grant recorded with UTC start/end and the four commands.
- [x] D2 current-generation closure confirmed (R12; owner accepted the verified evidence).
- [x] H7-P `check` authorized and run at T0; returned `free`.
- [x] EVPN/VXLAN, SRv6/H7-P, SADR and Legacyless had no conflicting physical activity at
  execution time; the owner confirmed no other physical work.
- [x] No maintenance or upgrade in the interval.
- [x] H7-P `run` acquired the union and wrote the owner record.
- [x] R0 outputs recorded; `RUN_RC=0`.
- [x] Lock released and owner record cleared at the end; `host_lock_held=false`,
  `owner=null`.

R0 completed at 2026-12-07T21:57:06Z, inside the granted window. The window is now closed.
