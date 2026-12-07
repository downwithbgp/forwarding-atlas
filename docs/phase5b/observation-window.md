# Observation-window request and current blocker

## Status

**BLOCKED.** No bounded observation interval has been granted for this project. R0 has not
been executed. This document is a request and a coordination record; it is not a clearance.

## 1. Current coordination state (read-only)

**Authorization basis.** The owner's current instruction states that the existing conditional
R0 authorization remains valid. That is the basis for treating R0 as the only candidate
physical action; it is not a grant of an interval, and this repository contains no earlier
R0 execution record. The owner must still record the bounded interval and the four admitted
commands in section 4.

Observed on 2026-12-07 at 21:04 UTC from the controller host:

| Item | Observation | Meaning |
|---|---|---|
| D2-R12 restoration | Owner-reported as verified in the current assignment; no independent closure record was re-inspected | Background fact only. It is not a current observation-window grant. |
| H7-P canonical host lock | Free; no owner record at `${XDG_RUNTIME_DIR:-/run/user/$UID}/edgeos-physical-mutation.lock` | The lock is not held at this instant. A free lock is not authorization. |
| H7-P `check` | **Not run** | It contacts the router and briefly acquires the router-native lock. It is an admission step, not a pre-admission probe. |
| SADR lock | Not probed | `/run/sadr-qualification.lock` is root-owned. SADR has adopted the H7-P wrapper for its R3 session; its state must be confirmed by its owner. |
| EVPN / VXLAN | No physical lock held on the controller at the observed instant | Active development is recorded in the sibling project. No exclusive interval is inferred. |
| SRv6 / H7-P | No physical lock held at the observed instant | The wrapper remains the serialization mechanism. No live campaign is inferred. |
| Legacyless | No lock mechanism | Recorded gap. Its owner must confirm that no configuration transaction overlaps the window. |
| This project's interval | None | This is the blocker. |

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

## 4. Confirmation required from the owner

A sufficient grant is a written record (a repository commit or an issue comment) that names:

1. the UTC start and end of the exclusive interval;
2. the project (`forwarding-atlas`), purpose and the four admitted commands;
3. the lock holder (`physical_lock.py run --project forwarding-atlas`) and the fact that it
   will hold the canonical host, SADR, router-native and EVPN locks for the whole session;
4. authorization for the H7-P `check` probe, which briefly contacts the router and acquires
   the router-native lock as an admission step;
5. confirmation that the D2 recovery is closed for the current generation and that no armed
   transaction remains;
6. confirmation from each sibling project — EVPN/VXLAN, SRv6/H7-P, SADR and Legacyless —
   that it has no physical campaign, lock, configuration transaction or timing-sensitive
   work in the interval;
7. confirmation that no maintenance, upgrade, reboot or recovery action is scheduled in the
   interval;
8. the owner's acknowledgment that R0 is read-only and will not change configuration,
   traffic or hardware state.

### If the owner must coordinate manually

The manual confirmation must be one record, not a chain of assumptions. It must list each
sibling project, the person or project record confirming it, the UTC confirmation time and
the statement: "no physical campaign, lock, configuration transaction or timing-sensitive
work in the named interval." The owner must also record the start/end and the four commands.
Silence, an absent marker, a free host lock or a historical release is not a confirmation.

## 5. Admission checklist

- [ ] Owner grant recorded with UTC start/end and the four commands.
- [ ] D2 current-generation closure confirmed.
- [ ] H7-P `check` authorized as an admission step.
- [ ] EVPN/VXLAN, SRv6/H7-P, SADR and Legacyless confirmations recorded.
- [ ] No maintenance or upgrade in the interval.
- [ ] H7-P `run` acquires the union and writes the owner record.
- [ ] R0 transcript and hashes recorded.
- [ ] Lock released and owner record cleared at the end.

Until every box is checked, the correct state is **blocked**, not "probably clear".
