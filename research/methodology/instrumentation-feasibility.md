# Instrumentation feasibility assessment

**Status:** Phase I assessment. No physical experiment has been executed. This document evaluates
what the available equipment can and cannot measure; it is not a claim that any tool has been
calibrated on the target.

## 1. Question

Can the available instrumentation distinguish candidate forwarding paths and state transitions on
the MT7621/ER-X with enough resolution and control to support the research questions?

The answer is conditional. Low-rate, header-level, state-transition experiments are feasible with
commodity Linux tooling. High-rate, sub-microsecond, line-rate claims are not feasible on the development host
without additional verified hardware and calibration.

## 2. Available measurement environment

| Component | Observed | Implication |
|---|---|---|
| Host | the development host, KVM guest, 20 vCPU, 46 GiB RAM | Host scheduling and hypervisor noise are part of every measurement |
| NIC | Virtio 1.0 (`enp1s0`) | No hardware timestamping; no PTP hardware clock; offload capabilities limited |
| Timestamping | `ethtool -T`: software transmit/receive/system clock only | No sub-microsecond hardware timestamp claim |
| NIC offloads | RX checksum on (fixed), TX checksum off, TSO/GSO off, GRO on, VLAN offloads off | Offload state must be recorded; GRO can distort packet observations |
| Time sync | NTP active, system clock synchronised | Coarse (millisecond-class) synchronisation, not PTP-class |
| Raspberry Pi 4 | Not found attached; presence on the LAN not probed | Cannot be assumed as a timestamping endpoint |
| Privileges | Passwordless sudo; network namespaces available | Isolated namespace tests are feasible |
| Network namespaces | Many stale namespaces exist | Use unique `fa-*` names and clean up; do not touch foreign namespaces |

## 3. Tool assessment

### 3.1 AF_PACKET

| Attribute | Assessment |
|---|---|
| What it is | Linux raw packet socket interface; can send/receive at L2. |
| Strengths | Widely available; direct control of Ethernet/IPv6 headers; works in namespaces; good for low/medium-rate crafted stimuli. |
| Weaknesses | Per-packet syscall/copy overhead; not a high-rate generator; software timestamps; user-space scheduling jitter. |
| Role | Control-plane-free packet crafting and capture for header-feature experiments. |
| Verdict | **Feasible for low-rate Track A stimuli; not a precision timing instrument by itself.** |

### 3.2 PACKET_MMAP

| Attribute | Assessment |
|---|---|
| What it is | Memory-mapped AF_PACKET ring for TX/RX. |
| Strengths | Lower overhead than per-packet AF_PACKET; good capture throughput; reduces copy/syscall cost. |
| Weaknesses | Still host-bound; ring sizing and poll latency matter; software timestamps; not a hardware timestamp source. |
| Role | Capture and medium-rate injection; loss measurement via ring counters. |
| Verdict | **Feasible; a sensible default for capture after calibration.** |

### 3.3 AF_XDP

| Attribute | Assessment |
|---|---|
| What it is | High-performance XDP socket path with UMEM rings. |
| Strengths | High packet rate; low overhead; can use zero-copy on supported drivers. |
| Weaknesses | Driver/kernel support required; zero-copy not universal; virtio support must be verified; more complex than AF_PACKET; timestamping still depends on NIC/clock. |
| Role | High-rate load/capture if the NIC/driver supports it; not a Phase I dependency. |
| Verdict | **Promising but unverified on the development host; do not assume zero-copy or hardware timestamps.** |

### 3.4 Linux pktgen

| Attribute | Assessment |
|---|---|
| What it is | In-kernel packet generator. |
| Strengths | High packet rate; low user-space overhead; useful for load/saturation curves. |
| Weaknesses | Limited arbitrary header crafting (especially IPv6 extension-header chains); not ideal for feature matrices; timestamps/feedback are coarse. |
| Role | Throughput/latency load generation after a bypass calibration. |
| Verdict | **Feasible for load, not for fine-grained packet-feature inference.** |

### 3.5 Scapy

| Attribute | Assessment |
|---|---|
| What it is | Python packet crafting/manipulation library. |
| Strengths | Excellent for arbitrary IPv6/SRv6/VXLAN/extension-header construction; readable experiment definitions; good for low-rate control and protocol variants. |
| Weaknesses | Slow relative to line rate; Python scheduling; not a precision timestamp source. |
| Role | Low-rate crafted stimuli and protocol-variant generation. |
| Verdict | **Feasible for packet-structure experiments; not a line-rate generator.** |

### 3.6 libpcap

| Attribute | Assessment |
|---|---|
| What it is | Portable capture library. |
| Strengths | Ubiquitous; good filtering and file formats; works with AF_PACKET. |
| Weaknesses | Software timestamps; capture loss under load; not a hardware timestamp source. |
| Role | Convenience capture and evidence retention, with loss accounting. |
| Verdict | **Feasible for capture; not sufficient for timing claims without calibration.** |

### 3.7 Socket timestamping

| Attribute | Assessment |
|---|---|
| What it is | `SO_TIMESTAMPING` / `SO_TIMESTAMPNS` / hardware timestamp requests. |
| Strengths | Kernel and NIC timestamping where supported; can provide hardware timestamps at the MAC/PHY. |
| Weaknesses | Hardware support required; the development host's virtio NIC has software only; clock domain and PTP setup matter. |
| Role | Primary timestamp source **if** a verified hardware-timestamping NIC is available. |
| Verdict | **Not feasible for hardware timestamps on the development host; feasible for software timestamps with stated uncertainty.** |

### 3.8 Raspberry Pi 4 Ethernet

| Attribute | Assessment |
|---|---|
| What it is | Native Gigabit Ethernet on Pi 4 Model B (not a USB-Ethernet bridge as on earlier models). |
| Strengths | Commodity 1 GbE endpoint; useful as a second host; potentially lower jitter than a VM. |
| Weaknesses | Hardware timestamping depends on the PHY/driver/device-tree; not assumed; CPU and USB/PCIe contention can affect timing; one port. |
| Role | Candidate endpoint for Phase II, **after** `ethtool -T` and a calibration run. |
| Verdict | **Unconfirmed as a precision timestamping endpoint; verify before relying on it.** |

### 3.9 PTP and independent clock synchronization

| Attribute | Assessment |
|---|---|
| What it is | IEEE 1588 PTP with hardware or software timestamping; independent clock domain. |
| Strengths | Sub-microsecond synchronization possible with hardware timestamping and a PTP-capable network. |
| Weaknesses | Requires PTP-capable NICs/switches and configuration; the development host has no PTP hardware clock; the ER-X is not a PTP grandmaster in this plan. |
| Role | Future two-host one-way delay measurement; not a Phase I dependency. |
| Verdict | **Not feasible on the development host as configured; a Phase II equipment requirement if sub-microsecond claims are needed.** |

## 4. Measurement layers and recommended architecture

```text
Layer 5  Experiment orchestration, run manifests, evidence store   Python
Layer 4  Clock and timestamp calibration                            NTP now; PTP later
Layer 3  Capture and loss accounting                                PACKET_MMAP / AF_XDP / pcap
Layer 2  Load generation                                            pktgen / AF_XDP
Layer 1  Crafted packet features                                    AF_PACKET / Scapy
Layer 0  Isolated topology                                          netns / isolated VLAN / lab DUT
```

The layers are deliberately separate. A tool that is good at crafting is not automatically good at
timing. A tool that is good at load is not automatically good at feature control.

## 5. Feasibility by research question

| Question | Feasible with Phase I environment? | What is missing |
|---|---|---|
| Q1: distinguish switch/accelerated/software | Partially | Calibrated bypass, port-pair controls, Track B counters, safe physical access |
| Q2: eligibility predicates | Yes for low-rate header features | A safe DUT/topology and an automated stimulus harness |
| Q3: flow establishment/expiry | Partially | Stable clock, long-duration runs, control-plane isolation |
| Q4: capacity/hashing | Partially | High-flow-count endpoints; candidate hash sets; Track B counters |
| Q5: protocol semantics vs limits | Yes for crafted packets | A protocol validator and safe DUT access |
| Q6: configuration transitions | No (Phase I) | Isolated device, independent management, rollback, high-risk authorization |
| Q7: unidentifiability | Yes as analysis | A formal observation model and uncertainty budget |
| Q8: generalisation | Not yet | A second platform and a portable adapter layer |
| Measurement validity | Partially | Hardware timestamps or a same-host differential design; calibration |
| Reproducibility | Yes | Run manifests, pinned environments, deterministic seeds |

## 6. What must be true before a timing claim

1. The timestamp source and resolution are recorded.
2. Clock offset/drift is measured or cancelled by a same-host design.
3. The generator and receiver can sustain the offered rate; the bypass baseline is measured.
4. Capture loss is measured and below the stated threshold.
5. NIC offload and interrupt-coalescing settings are recorded and, where possible, controlled.
6. Host scheduling jitter is measured under the actual experiment load.
7. Serialization is computed from frame size and link rate and subtracted where relevant.
8. The effect is larger than the combined uncertainty, or it is reported as unresolved.
9. The positive and negative controls pass.
10. The raw observations and manifest are retained.

If any of these is missing, the result is labelled **exploratory** or **unresolved**, not
"measured".

## 7. Tool-selection rationale

The selection is based on fitness for the research question, not familiarity:

- **AF_PACKET/Scapy** are selected for crafted header features because arbitrary IPv6 extension
  headers, SRv6 and VXLAN are easy to express and review.
- **PACKET_MMAP/AF_XDP** are selected for capture/load because per-packet AF_PACKET is too costly at
  high rates; AF_XDP is held as a conditional upgrade, not a dependency.
- **pktgen** is selected for load because it is in-kernel and can saturate a link, but not for
  feature matrices because its crafting is limited.
- **libpcap** is retained for portable capture and evidence, not as a precision timer.
- **Hardware timestamping/PTP** are deferred until a verified NIC/clock is available. The development host cannot
  provide them.

## 8. Unresolved instrumentation questions

- Does a Raspberry Pi 4 in the owner's inventory support hardware timestamping with the available
  kernel/PHY? (Unknown; verify with `ethtool -T`.)
- Does the ER-X expose any Track B counters relevant to PPE/flow state? (Unknown; would require an
  authorized read-only inventory.)
- Can AF_XDP zero-copy work on the available virtio NIC? (Unverified; likely limited.)
- What is the actual host scheduling jitter under the planned load? (Must be measured.)
- Is a second hardware-timestamping NIC available? (Not confirmed.)

These are equipment/inventory questions, not assumptions. They are recorded in
[`../limitations/limitations.md`](../limitations/limitations.md) and the platform open questions.
