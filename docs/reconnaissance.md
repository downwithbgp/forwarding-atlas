# Phase I reconnaissance record

**Date:** 2026-12-06
**Status:** Record of the environment and naming checks performed before repository initialization.
No production device was contacted.

## 1. Workspace and version control

| Item | Observation |
|---|---|
| Workspace | `~/forwarding-atlas` (local workspace) |
| Initial state | Empty directory; not a Git repository |
| Git identity | `Vadim Petrov <vadim@vadimpetrov.com>` |
| Commit signing | SSH signing configured globally; initial commit verified with ED25519 key |
| Default branch | `main` |
| Existing local repositories | EdgeOS-related research repositories exist under the home directory; inspected read-only, not modified or copied |
| Existing `forwarding-atlas` artifacts | None found locally before initialization |

## 2. Proposed remote name

The proposed identity was `downwithbgp/forwarding-atlas`.

A read-only GitHub API probe on 2026-12-06 returned HTTP 200 for the repository. The repository is
public, has size 0, no commits and no refs. Its creation timestamp was 2026-12-06T14:02:19Z. The
probe did not create, modify or push anything.

**Consequence:** the name is not available as a new repository because it already exists. It is
empty, so there is no existing work to overwrite. The local repository was initialized without a
remote and no push was performed. The remote remains untouched pending owner review and the
publication gate.

## 3. Development host

| Item | Observation |
|---|---|
| Host label | `the development host` (owner-provided) |
| Operating system | Linux 6.8.0-149-generic, Ubuntu kernel, x86_64 |
| Virtualisation | KVM guest (hypervisor vendor KVM; VT-x exposed) |
| CPU | Intel Xeon E5-2630L v2, 20 logical CPUs |
| Memory | 46 GiB total, approximately 36 GiB available at inspection |
| Primary NIC | Virtio 1.0 network device (`enp1s0`) |
| Hardware timestamping | Not available; software transmit/receive/system-clock only; no PTP hardware clock |
| NIC offloads | RX checksumming on (fixed); TX checksumming off; TSO/GSO off; GRO on; VLAN offloads off |
| Attached Raspberry Pi | None found via USB, serial or PCI inspection |
| Attached serial consoles | None found (`/dev/ttyUSB*`, `/dev/ttyACM*` absent) |
| Other equipment | Not probed; network discovery of the production LAN would violate the Phase I boundary |
| Time synchronisation | NTP active; system clock synchronised at inspection |
| Privileges | Passwordless `sudo` available for local namespace tests |
| Network namespaces | Available; many stale namespaces from prior projects exist, so Forwarding Atlas tests use unique `fa-*` names and clean up |

## 4. Software inventory

| Tool | Version / status |
|---|---|
| Python | 3.12.3 |
| pytest | 9.0.3 |
| jsonschema | 4.10.3 |
| PyYAML | 6.0.1 (used for research-data validation, not required by the runtime package) |
| Ruff | Not installed at reconnaissance; installed as a development dependency |
| Rust | 1.97.1 |
| Cargo | 1.97.1 |
| Go | 1.25.6 |
| Node.js | 22.22.3 |
| Git | 2.43.0 |
| Docker | 29.9.0 |

## 5. Network and source access

Read-only access was verified to:

- Crossref API (`api.crossref.org`);
- OpenAlex API (`api.openalex.org`);
- RFC Editor (`rfc-editor.org`);
- raw GitHub content (`raw.githubusercontent.com`).

No production router or third-party network was contacted. No scanning, packet generation or
capture was performed.

## 6. Equipment availability

The request's equipment list includes "Raspberry Pi 4 systems" and "additional heterogeneous
computing resources, subject to inventory confirmation". The local inspection found no attached Pi.
The existence of other machines on the owner's network is plausible but was not verified, because
probing the production network is outside the Phase I boundary.

**Consequence:** the measurement plan treats the Pi 4 as *unconfirmed* and does not depend on it for
Phase I. A physical phase must complete an equipment inventory, including timestamping capabilities,
before committing to a topology.

## 7. Safety observations

- The production EdgeRouter X was not contacted.
- No login, query, packet generation, configuration change, firmware action or capture was
  performed.
- Existing network namespaces and interfaces were listed but not modified.
- The local repository contains no production addresses, credentials, captures or topology.
- The initial GitHub probe used the public API only; it did not authenticate or push.

## 8. Follow-up items

1. Confirm the equipment inventory, including Pi 4 availability and NIC timestamping, before Phase
   II planning.
2. Decide whether the empty remote will be used as the publication target after owner review.
3. Install the development toolchain (`ruff`, package) and run the full test suite.
4. Re-run the naming/remote check immediately before any publication action; remote state may
   change.
