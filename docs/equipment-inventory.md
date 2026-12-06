# Equipment inventory

**Date:** 2026-12-06
**Method:** local, read-only inspection of the development host. **No production router was contacted.
No network discovery scan was run.** Nothing here is evidence about the ER-X.

This record answers one question: what can actually be measured with the equipment that is known to
exist? It deliberately does not assume hardware that might be available.

## 1. Confirmed available

### Development host

| Item | Observation | Consequence for measurement |
|---|---|---|
| Host | Linux 6.8.0-149-generic, x86_64 | — |
| Virtualisation | KVM guest (QEMU, `Standard PC (Q35 + ICH9, 2009)`) | Scheduler and hypervisor jitter are inside every measurement |
| CPU | Intel Xeon E5-2630L v2, 20 logical CPUs (10 cores × 2 threads) | Ample for low/medium-rate generation and capture |
| Memory | 46 GiB total, ~36 GiB available | Not a constraint at the planned rates |
| Primary NIC | `enp1s0`, `virtio_net` 1.0.0, PCI `0000:01:00.0` | Paravirtual device; no PHY, no hardware clock |
| Timestamping | `ethtool -T`: software-transmit, software-receive, software-system-clock. **No PTP hardware clock. No hardware TX/RX timestamp modes.** | Sub-microsecond timing claims are impossible on this host. Only software timestamp accuracy is measurable here. |
| NIC offloads | rx-checksumming on [fixed]; tx-checksumming off; TSO off; GSO off [requested on]; GRO on; LRO off [fixed] | GRO can coalesce packets and distort per-packet observations; must be recorded and, where relevant, disabled |
| Privileges | Passwordless `sudo` available (uid 1000) | Network-namespace experiments are feasible |
| Network namespaces | Supported; `user.max_user_namespaces = 361537`; 410 namespaces already exist in `/run/netns` | Names created by this project use a unique `fa-<random>` prefix and are removed on exit; foreign namespaces are never touched |
| veth creation | Verified: create, move into a namespace, delete | The off-device harness is buildable |
| `netem` qdisc | `sch_netem` module present for the running kernel | Delay, loss, reorder, duplicate and rate calibration are available |

### Network interfaces present

`lo`, `enp1s0`, `docker0`, several `br-*` bridges, several `veth*` and `vxlan*` devices belonging to
other local projects, `tailscale0`, `ip6tnl0`. **None of these is a measurement instrument**, and the
ones belonging to other projects are not used or reconfigured.

### Tooling

| Tool | Present | Role |
|---|---|---|
| `ip` (iproute2 6.1.0, libbpf 1.3.0) | yes | namespaces, links, addresses, routes, `tc` |
| `tc` | yes | calibration controls via `netem` |
| `ethtool` | yes | timestamp and offload capability inspection |
| `tcpdump` | yes | capture; used in the qualification as the capture-overhead control |
| `tshark` | yes | deeper capture analysis if needed |
| `iperf3` | yes | bulk load generation |
| `ping`, `ping6`, `tracepath` | yes | reachability and path checks |
| Python 3.12.3 | yes | generator, receiver and analysis |
| `scapy`, `dpkt`, `pcap`, `psutil`, `numpy` | **no** | not required; probes use the standard library `socket` + `struct` |

The absence of `scapy` is not a blocker: the harness needs sequence-numbered UDP datagrams and
monotonic timestamps, which the standard library provides without a dependency.

## 2. Not confirmed — do not assume

| Item | Status | Why it matters |
|---|---|---|
| Raspberry Pi 4 systems | **Not found attached** (no USB, serial or PCI evidence). Presence on the production LAN was **not** probed, because that would be a network discovery scan. | Would be a candidate endpoint or independent capture host; cannot be planned around until the owner confirms |
| Second physical host | Not confirmed | Needed for two-host one-way delay with independent clocking |
| Hardware-timestamping NIC | **Not available** on this host | Blocks any sub-microsecond claim |
| PTP-capable clock/network | Not available | Blocks two-host one-way delay without clock sync assumptions |
| Dedicated ER-X or isolated test unit | Not confirmed | Any R2 experiment is blocked without it |
| Console / independent management access | Not applicable here | Required before any configuration change on a real device |
| Physical capture tap / SPAN port | Not confirmed | Would allow observation without host involvement |

**Nothing above is assumed available.** The Phase II plan is written so that the measurement work
that does not need this equipment (namespace harness, calibration, analysis) proceeds now, and the
work that does need it is gated on owner confirmation.

## 3. What this host can and cannot measure

**Can, with calibration:**

- packet-level delivery, loss, duplication and reordering at low to medium rate;
- one-way delay and inter-arrival distribution *within one kernel* (all namespaces share one
  `CLOCK_MONOTONIC`);
- offered-load accuracy and achieved rate;
- capture overhead, by comparing a run with and without a live capture;
- calibrated effects from `netem`: delay, loss, reorder, duplicate, rate.

**Cannot:**

- measure hardware timestamp accuracy, PTP-class clock offset or PHY-level latency;
- measure two-host one-way delay without an independent clock;
- produce line-rate or high-accuracy throughput figures from a KVM guest on virtio;
- stand in for a physical switch fabric, ASIC, PPE or the ER-X under any circumstances.

## 4. Owner questions

Only information that cannot be established safely from local evidence. Each is phrased so a short
answer is enough.

1. **Raspberry Pi 4 units:** are any available and powered on, and how many may be dedicated to this
   project? If they exist, may I attach one directly by Ethernet to the development host (point-to-point,
   no LAN traffic) to read `ethtool -T` and calibrate it?
2. **Second host:** is a second machine available for two-host measurement, or should all planning
   assume a single host with loopback-class timing?
3. **Timestamping NIC:** is any PCIe NIC with hardware timestamping available to install in this host?
   If not, should every timing claim be scoped to software timestamps permanently?
4. **Physical isolation for the ER-X:** which of the following is acceptable for a future authorized
   experiment — a dedicated second ER-X, temporary isolation of the production unit, or no physical
   experiment at all? A separate VLAN alone does not isolate shared hardware resources, so it is not
   offered as sufficient.
5. **Maintenance window:** if the production unit were ever used, what window and rollback conditions
   would be acceptable, and who else depends on it?
6. **Console access:** is there an independent management path (console cable, out-of-band) that does
   not traverse the device under test?

Questions 1–3 unblock measurement quality; 4–6 unblock the physical experiment itself. None of them
blocks the work that is currently authorized.
