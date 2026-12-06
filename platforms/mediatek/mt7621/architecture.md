# MediaTek MT7621 architectural inventory

**Platform:** MediaTek MT7621A/N
**Specimen:** Ubiquiti EdgeRouter X (ER-X), EdgeOS 3.0.1
**Status:** Phase I, source-derived inventory. **No physical experiment has been performed on the
specimen.** Every assertion is labelled; the diagram in [`diagram.md`](diagram.md) shows the
uncertainty boundaries.

---

## 1. Why this inventory exists

The research question is about *forwarding behaviour*, not about drawing a datasheet. The inventory
has three jobs:

1. identify the distinct hardware/software layers that could produce an observed packet outcome;
2. list candidate mechanisms that generate falsifiable hypotheses;
3. mark what is unknown so the methodology does not smuggle source-derived assumptions into
   black-box evidence.

The most important discipline in this document is negative: **do not conflate the embedded switch,
the Ethernet MACs, the Frame Engine (FE), the Packet Processing Engine (PPE), the Linux driver and
the EdgeOS userspace.** A packet that looks "fast" may have been switched in the embedded switch,
routed by the PPE, or forwarded by the CPU. External observation alone does not identify which.

## 2. Evidence labels

| Label | Meaning in this document |
|---|---|
| **Documented** | Stated in a primary public document (vendor product page, standard, kernel documentation). |
| **Source-derived** | Inferred from public source code, device tree or patches, with a pinned version. Not observed on the specimen. |
| **Experimentally supported** | Observed on the specimen under a controlled experiment. **None in Phase I.** |
| **Hypothesised** | A falsifiable conjecture with no decisive evidence yet. |
| **Contradicted** | A public source conflicts with the claim, or the claim is false for the pinned source. |
| **Unknown** | Not established; a named experiment or source is required. |

The source pins are listed in [`sources.md`](sources.md). The main pins are
Linux `v6.12` (`06090c9b622a7e1f797e775db4c035e0d779b76e`), Linux stable `v4.14.54`
(`7c0df4bf469a295372466409ac1aaf95f2ba8bfa`) and OpenWrt `v23.05.5`
(`6ed7fa1939443542f729f531bd6b7729e12bcc10`).

## 3. Specimen identity and board-level facts

| Assertion | Label | Source / note |
|---|---|---|
| The specimen is a Ubiquiti EdgeRouter X (ER-X), an MT7621-based router. | **Owner-reported** | Initial brief and owner inventory. Hardware family also documented by Ubiquiti. |
| The specimen runs EdgeOS 3.0.1. | **Owner-reported** | Initial brief. No login or query was performed in Phase I. |
| The ER-X has five 10/100/1000 RJ45 ports: three LAN ports, one PoE-in port and one PoE-passthrough port. | **Documented** | Ubiquiti ER-X product page. |
| The ER-X has 256 MB DDR3 RAM and 256 MB NAND code storage. | **Documented** | Ubiquiti ER-X product page. |
| The ER-X uses a dual-core 880 MHz MIPS 1004Kc processor. | **Documented** | Ubiquiti ER-X product page; MediaTek MT7621 product page. |
| Maximum power consumption is 5 W; power is 12 V DC or 24 V passive PoE. | **Documented** | Ubiquiti ER-X product page. |
| The MT7621A variant embeds a 5-port GbE switch; the MT7621N variant does not. | **Documented** | MediaTek MT7621A/N product page. |
| The MT7621 product page prose says "5-port Gigabit Ethernet switch", while its specification table says "5 port Fast Ethernet Switch + RGMII". | **Contradicted (wording)** | The two statements conflict. The ER-X product page documents 5×10/100/1000 ports, so the GbE reading is the defensible one for this board. The table wording is treated as a vendor documentation defect, not as evidence of Fast Ethernet. |
| The MT7621 product page advertises a hardware "Network Accelerator" for 2 Gbps IPv4/IPv6 routing, NAT and NAPT+HQoS. | **Documented** | MediaTek MT7621 product page. The marketing term is not a block diagram. |
| The exact MT7621 silicon revision, package variant and board revision of the specimen are not recorded. | **Unknown** | Would require a read-only identity query during an authorized physical phase. |

## 4. CPU complex and execution resources

| Assertion | Label | Source / note |
|---|---|---|
| The CPU is a 32-bit MIPS 1004Kc, dual-core, at 880 MHz. | **Documented** | MediaTek product page specification table; Ubiquiti product page. |
| The 1004Kc family supports hardware multithreading, but the MT7621's exact thread/cache configuration is not established here. | **Unknown** | Do not convert a family feature into a board fact without a source. |
| The CPU runs the Linux kernel, drivers and EdgeOS userspace. | **Source-derived / owner-reported** | Standard for EdgeOS; the exact kernel is vendor-specific. The owner reports EdgeOS 3.0.1; Phase I does not query the device. |
| The CPU forwarding path is a candidate "software path" in the behavioural model. | **Hypothesised** | "Software path" is a model label, not a proven hardware state. |
| CPU frequency scaling, core affinity, interrupt distribution and CPU contention can affect timing observations. | **Hypothesised** | Standard Linux behaviour; the specimen configuration is unknown. |

## 5. Memory, storage and boot layout

| Assertion | Label | Source / note |
|---|---|---|
| The ER-X has 256 MB DDR3 and 256 MB NAND. | **Documented** | Ubiquiti product page. |
| OpenWrt's ER-X device tree defines NAND partitions named `u-boot`, `u-boot-env`, `factory`, `kernel1`, `kernel2` and `ubi`. | **Source-derived** | OpenWrt `v23.05.5` `mt7621_ubnt_edgerouter-x.dtsi`. |
| OpenWrt disables the 2 MB SPI flash node because the SoC shares SPI and NAND pins and the driver does not handle the sharing well. | **Source-derived** | Same DTSI, comment and `status = "disabled"`. This is OpenWrt-specific; EdgeOS may handle the hardware differently. |
| EdgeOS's exact partition layout, bootloader configuration and kernel command line are not verified. | **Unknown** | Would require an authorized read-only inspection. |

## 6. Ethernet MACs and PHY topology

| Assertion | Label | Source / note |
|---|---|---|
| The MT7621 Ethernet controller is at MMIO `0x1e100000`, compatible with `mediatek,mt7621-eth`, with clocks `fe` and `ethif`, resets `fe` and `eth`, and a shared GIC interrupt 3. | **Source-derived** | OpenWrt `mt7621.dtsi`; Linux v4.14.54 driver binding. |
| The SoC exposes two GMACs, `gmac0` and `gmac1`. | **Source-derived** | OpenWrt `mt7621.dtsi`. |
| `gmac0` is a fixed-link 1000 Mbps full-duplex conduit to the embedded switch's CPU port (switch port 6). | **Source-derived** | `mt7621.dtsi`: `port@6 { ethernet = <&gmac0>; phy-mode = "rgmii"; fixed-link { speed = <1000>; ... } }`. |
| On the ER-X, `gmac1` is enabled as `eth0` with a PHY at MDIO address 0, and switch port 0 is disabled. | **Source-derived** | OpenWrt ER-X DTS and DTSI. |
| The resulting ER-X topology is: `eth0` via `gmac1` direct; `eth1`–`eth4` via embedded switch ports 1–4; switch CPU port 6 via `gmac0`. | **Source-derived** | Combination of the ER-X DTS/DTSI and `mt7621.dtsi`. This is an OpenWrt device-tree model, not a measurement of the specimen. |
| The switch's internal PHY arrangement, PHY firmware and exact MDIO topology for all five ports are not established. | **Unknown** | Would require board documentation or authorized inspection. |
| The EdgeOS 3.0.1 device tree may differ from OpenWrt's, even if the hardware wiring is the same. | **Unknown** | Vendor DTS is not public in this repository. The topology is a source-derived hypothesis for the specimen. |

**Consequence for experiments.** The ER-X is not a symmetric five-port switch. Traffic between
`eth1` and `eth2` can potentially be switched by the embedded switch without traversing the SoC
Ethernet MACs. Traffic between `eth0` and `eth1` must traverse `gmac1`, the SoC interconnect and
`gmac0` (or a routing/PPE path). This gives a natural differential control for distinguishing switch
fabric behaviour from SoC forwarding behaviour: compare matched stimuli on `eth1↔eth2` versus
`eth0↔eth1`. This is a **hypothesis for Phase II**, not a result.

## 7. Embedded switch fabric

| Assertion | Label | Source / note |
|---|---|---|
| The MT7621A embeds a 5-port GbE switch. | **Documented** | MediaTek product page. |
| OpenWrt models the switch as a DSA switch with compatible `mediatek,mt7621`, `mediatek,mcm`, at MDIO address `0x1f`, with internal interrupt controller. | **Source-derived** | `mt7621.dtsi` `switch0` node. |
| In the ER-X DTS, switch ports 1–4 are enabled as `eth1`–`eth4`; port 0 is disabled; port 6 is the CPU/conduit port to `gmac0`. | **Source-derived** | ER-X DTS/DTSI and `mt7621.dtsi`. |
| The switch can forward L2 frames among its external ports without CPU involvement. | **Source-derived expectation** | This is the function of a hardware switch and the DSA model. It is not measured on the specimen. |
| The switch's MAC address table size, VLAN table size, aging policy, MTU handling and storm-control behaviour are not established. | **Unknown** | Would require datasheet or authorized experiments. |
| The switch may implement VLAN, QoS, mirroring and MTU checks independently of the PPE. | **Hypothesised** | Common switch features; exact MT7621 support and EdgeOS configuration are unknown. |
| The switch and PPE are distinct blocks; a frame switched between `eth1` and `eth2` is not evidence of PPE routing. | **Source-derived / conceptual** | The DSA topology separates the switch fabric from the SoC Ethernet/PPE path. The exact boundary is a model, not a measurement. |

## 8. Frame Engine, DMA and descriptor path

| Assertion | Label | Source / note |
|---|---|---|
| The Linux driver calls the Ethernet DMA/queue block the Frame Engine (FE); the device tree clocks are named `fe` and `ethif`. | **Source-derived** | `mt7621.dtsi`; Linux v4.14.54 driver. |
| The driver uses TX and RX DMA rings with `struct mtk_tx_dma` / `struct mtk_rx_dma` descriptors, a QDMA engine, multiple RX rings, and hardware LRO on supported configurations. | **Source-derived** | Linux v4.14.54 `mtk_eth_soc.c`; v6.12 driver. |
| The Ethernet subsystem has a separate PPE reset bit (`RSTCTRL_PPE`). | **Source-derived** | Linux v4.14.54 `mtk_eth_soc.h` and reset path. This supports the PPE being a distinct reset domain inside the Ethernet subsystem. |
| The exact descriptor formats, ring counts, queue mapping and interrupt coalescing used by EdgeOS 3.0.1 are not verified. | **Unknown** | Vendor kernel configuration and patches are not public in this repository. |
| Hardware LRO is not the same thing as flow offload; LRO aggregates receive packets, while the PPE can bypass the CPU for eligible flows. | **Source-derived / conceptual** | Conflating the two would produce false path inferences. |

## 9. Packet Processing Engine (PPE) and flow offload

### 9.1 Terminology

| Term | Working meaning | Label |
|---|---|---|
| **PPE** | MediaTek Packet Processing Engine, the hardware block addressed by the mainline `mtk_ppe` driver. | **Source-derived** |
| **FOE** | The driver's flow-offload entry/table terminology (`struct mtk_foe_entry`, `MTK_FOE_STATE_*`). The expansion is not consistently defined in public sources; this document treats FOE as a driver-level table/entry concept, not a proven silicon block name. | **Source-derived** |
| **Network Accelerator** | MediaTek marketing term for hardware assistance for routing/NAT/QoS. It is broader than, and not identical to, the PPE/FOE terminology. | **Documented** (vendor page) |
| **Flow Offload Engine** | A generic phrase sometimes used for hardware flow offload. It is not a single consistently defined MT7621 block name. Use "PPE flow offload" when referring to the driver's mechanism. | **Hypothesised / terminology caution** |

### 9.2 Mainline driver architecture

The following assertions are **source-derived from Linux v6.12**, not from EdgeOS 3.0.1. They are
candidate mechanisms and hypothesis generators.

| Assertion | Label | Source / note |
|---|---|---|
| The mainline driver has `mtk_ppe.c`, `mtk_ppe.h` and `mtk_ppe_offload.c`, and a `struct mtk_ppe` with a FOE table, MIB table and software bookkeeping. | **Source-derived** | Linux v6.12. |
| The driver defines `MTK_PPE_ENTRIES = 1024 << 4 = 16,384` and `MTK_PPE_HASH_MASK = 16,383`. | **Source-derived** | `mtk_ppe.h`. Do not assume the MT7621/EdgeOS table has this size. |
| The driver programs a table-size field, hash mode, age settings and bind-rate settings in `mtk_ppe_start`. | **Source-derived** | `mtk_ppe.c`. |
| FOE packet types include IPv4 HNAPT, IPv4 route, bridge, IPv4 DS-Lite, IPv6 route 3-tuple, IPv6 route 5-tuple and IPv6 6RD. | **Source-derived** | `mtk_ppe.h` `MTK_PPE_PKT_TYPE_*`. |
| The IPv6 offload model has both 3-tuple and 5-tuple route forms. | **Source-derived** | Same. This is directly relevant to Q2/Q3. |
| The driver computes a hash over FOE entry fields; the hash is SoC-version-dependent and uses a `hash_offset`. | **Source-derived** | `mtk_ppe_hash_entry`. The exact MT7621 hash function is **unknown**. |
| FOE states include INVALID, UNBIND, BIND and FIN. | **Source-derived** | `MTK_FOE_STATE_*`. |
| The driver commits entries with a timestamp, checks idle time from the timestamp field, and clears entries when the hardware state is no longer `BIND`. | **Source-derived** | `mtk_foe_entry_commit`, `mtk_foe_entry_idle_time`, `__mtk_ppe_check_skb`. |
| The driver programs age/rate parameters including `UNBIND_AGE_MIN_PACKETS=1000`, `UNBIND_AGE_DELTA=3`, `BIND_AGE0_DELTA_UDP=12`, `BIND_AGE0_DELTA_NON_L4=1`, `BIND_AGE1_DELTA_TCP_FIN=1`, `BIND_AGE1_DELTA_TCP=7`, `BIND_RATE_BIND=30`, `BIND_RATE_PREBIND=1`. | **Source-derived** | `mtk_ppe_start`. The units and the MT7621/EdgeOS applicability are **unknown**. |
| The driver has explicit CPU-reason codes including `NO_FLOW`, `UN_HIT`, `HIT_UNBIND`, `HIT_UNBIND_RATE_REACHED`, `OPTION_HEADER`, `IPV4_FRAG`, `EXCEED_MTU`, `PPE_BYPASS`, `TCP_FIN_SYN_RST`, `HIT_BIND_TCP_FIN`, `HIT_TTL_1`, `HIT_BIND_VLAN_VIOLATION`, `KEEPALIVE_*`, `MULTICAST_TO_CPU` and `PACKET_SAMPLING`. | **Source-derived** | `mtk_ppe.h`. These are candidate reasons for a packet to reach the CPU; they are not externally visible labels. |
| The CPU-reason list is a strong source of candidate eligibility/exception hypotheses: extension headers, fragmentation, MTU, TCP FIN/SYN/RST, TTL=1, VLAN violation, no flow, unbind rate, and sampling. | **Hypothesised** | The categories are source-derived; their external signatures on the specimen are unknown. |
| The mainline offload control path is `tc` flower / `flow_cls_offload`, with DSA port and output-device handling. | **Source-derived** | `mtk_ppe_offload.c`; `switchdev.rst`; `nf_flowtable.rst`. |
| The mainline driver maintains an `rhashtable` of L2 flows and a software `flow_table` keyed by cookie. | **Source-derived** | `mtk_ppe.c`, `mtk_ppe_offload.c`. |
| The driver exposes debugfs/accounting interfaces for PPE entries. | **Source-derived** | `mtk_ppe_debugfs_init`, MIB/accounting code. |

### 9.3 The EdgeOS 3.0.1 gap

| Assertion | Label | Source / note |
|---|---|---|
| The upstream Linux `v4.14.54` tree fetched for this inventory does **not** contain `drivers/net/ethernet/mediatek/mtk_ppe.c`. | **Contradicted** | The claim "the v6.12 PPE driver is the v4.14.54 driver" is false. The v4.14.54 tree has the Ethernet/FE driver but not the modern mainline PPE offload driver. |
| EdgeOS 3.0.1 runs a vendor kernel that may include out-of-tree or backported PPE/HNAT code. | **Unknown** | Vendor kernel source/patches are not verified in this repository. The owner reports kernel 4.14.54-UBNT from prior work; this is not independently re-verified in Phase I. |
| The mainline v6.12 PPE behaviour is **not** evidence of EdgeOS 3.0.1 behaviour. | **Methodological commitment** | It is a source-derived candidate, not an observation. |
| The exact EdgeOS hardware-offload configuration interface and default state are not verified. | **Unknown** | Ubiquiti's public help page was not retrievable during Phase I; no device query was performed. |

## 10. Switch-to-CPU and forwarding paths

The following paths are a conceptual model. They are not mutually exclusive observations; a given
packet may traverse more than one depending on the configuration and state.

| Path | Description | Evidence | What could distinguish it externally |
|---|---|---|---|
| **P1 — L2 switch** | Frame enters a switch port and leaves another switch port via the embedded switch. | **Source-derived expectation** from DSA topology. | Port-pair comparison (`eth1↔eth2`), absence of SoC MAC counters, no routing/PPE state. |
| **P2 — Switch CPU port to FE** | Frame enters the switch, is sent to the CPU port, traverses `gmac0`, FE DMA and the Linux stack. | **Source-derived expectation** from DSA. | CPU utilisation, interrupt activity, `gmac0` counters, latency. |
| **P3 — Direct GMAC** | Frame enters/leaves `eth0` via `gmac1`, FE DMA and the Linux stack. | **Source-derived** from ER-X DTS. | `eth0` counters, port-pair comparison, CPU activity. |
| **P4 — PPE offload** | Eligible flow is installed in the PPE/FOE table and subsequent packets bypass the CPU. | **Source-derived candidate** from mainline PPE; target applicability **unknown**. | First-packet effect, flow-table capacity/expiry, CPU utilisation drop, latency change, configuration flush. |
| **P5 — Software routing/bridging** | Packet is processed by the Linux network stack (FIB, netfilter, bridge) on the CPU. | **Source-derived / owner-reported** for EdgeOS. | CPU load, latency, counters, absence of PPE state. |
| **P6 — Hardware LRO / checksum / VLAN offload** | Receive aggregation or header offload changes timing/packet shape without changing the forwarding path. | **Source-derived** from v4.14 driver; target config unknown. | Packet aggregation, checksum state, frame sizes; controlled by ethtool where supported. |

**Critical caution.** P1 (switch) and P4 (PPE) are different hardware mechanisms. A low-latency
`eth1↔eth2` flow may be P1, not P4. An `eth0↔eth1` flow may be P2/P3/P4/P5. A path classification
that labels both "hardware" is too coarse for the research question.

## 11. Hardware acceleration control interfaces

| Interface | What it controls | Evidence | Target status |
|---|---|---|---|
| Linux `tc` flower / `flow_cls_offload` | Installs flow rules in the PPE via `mtk_ppe_offload.c` | **Source-derived** (mainline v6.12) | EdgeOS 3.0.1 support **unknown**. |
| Linux `switchdev` / DSA | Switch port and bridge offload model | **Documented** (kernel docs) / **Source-derived** (DTS) | EdgeOS 3.0.1 support **unknown**. |
| `ethtool -K` | LRO, checksum, VLAN and other NIC features | **Source-derived** from driver features | EdgeOS 3.0.1 support **unknown**. |
| `debugfs` PPE entries/accounting | Inspection of driver bookkeeping | **Source-derived** (mainline) | EdgeOS 3.0.1 support **unknown**. |
| EdgeOS configuration CLI | Vendor-level offload enable/disable and interface settings | **Owner-reported / Unknown** | Exact syntax, defaults and persistence are not verified in Phase I. |
| U-Boot / firmware | Boot and board initialization | **Source-derived** from OpenWrt DTS | EdgeOS-specific boot flow **unknown**. |

**Do not** infer the EdgeOS control interface from the mainline driver. A mainline `tc` path may not
exist, may be disabled, or may be replaced by a vendor HNAT interface in EdgeOS 3.0.1.

## 12. Firmware and driver responsibilities

| Responsibility | Mainline Linux | EdgeOS 3.0.1 |
|---|---|---|
| Ethernet MAC/FE initialization | Linux `mtk_eth_soc` driver | Vendor kernel driver; **unknown** divergence |
| DMA ring and queue setup | Linux driver | Vendor kernel; **unknown** |
| MDIO/PHY management | Linux driver / PHY subsystem | Vendor kernel; **unknown** |
| Embedded switch configuration | DSA `mt7530`-family driver | Vendor switch driver; **unknown** |
| PPE/FOE programming | Mainline `mtk_ppe` (v6.12) | Vendor HNAT/PPE code; **unknown** |
| Offload policy and eligibility | Linux `tc`/netfilter/flow offload | EdgeOS configuration engine; **unknown** |
| Counters/telemetry | Linux netdev, ethtool, debugfs | Vendor CLI/SNMP; **unknown** |
| Boot/firmware | U-Boot + Linux | U-Boot + vendor Linux; **unknown** |

No public evidence was found in the mainline source for a separately loaded PPE firmware image; the
mainline driver programs registers and DMA memory directly. This is **source-derived** for
mainline, **unknown** for EdgeOS.

## 13. What is not claimed

- No claim that the specimen uses the mainline v6.12 PPE driver.
- No claim that the FOE table has 16,384 entries on the MT7621 or in EdgeOS.
- No claim that the age/rate parameters correspond to seconds or to a particular timeout.
- No claim that the embedded switch is an external MT7530; the OpenWrt compatible string is
  `mediatek,mt7621`.
- No claim that a low-latency path is the PPE; it may be the embedded switch, a direct MAC, or a
  software path with a warm cache.
- No claim that the EdgeOS configuration interface is `tc`, `ethtool` or `switchdev`.
- No claim that the OpenWrt device tree matches the EdgeOS device tree exactly.
- No measurement of any of the above on the specimen.

## 14. Implications for the experimental methodology

### Candidate observables

- Port-to-port path and whether the embedded switch can explain the observation.
- First-packet versus subsequent-packet latency/path.
- Flow-table capacity, occupancy and eviction effects.
- Idle expiry and post-idle re-establishment.
- Extension-header, fragmentation, MTU, TCP-flag and VLAN behaviour.
- Configuration-transition effects (offload enable/disable, route/neighbour/firewall).
- CPU utilisation/interrupts (Track B) as a corroborating signal.

### Candidate confounders

- Embedded switch L2 forwarding (P1) versus SoC forwarding (P2–P5).
- Hardware LRO, checksum offload, VLAN offload and interrupt coalescing.
- CPU frequency scaling, scheduling, softirq load and host measurement jitter.
- Control traffic (ARP/ND, DHCPv6, routing protocols) creating or refreshing state.
- Link power saving, PHY autonegotiation and cable/port differences.
- Measurement-host limitations (the development host is a VM with software timestamping).

### Candidate controls

- Matched `eth1↔eth2` (switch-only candidate) versus `eth0↔eth1` (SoC-traversing candidate).
- Known L2 versus routed L3 traffic.
- Offload-enabled versus offload-disabled configuration (only in an authorized physical phase).
- First packet versus steady-state packets; idle versus active flows.
- Positive control: a known forwarded packet observed at the expected capture point.
- Negative control: a deliberately wrong-port or wrong-protocol probe not observed where it should
  not appear.

### Hypotheses generated by this inventory

- **H-002/H-003/H-004/H-005:** first-packet, capacity, hash contention and idle expiry are plausible
  if the PPE is active.
- **H-006/H-007:** extension headers, fragmentation, VLAN and encapsulation are plausible
  eligibility modifiers; the mainline CPU-reason list explicitly includes option headers,
  fragmentation, MTU and VLAN violations.
- **H-008:** offload configuration changes may flush or preserve state; the mainline driver has
  explicit bind/unbind/age state, but the EdgeOS transition semantics are unknown.
- **H-020:** a path observed on `eth1↔eth2` is not evidence of PPE behaviour; the switch fabric must
  be excluded first.

## 15. Open questions

See [`open-questions.md`](open-questions.md) for the platform-specific question register and the
experiments that would resolve each item.
