# Hardware readiness for R0 and P1

## Status

**Offline inventory only.** No router was contacted, no network discovery was run, no
device was isolated and no hardware was purchased. This record distinguishes confirmed
equipment from candidate equipment and states the minimum recovery prerequisites.

## 1. Confirmed equipment and artifacts

| Item | Evidence | Consequence |
|---|---|---|
| ER-X (ER-e50) | sole production unit; EdgeOS 3.0.1 build 5862409, kernel 4.14.54-UBNT | R0 can use it read-only once a window is granted; P1 needs temporary isolation |
| Development host | Linux KVM guest, 20 logical CPUs, 46 GiB RAM, one virtio NIC, software timestamps, namespaces, capture tools | controller, generator, capture and analysis; not an independent physical endpoint |
| Firmware upgrade archive | EdgeOS 3.0.1 archive, 73,891,840 bytes, SHA-256 `e3d3fe06…`; private, hash-verified | identity comparison for R0; not a recovery image by itself |
| Recovery images | official ER-e50 recovery images 2.0.6 and 1.10.10, hash-verified in the sibling recovery record | TFTP recovery path exists, but restoration has not been rehearsed on this unit |
| Recovery package | private, self-contained package prepared on the owner's Linux VM; TFTP transfer tested with BusyBox | reduces dependence on Internet access during a window; does not replace a rehearsal |
| H7-P shared lock | implemented and regression-tested; canonical host lock free at the observed instant | serialization mechanism exists; a free lock is not an observation-window grant |
| Bootloader | U-Boot 1.1.3 `e50_002_4c817`; TFTP recovery capability observed; console 57600 8N1 | recovery path is plausible; local power/console actions remain owner-dependent |

## 2. Candidate endpoints

| Candidate | What it is | Possible role | What must be confirmed |
|---|---|---|---|
| Development host | KVM guest with one virtio NIC | controller, generator, capture, analysis; one endpoint over an isolated bridge | isolated attachment; no production bridge or route change |
| Owner's existing Linux VM | 20 CPUs, ~50 GB RAM, virtio NIC, software timestamps | second endpoint or controller on an isolated segment | owner approval to attach an isolated virtual NIC; no production LAN dependency |
| Owner's Raspberry Pi 4 | 2 GB, ARM64, wired Ethernet, local console | independent physical endpoint or capture witness | owner confirmation that it may be borrowed for a maintenance window; it is currently assigned to printing |
| Capture tap / SPAN | not confirmed | independent packet capture | availability and configuration; not required for basic semantic validation |

The development host and the owner's Linux VM are sufficient for a first isolated run if the
owner approves the attachment. The Raspberry Pi 4 improves physical independence but is not
a precondition for R0, and its current production role must not be disturbed without
explicit owner arrangement.

## 3. Timestamping

Hardware timestamping is **not required** for R0 or for the basic P1 packet-semantic
validation. The validation uses sequence numbers, exact packet contents and capture
counts. Sub-microsecond timing, two-host one-way delay and PTP-class clock comparison are
out of scope; the available hosts have software timestamps only.

## 4. Temporary isolation and recovery

The production ER-X can become a specimen only in an owner maintenance window with
temporary physical isolation. That is not authorized now and is not performed in this
phase.

| Prerequisite | Status | Note |
|---|---|---|
| Owner maintenance window | **not scheduled** | household connectivity impact; owner decision |
| Local power access | **not established** | required for a failed-boot recovery |
| USB-TTL console, 57600 8N1 | **not established** | required for bootloader/TFTP recovery |
| Recovery laptop/TFTP host on the documented example subnet | **prepared, not staged** | portable package exists; must be copied to the recovery host |
| Configuration backup and hash | **available in the private record** | must be re-verified against the then-current configuration |
| Recovery images and 3.0.1 upgrade archive | **available and hash-verified** | recovery installs 2.0.6/1.10.10; 3.0.1 is applied afterwards |
| Tested rollback on this unit | **not performed** | a documented procedure is not a rehearsed restoration |
| Independent observer/management path | **not established** | required to verify production restoration |
| Shared-lock clearance | **not granted** | H7-P `check` must report free inside the authorized window |

**Verdict:** temporary isolation is **conditionally feasible** for a future window, but it
is not currently ready. P1 cannot start until the recovery prerequisites and the
observation-window grant are in place. R0 does not need isolation, a second host or a
recovery console; it is a short read-only login.

## 5. High-risk work boundary

High-risk instrumentation or hardware-state changes require an independently recoverable
and physically isolated platform. That includes:

- a lab kernel or module;
- raw FOE/table writes or parser-mode changes;
- register/ACL writes;
- any experiment that can leave the device unbootable or unreachable.

The production ER-X is not that platform. A lab-only build may be used on a recoverable
unit after a separate authorization; it must not be deployed to the production kernel.

## 6. Minimum unresolved equipment and recovery requirements

1. **Owner-granted observation interval** with sibling-project confirmations and the H7-P
   union lock.
2. **Isolated IPv6-only path** through the ER-X, with two endpoints and no production
   traffic.
3. **Second endpoint or capture witness** — the owner's Linux VM or Raspberry Pi 4,
   owner-confirmed; a third capture tap is preferred but not mandatory for basic semantic
   validation.
4. **Independent local recovery path** — local power, USB-TTL console and a staged TFTP
   host with the verified recovery images.
5. **Current configuration backup and hash**, re-verified in the window.
6. **Maintenance window and explicit R1 traffic / R3 table authorization**, plus R2 if
   temporary isolated addressing changes the configuration; the exact command and traffic
   envelope.
7. **A tested or explicitly accepted rollback posture** — the procedure is documented but
   not rehearsed on this unit; the owner must accept that residual risk or provide a
   recoverable unit.

No purchase is proposed. No dedicated ER-X is assumed. R0 requires none of items 2–4.

## 7. Owner decisions

1. Grant or decline the bounded R0 interval in
   `docs/phase5b/observation-window.md`.
2. Confirm whether the owner's Linux VM may be attached to an isolated segment for P1, and
   whether the Raspberry Pi 4 may be borrowed for a maintenance window.
3. Decide whether temporary isolation of the production ER-X is acceptable for P1, or
   whether P1 remains blocked until a recoverable unit exists.
4. Accept or require a rehearsal of the recovery procedure before any isolation.
5. Confirm the maintenance window, local power/console access and the recovery host.

Until these decisions are recorded, the correct state is blocked, not assumed.
