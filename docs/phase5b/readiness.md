# Hardware readiness for R0 and P1

## Status

**Offline inventory; R0 read-only executed.** R0 ran on 2026-12-07 and established kernel,
firmware and HNAT hook-status correspondence. No P1 traffic has been sent, no FOE entry has
been read and no device has been isolated. This record distinguishes confirmed equipment
from candidate equipment and states the minimum recovery and topology prerequisites.

## 1. Confirmed equipment and artifacts

| Item | Evidence | Consequence |
|---|---|---|
| ER-X (ER-e50) | sole production unit; EdgeOS 3.0.1 build 5862409, kernel 4.14.54-UBNT; R0 identity matched | P1 needs temporary isolation and a new R1/R3 grant |
| Development host | Linux KVM guest, 20 logical CPUs, 46 GiB RAM, one virtio NIC, software timestamps, namespaces, capture tools | controller, generator, capture and analysis; not an independent physical endpoint |
| Firmware upgrade archive | EdgeOS 3.0.1 archive, 73,891,840 bytes, SHA-256 `e3d3fe06…`; private, hash-verified | identity comparison for R0; not a recovery image by itself |
| Recovery images | official ER-e50 recovery images 2.0.6 and 1.10.10, hash-verified in the sibling recovery record | TFTP recovery path exists, but restoration has not been rehearsed on this unit |
| Recovery package | private, self-contained package prepared on the owner's Linux VM; TFTP transfer tested with BusyBox | reduces dependence on Internet access during a window; does not replace a rehearsal |
| H7-P shared lock | implemented and regression-tested; host lock free after the R0 release | serialization mechanism exists; the R0 interval is closed, a new grant is required |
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

### Existing isolated path and smallest P1 change

No existing native IPv6 isolated experiment path was found. The H4/H5 lab VXLAN is an
overlay on the production underlay, not a native IPv6 path; the production VLAN is not
assumed sufficient for the shared PPE state.

If P1 cannot use an already-isolated path, the smallest change for owner approval is:

1. free two ER-X ports (for example, `eth2` and `eth3`; owner confirms which are
   non-critical);
2. temporarily remove them from the production switch/bridge and place them on a dedicated
   isolated L2 segment;
3. attach the owner's Raspberry Pi 4 to one port and the owner's Linux VM or development
   host to the other through a dedicated bridge;
4. assign only `2001:db8:fa01::/64` and `2001:db8:fa02::/64`, with no production default
   route;
5. keep IPv4 enabled on the router; the experiment sends no IPv4 traffic;
6. take a configuration backup and hash, define the exact rollback, and reverse the change
   at teardown.

This is an R2 configuration change plus physical connectivity. If two suitable ports or two
endpoints are unavailable, P1 is blocked; the missing item is the blocker.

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
| Shared-lock clearance | **R0 window used and released** | P1 needs a new owner grant and a fresh H7-P acquisition |

**Verdict:** temporary isolation is **conditionally feasible** for a future window, but P1
is blocked by the missing isolated topology (R2), the R3 get-all helper/node admission, a
new R1 window, and the recovery prerequisites. R0 is complete and needs none of these.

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

1. **New owner-granted P1 interval** with sibling-project confirmations and the H7-P union
   lock. The R0 interval is closed and cannot be reused.
2. **Isolated native IPv6 path** through the ER-X, with two endpoints and no production
   traffic; the exact smallest change is in section 2.
3. **R3 aggregate get-all admission** — the root-only read-only helper and temporary device
   node described in `foe-diagnostic.md`, in aggregate and controlled-match modes; without
   this, P1's O2–O5 are blocked.
4. **Second endpoint or capture witness** — the owner's Linux VM or Raspberry Pi 4,
   owner-confirmed; a third capture tap is preferred but not mandatory for basic semantic
   validation.
5. **Independent local recovery path** — local power, USB-TTL console and a staged TFTP
   host with the verified recovery images.
6. **Current configuration backup and hash**, re-verified in the window.
7. **Maintenance window and explicit R1 traffic / R3 table authorization**, plus R2 if
   temporary isolated addressing or switch configuration changes the configuration; the
   exact command and traffic envelope.
8. **A tested or explicitly accepted rollback posture** — the procedure is documented but
   not rehearsed on this unit; the owner must accept that residual risk or provide a
   recoverable unit.

No purchase is proposed. No dedicated ER-X is assumed. R0 required none of items 2–5; P1
requires all unresolved items.

## 7. Owner decisions

1. Authorize or decline the R3 aggregate get-all helper and temporary root-only device node.
2. Confirm the two free ER-X ports, the two endpoints and the exact isolated topology change,
   or provide an existing native IPv6 isolated path.
3. Accept the R2 configuration change, backup and rollback, and the recovery posture.
4. After R3 and topology are admitted, record the P1 R1 interval and traffic envelope.
5. Accept or require a rehearsal of the recovery procedure before any isolation.

Until these decisions are recorded, the correct state is blocked, not assumed.
