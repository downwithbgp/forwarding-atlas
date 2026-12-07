# Phase III physical safety and recovery plan

**Status:** Design only. No physical experiment is executed. The production ER-X is not a test
target. The existing gate in
[`../../../docs/safety/physical-execution-gate.md`](../../../docs/safety/physical-execution-gate.md)
remains authoritative.

## 1. Authorization chain

A future experiment requires, in order:

1. Owner authorization for the specific tier, device, topology, window and purpose.
2. Coexistence clearance: the external D2 recovery is cleared by its owner, the H7-P lock is free,
   and no concurrent timing-sensitive campaign is active.
3. A fresh read-only baseline against the then-current configuration, with secrets redacted.
4. A pre-approved command/experiment manifest with exact commands, output caps, timeouts, abort
   conditions and remote enforcement.
5. A named rollback owner and a tested recovery path.
6. A pre-registered hypothesis, controls, expected observations and falsification criterion.

An authorization for another project does not transfer. A maintenance window for another campaign
does not transfer.

## 2. Safety principles

- **Fail closed.** If a check is uncertain, stop before mutation.
- **No unknown register writes.** A field must be documented/source-derived and its side effects
  understood before an R3/R4 experiment.
- **No arbitrary scanning.** No `/dev/mem`, `/dev/kmem`, unrestricted `devmem`, unverified `ethtool`
  register dumps or unrestricted debug interfaces.
- **No module loading without R5.** Loading a new kernel module is an R5-class change, not an R0/R1
  convenience.
- **No production traffic.** Stimuli are isolated and bounded.
- **No silent fallback.** A software-forwarded packet is not reported as hardware-executed.
- **No stale state.** Any hardware entry derived from a control-plane decision is invalidated on a
  withdrawal.
- **No recovery improvisation.** A failed fail-closed check is a stop condition.

## 3. Forbidden register/field classes

Until a specific field is qualified through the appropriate gate, the following are excluded from
the initial exploration envelope:

- clock, reset, power-domain and PLL controls;
- flash, boot, recovery and fuse controls;
- DMA address/base registers for unverified tables;
- memory-controller and cache-coherence controls outside the documented FOE path;
- undocumented MMIO ranges and indirect-register windows;
- global offload/forwarding selectors that can redirect production traffic;
- any register with unknown clear-on-read, FIFO-pop or latching semantics.

A VLAN is not sufficient isolation for a register/FOE experiment that uses globally shared
acceleration resources.

## 4. Abort conditions

Stop immediately, preserve evidence and report if:

- the router becomes unresponsive or recovery state changes;
- a resource guard or watchdog raises an alarm;
- traffic appears at an unexpected port or is duplicated/looped;
- packet loss, latency or CPU behavior is inconsistent with the controls;
- the baseline configuration hash or boot identity changes unexpectedly;
- another campaign becomes active or its lock is taken;
- an inspection command behaves unexpectedly;
- the operator cannot explain the current hardware state.

Do not change router state to recover from an unexpected inspection result. Use the tested recovery
path.

## 5. Recovery

- Baseline: configuration hash, boot identity, firmware identity, interface/route/VLAN state,
  offload status and known temporary differences.
- Rollback: exact commands, expected output, owner and verification.
- Independent console/power path where available.
- For R3/R4: a device that can be recovered or treated as expendable; no production ER-X R3/R4.
- After recovery: re-read the baseline, verify forwarding and preserve the recovery record.
- If an external actor changed the production configuration, do not restore an obsolete copy over
  it; report the drift.

## 6. Observation integrity

- Store raw observations in a protected local location.
- Publish only sanitized findings and necessary metadata.
- Do not commit production flow tables, topology, private addresses, credentials, serial numbers or
  unrelated logs.
- Record time, boot identity, firmware identity, concurrent campaigns, environment state, observer
  effects and the difference between live and offline evidence.
- Do not describe an EVPN-modified or otherwise non-stock environment as pristine stock EdgeOS.

## 7. Tier-specific gates

| Tier | Additional requirements |
|---|---|
| R0 | Command manifest, R0-only, no register/FOE reads, redacted baseline, total window < 1 minute initially. |
| R1 | Isolation attestation, bounded stimuli, positive/negative controls, independent capture. |
| R2 | Maintenance window, full backup, tested rollback, named owner, production-impact assessment. |
| R3 | Separate explicit authorization, recoverable device, independent recovery, pre-registered field/entry envelope. |
| R4 | R3 + high-risk gate + expendable platform + field-class allowlist and exclusion list. |
| R5 | Separate installation/recovery qualification, recovery media, independent observer. |

No R1–R5 experiment is executed in Phase III.
