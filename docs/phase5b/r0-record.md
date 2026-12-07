# R0 reconnaissance record

## Status

**EXECUTED — 2026-12-07T21:56:58Z to 2026-12-07T21:57:06Z**, inside the owner-granted
interval `2026-12-07T21:55:00Z–2026-12-07T22:25:00Z`. The H7-P admission probe returned
`free`; the union lock was acquired and released normally; all four commands returned 0.

## 1. Scope

R0 is a short, read-only identity and hook-status inspection. It does not require a
dedicated specimen, a second measurement host or a physical recovery console. It requires
an owner-granted observation interval and the H7-P shared lock.

R0 answers only:

- which kernel is running;
- which firmware build is running;
- whether `/proc/mt7621/hw_nat` reports both HNAT hooks installed.

R0 does **not** answer whether IPv6 is offloaded, whether a FOE entry exists, whether an
entry is bound or whether the PPE forwards the tested packets.

## 2. Admitted commands and correspondence

| Command | Observed | Correspondence |
|---|---|---|
| `uname -r` | `4.14.54-UBNT` | Matches the acquired shipping firmware's kernel. |
| `cat /proc/version` | `Linux version 4.14.54-UBNT (ubnt@f0c638b48616) (gcc version 6.3.0 20170516 (Debian 6.3.0-18)) #1 SMP Wed Sep 24 14:13:28 UTC 2025` | Matches the build string recorded in `docs/phase5a/evidence-index.md` (same compiler, date and `#1 SMP` build). |
| `cat /etc/version` | `EdgeRouter.ER-e50.v3.0.1.5862409.250924.1407` | Matches the acquired artifact version `v3.0.1.5862409.250924.1407`. |
| `cat /proc/mt7621/hw_nat` | `1` | Both HNAT hooks are installed. |

The acquired shipping artifact is the EdgeOS 3.0.1 ER-e50 archive with SHA-256
`e3d3fe0697bc01d8d9347f3df2b38ce093c2db69f6fa8ea65170270d59a8fb3d`; the kernel is
`4.14.54-UBNT`, build `v3.0.1.5862409.250924.1407`. The identity check is a correspondence
check, not proof that the running image is byte-identical to the acquired vmlinux.

## 3. Execution record

| Item | Value |
|---|---|
| Owner grant | `2026-12-07T21:55:00Z–2026-12-07T22:25:00Z` |
| Execution start/end (UTC) | `2026-12-07T21:56:58Z` / `2026-12-07T21:57:06Z` |
| H7-P admission probe | `free` (`CHECK_RC=0`) |
| H7-P lock acquisition | `LOCKED: acquired host, router` |
| H7-P execution result | `RUN_RC=0` |
| H7-P release | `host_lock_held=false`, `owner=null`; no owner record; no lock-holder process |
| `uname -r` | `4.14.54-UBNT` (`rc=0`) |
| `cat /proc/version` | see above (`rc=0`) |
| `cat /etc/version` | see above (`rc=0`) |
| `cat /proc/mt7621/hw_nat` | `1` (`rc=0`) |
| Unexpected command failures | none |

## 4. Interpretation

- Kernel and firmware identity correspond to the acquired shipping artifact.
- `/proc/mt7621/hw_nat` returning `1` means both HNAT hooks are installed. It does not
  prove that IPv6 traffic is eligible, that a FOE entry was created or bound, or that the
  PPE forwarded any packet.
- No table, register, ACL or FOE access was performed. No configuration, traffic, module
  load, kernel change or service restart occurred.
- The EdgeOS SSH login banner is interleaved in the raw stdout before each command's
  output. This is an sshd presentation artefact, not a command failure; the command output
  is the final line of each block.
- The H7-P acquisition line prints `host, router`; the SADR lock is acquired through the
  wrapper's `sudo -n flock` path and is not listed in that display string. The admission
  probe reported `free`, and the post-run status confirms normal release.

## 5. Limitations

R0 is one read-only snapshot. It does not observe:

- FOE entries, keys, states or counters;
- IPv6 parser eligibility or exception reasons;
- the bind path or the binding threshold;
- packet delivery or hardware hits;
- aging, reuse or collisions.

Those require the exact protocol in `docs/phase5a/physical-verification.md` and a separate
R3 authorization. R0 must not be used to support a path or capability claim.

## 6. Safety

The four commands above were executed once, inside the owner-granted interval, under the
H7-P union lock. No other router-side command was run. No lock was cleared and no other
project's state was modified.
