# Physical execution blockers and single-device readiness

**Status:** No physical action authorized. No router contact, lock acquisition, configuration change,
register/table access, module load or FOE write.

## 1. Coordination state (read-only)

| Item | Observed | Meaning |
|---|---|---|
| D2 recovery | `/root.dev/ixd2-rollback/result = RECOVERY_REQUIRED`, stage `watchdog-validate`, restore/package locks present; last local observation 2026-12-04T14:56:44Z | D2 owner `edgeos-vxlan` must clear it and issue a closure record; this project cannot clear it |
| D2 closure record | **Not found** in the inspected `edgeos-vxlan`/`edgeos-srv6` records; the handoff was last modified 2026-12-04 and recent `edgeos-vxlan` commits are product docs, not D2 closure | No authorization inferred from file absence |
| H7-P wrapper | Designed to fail closed with `RECOVERY:D2-RECOVERY-REQUIRED`; host lock free at last record | `check` not run because it may SSH/acquire the router lock; no lock acquired |
| EVPN / edgeos-vxlan | Active development through 2026-12-07; no exclusive physical window recorded | Concurrent mutation/timing work is possible; no observation interval |
| Observation interval | None recorded for this project | Owner must grant one; H7 authorization does not transfer |

**Precise blocker:** the D2 recovery owner (`edgeos-vxlan`) must complete recovery and issue a valid
closure; the owner must grant an observation/maintenance interval; the H7-P wrapper must report free
and the canonical host lock must be acquirable for the whole session. Until then, live work is
blocked. This project did not modify any coordination record or clear any marker.

## 2. Physical execution blockers

| Blocker | Status | Consequence |
|---|---|---|
| D2 recovery / closure | Active as last observed; no closure record | Any physical mutation and observation-sensitive work blocked |
| H7-P lock / window | Fail-closed wrapper; no interval | No exclusive physical session |
| Target driver/table access | Actual EdgeOS vendor swconfig `mt7530` via MDIO-indirect access; no VTCR lock; no ACL/rate/trTCM programming; raw ioctl gated/unverified | Upstream DSA assumptions invalid; ACL experiment blocked until the actual driver/key/access is established |
| Counter readout | No established ACL counter read path | Counter-only experiment cannot observe its signal; MIB/capture primary |
| Action semantics | Counter-only undemonstrated; zero `VAWD2` unknown | A “counter-only” rule may change forwarding/default/FDB |
| Recoverable specimen | No dedicated ER-X; no confirmed console/recovery media; production unit in use | High-risk experiments blocked; temporary isolation not currently feasible |
| Firmware/recovery image | EdgeOS 3.0.1 firmware artifact not obtained; recovery integrity not established | No tested rollback image |
| Measurement hosts | One physical NIC on the dev host; no confirmed second host/Raspberry Pi; no capture tap | No independent generation/reception or capture completeness path |
| Authorization | No R0/R1/R3 authorization or maintenance window | Physical work not authorized |

## 3. Single-device isolation and recovery feasibility

| Condition | Status | Note |
|---|---|---|
| Physical disconnection from production | Possible only in an owner maintenance window | Not authorized; household connectivity impact |
| Independent console/power recovery | **Not confirmed** | Required for high-risk work |
| Known-good firmware/recovery image | **Not confirmed** | EdgeOS 3.0.1 artifact unavailable; recovery media not established |
| Configuration backup and hash | Can be captured during an authorized R0; not done | Must be off-device and hash-verified |
| Recovery-image integrity | **Not established** | No tested restore |
| Restoration verification | Design possible; not tested | Needs baseline and independent management |
| Household impact | Production router; isolation disconnects service | Owner must schedule a window and fallback |
| Concurrent EVPN/D2 commitments | Active; no exclusive window | H7-P union lock must be held |
| Shared hardware-state ownership | D2 owner `edgeos-vxlan`; H7-P union lock | This project owns neither |
| Expected failure modes | Management loss, VTCR timeout, stuck port ACL, config drift, module/ioctl fault | No tested recovery for ACL state |

**Verdict:** temporary physical isolation of the production ER-X is **not currently feasible** as a
high-risk experiment. VLAN isolation alone is insufficient because the switch/PPE/DRAM/queues are
shared. A read-only R0 inspection may be feasible once D2 is cleared and the owner grants an
observation interval; high-risk R3/R4 work remains blocked until independent console/recovery, a
known-good image and a tested rollback exist.

## 4. Minimum equipment checklist (unresolved only)

1. **ER-X specimen / temporary isolation** and an owner maintenance window.
2. **Independent console/power recovery path** that does not traverse the device.
3. **Known-good EdgeOS 3.0.1 recovery image** with hash, plus an off-device configuration backup.
4. **Second physical host or second NIC** for independent generation/reception; a Raspberry Pi 4 can
   serve this role only if the owner confirms availability and a point-to-point link (no LAN scan).
5. **Capture tap/SPAN or independent capture endpoint** to verify capture completeness.
6. **Stable IPv6 addressing plan** using ULA/documentation space, approved by the owner.
7. **Exact device/firmware/driver identity** recorded during R0.

Confirmed available: the development host (Linux 6.8 KVM, 20 logical CPUs, 46 GiB, one virtio NIC,
software timestamps, netns/veth/netem/tcpdump/tshark/iperf3/Python). A hardware-timestamp NIC is
**not** required for sequence-number accounting; it is needed only for sub-microsecond timing claims
and is optional for the first campaign.

## 5. Recommended owner decisions

1. Authorize or decline a bounded **R0 read-only status inspection** and name the observation interval.
2. Choose **dedicated device vs temporary isolation**; if temporary, provide maintenance window,
   console/power recovery, known-good image and off-device backup.
3. Confirm which of the unresolved equipment items exist; do not assume Raspberry Pi availability.
4. Decide whether to pursue target-specific ACL table access (vendor module/ioctl). If no safe,
   reviewable access path exists, stop the ACL campaign rather than improvising.
5. Decide whether to send the FOE maintainer inquiry.
6. Authorize the PR merge order when ready; do not merge automatically.

## 6. Verdict

The project is at a **readiness boundary**, not a hardware capability boundary: the offline model is
useful, but the actual driver/access, counter readout, recoverable specimen and coordination gates are
not established. No physical campaign is authorized. The immediate next action is an owner decision
on R0 and the equipment/recovery items, not another model.
