# MT7621 acceleration-subsystem architecture

**Status:** Phase III source-derived model. No live evidence. This document is a hypothesis map,
not a vendor block diagram. Labels follow [`../../../research/silicon-discovery/evidence-taxonomy.md`](../../../research/silicon-discovery/evidence-taxonomy.md).

## 1. Scope and method

The model answers three questions:

1. Which logical blocks can participate in a forwarded packet?
2. Which block owns each piece of state, and which software path configures it?
3. Where the sources disagree or are silent, what remains unknown?

The sources are the pinned corpus in
[`../../../research/silicon-discovery/source-corpus.yaml`](../../../research/silicon-discovery/source-corpus.yaml):
upstream Linux, the vendor-compatible 4.14.54 tree, the 2018/2020 OpenWrt legacy code, and the
OpenWrt ER-X device tree. A source-derived block name is not proof that the block is physically
independent.

## 2. Logical block inventory

### 2.1 Frame Engine (FE)

**Evidence:** SOURCE-DERIVED (upstream `mtk_eth_soc.c/h`, vendor `mtk_eth_soc.c/h`,
`soc_mt7621.c`).

The FE is the Ethernet DMA and descriptor engine. The sources expose:

- TX and RX DMA rings with `struct mtk_tx_dma` / `struct mtk_rx_dma` descriptors;
- PDMA/GDMA/CDMA register groups and per-SoC register tables;
- interrupt status/enable, delayed interrupts and ring indices;
- checksum, VLAN insertion/stripping, scatter-gather, TSO and LRO feature flags;
- the RXD4 fields used for FOE index and CPU reason.

`mt7621_reg_table` in the vendor `soc_mt7621.c` maps logical FE registers to MT7621-specific
offsets. A register name without that table is not an address.

### 2.2 PSE

**Evidence:** SOURCE-DERIVED (vendor `mtk_eth_soc.h`, `mtk_offload.c`; upstream `mtk_eth_soc.c`).

The sources use "PSE" in queue/flow-control and destination contexts:

- `FE_PSE_FQ_CFG`, `FE_PSE_FQFC_CFG_INIT`, `FE_PSE_FQFC_CFG_256Q`;
- interrupt bits `FE_PSE_P2_FC`, `FE_PSE_BUF_DROP`, `FE_PSE_FQ_EMPTY`;
- FOE destination `dp` value `0:PSE`, and `fqos` "force to PSE QoS port";
- the vendor queue helper comments refer to PSE QoS.

**What is established:** PSE is a source-level packet-buffer/queue/flow-control block. **What is
not established:** its exact boundaries, queue count, scheduling algorithm, or whether it is
physically distinct from the QDMA/PPE. Do not treat "PSE" and "PPE" as interchangeable.

### 2.3 PPE and FOE

**Evidence:** SOURCE-DERIVED (vendor `mtk_offload.c/h`; upstream `mtk_ppe.c/h`,
`mtk_ppe_regs.h`; OpenWrt 2018/2020 legacy code).

The PPE is the flow-offload block addressed by the PPE register set. The FOE is the flow table and
entry format used by the PPE. The sources support these distinctions:

- **PPE registers** control enable, flow types, protocol checks, table base/size, hash seed, aging,
  keepalive, bind rate, cache, MIB/accounting, MTU and default CPU port.
- **FOE table** is DMA memory whose base is programmed into `PPE_TB_BASE`. The hardware reads it;
  software allocates, initialises and updates it.
- **FOE entry** is a fixed-size record with an information block (state, packet type, timestamp,
  flags), a match tuple (addresses/ports), an action/control block (destination, queue, accounting,
  DSCP), and L2 rewrite fields (MACs, VLAN, PPPoE).
- **FOE cache** is controlled by `CAH_CTRL` (vendor) / `CACHE_CTL` (upstream). Its size and
  invalidation semantics are not established.

The PPE is **not** proven to be a general programmable match-action engine. The evidence supports a
fixed-function flow table with a bounded set of packet types and actions. The term "match-action" in
this project is a modelling abstraction only.

### 2.4 Embedded switch

**Evidence:** SOURCE-DERIVED (OpenWrt ER-X DTS/DTSI, `mt7530.c/h`, vendor `gsw_mt7621.c`,
`mt7530.c/h`).

The MT7621A embeds a 5-port GbE switch. OpenWrt models it as a DSA switch with:

- external ports 1–4 (ER-X `eth1`–`eth4`);
- port 0 disabled on the ER-X;
- port 6 as the CPU/conduit port to `gmac0`;
- a separate MDIO address and interrupt controller.

The switch can forward L2 frames among its ports without the PPE. A fast `eth1↔eth2` path is not
evidence of PPE execution. The switch's own QoS/ACL/mirroring capability is not established here.

### 2.5 GMACs

**Evidence:** SOURCE-DERIVED (OpenWrt DTS; upstream/vendor driver).

- `gmac0` is the fixed-link 1000 Mbps conduit from the embedded switch CPU port.
- `gmac1` is the ER-X `eth0` direct MAC with a PHY at MDIO address 0.
- Both feed the FE. A packet on `gmac0` may have already been switched; a packet on `gmac1` has not.

### 2.6 QDMA and queues

**Evidence:** SOURCE-DERIVED (vendor `mtk_offload.c` QoS block; upstream queue API).

The vendor QoS code uses:

- `QDMA_TX_SCH_TX` at vendor FE-relative `0x1a14`;
- `QTX_CFG(x) = 0x1800 + x*0x10` and `QTX_SCH(x) = 0x1804 + x*0x10`;
- per-queue weight, reservation, minimum rate and maximum rate fields;
- a scheduler rate field.

This is queue/scheduler configuration, not proof of full shaping, policing or metering. The code is
compile-time gated by `CONFIG_NET_MEDIATEK_HW_QOS`, which the inspected Kconfigs gate on MT7623.

### 2.7 CPU exception path

**Evidence:** SOURCE-DERIVED (vendor/upstream `mtk_eth_soc.c`, `mtk_ppe.h`).

The FE delivers exception packets to the CPU with RXD4 fields:

- `MTK_RXD4_FOE_ENTRY` (13 bits) — FOE index, when applicable;
- `MTK_RXD4_CPU_REASON` (5 bits) — reason code;
- `MTK_RXD4_SRC_PORT`, `MTK_RXD4_ALG` — additional context.

The CPU-reason enum includes no-flow, unbind, rate-reached, TTL, option header, fragmentation,
TCP FIN/SYN/RST, VLAN violation, keepalive, multicast, pre-bind, sampling, MTU and PPE bypass.
These are candidate explanations for a packet reaching the CPU; they are not externally visible
labels.

### 2.8 Accounting/MIB

**Evidence:** SOURCE-DERIVED (vendor UBNT `AC_BASE` timer; upstream `mtk_mib_entry` and
`.has_accounting`).

Upstream has a MIB table and serial-read registers, enabled only for SoCs with `.has_accounting`
(MT7622/MT7629 in the inspected tree; not MT7621). The vendor `kernel_e50` adds a UBNT-specific
`AC_BASE` timer that reads per-account-group packet/byte counters. The relationship between
`AC_BASE` and the PPE MIB block is not established. The vendor comment explicitly says its
`AC_BASE` is not the same as the MTK SDK value.

## 3. Packet paths

```mermaid
flowchart LR
    subgraph PORTS["ER-X ports"]
        E0["eth0 / gmac1"]
        E14["eth1-eth4 / switch ports 1-4"]
    end
    SW["Embedded switch<br/>(MT7530 family)"]
    G0["gmac0<br/>switch CPU port"]
    FE["Frame Engine<br/>DMA + descriptors"]
    PPE["PPE<br/>flow lookup"]
    FOE[("FOE table<br/>DMA memory")]
    CPU["CPU / Linux stack"]
    PSE["PSE / queues<br/>(uncertain boundary)"]
    QDMA["QDMA / QTX<br/>(queue config)"]
    OUT["Egress port"]

    E14 --> SW
    SW -->|"L2 forwarding"| E14
    SW --> G0 --> FE
    E0 --> FE
    FE --> PPE
    PPE <--> FOE
    PPE -->|"hit: accelerated egress"| PSE
    PSE --> QDMA --> OUT
    PPE -->|"miss / exception"| CPU
    CPU -->|"slow path"| FE
    CPU -.->|"configures"| PPE
    CPU -.->|"configures"| SW
    CPU -.->|"configures"| QDMA
```

Solid arrows are source-supported packet/config directions. Dashed arrows are configuration paths.
The PSE/QDMA boundary and the exact accelerated egress selection are **uncertain**.

### 3.1 Path catalogue

| ID | Path | Evidence | What distinguishes it |
|---|---|---|---|
| P1 | Switch-only L2 | SOURCE-DERIVED (DSA/switch) | `eth1↔eth2`, no SoC MAC counters, no PPE state |
| P2 | Switch CPU port → gmac0 → FE → CPU | SOURCE-DERIVED | `gmac0`/switch port 6 activity, CPU path |
| P3 | Direct gmac1 → FE → CPU | SOURCE-DERIVED | `eth0` activity |
| P4 | PPE hit → accelerated egress | SOURCE-DERIVED candidate | first-packet effect, FOE occupancy, CPU drop, exception rate |
| P5 | CPU routing/bridging | SOURCE-DERIVED/owner-reported | CPU load, FIB/netfilter state, no FOE hit |
| P6 | PPE exception → CPU | SOURCE-DERIVED | CPU-reason counters, FOE index, TTL/option/MTU cases |
| P7 | CPU-originated → QDMA/PPE | SOURCE-DERIVED candidate | queue selection, CPU transmit path |
| P8 | Accounting/observability | SOURCE-DERIVED candidate | AC_BASE/MIB counters, sampling |

**Do not conflate P1 with P4.** The switch and the PPE are different mechanisms. A low-latency
`eth1↔eth2` result is not evidence of PPE execution.

## 4. Configuration paths

| Path | What it controls | Evidence | Target status |
|---|---|---|---|
| FE registers (`fe_base`) | DMA, rings, interrupts, checksum/VLAN/LRO | SOURCE-DERIVED | EdgeOS unknown |
| PPE registers (`ppe_base`) | enable, flow types, table base/size, hash, aging, cache, MIB | SOURCE-DERIVED | EdgeOS unknown |
| FOE table DMA | flow entries | SOURCE-DERIVED | EdgeOS unknown |
| QDMA/QTX registers | queue weight/rate/scheduler | SOURCE-DERIVED (vendor QoS) | MT7623-gated; MT7621 unknown |
| MDIO/switch registers | switch ports, VLAN, FDB | SOURCE-DERIVED | EdgeOS unknown |
| `tc` flower / `flow_cls_offload` | mainline PPE offload control | SOURCE-DERIVED (upstream) | EdgeOS unknown |
| netfilter flowtable | mainline offload trigger | SOURCE-DERIVED (upstream) | EdgeOS unknown |
| debugfs | FOE/MIB inspection | SOURCE-DERIVED | EdgeOS unknown |
| EdgeOS CLI | vendor offload policy | OWNER-REPORTED/UNKNOWN | Not verified |

**Register-base rule.** The vendor driver uses `ppe_base = fe_base + 0xe00` and FE-relative offsets
such as `0xe1c`; upstream maps `ppe_base = fe_base + 0xc00` and uses PPE-relative offsets such as
`0x21c`. `0xc00 + 0x21c = 0xe1c`; the two expressions denote the same physical register. Never
compare the raw offsets without their base.

## 5. Hardware-state ownership

| State | Owner | Software role | Coherence / risk |
|---|---|---|---|
| FOE table entries | Hardware reads; software writes | Allocate, initialise, insert, invalidate | Cache invalidation, ordering, stale entries |
| FOE state machine (INVALID/UNBIND/BIND/FIN) | Hardware transitions; software observes | Keepalive, aging policy | Software must not assume a transition completed |
| FOE cache | Hardware | Enable/flush via `CAH_CTRL`/`CACHE_CTL` | Unknown size/semantics; flush cost |
| Switch FDB/VLAN | Switch | Configure via MDIO/DSA | Independent of PPE; MAC mobility can stale it |
| DMA rings | Software produces/consumes; hardware advances | Ring indices, interrupts | Ordering and memory barriers |
| Queue/scheduler | Hardware | Configure weights/rates | MT7623-gated in inspected code |
| Counters/MIB | Hardware | Read, clear | Read side effects; counter width/overflow |
| CPU-reason metadata | Hardware | Read from RXD4 | Reason codes are not externally visible |

## 6. Terminology cautions

| Term | What the sources support | What they do not support |
|---|---|---|
| **PPE** | The flow-offload block addressed by PPE registers | A general programmable match-action engine |
| **FOE** | The flow table/entry format used by the PPE | A separate execution block, a cache, or a parser |
| **HNAT** | Vendor/legacy name for hardware NAT/offload | A specific physical block or a protocol set |
| **Network Accelerator** | MediaTek marketing term for routing/NAT/QoS assistance | A block diagram or an MT7621-specific feature list |
| **PSE** | Packet-buffer/queue/flow-control context | Identity with PPE or QDMA |
| **QDMA** | Queue DMA / queue configuration context | Full QoS (shaping, policing, metering) |
| **Switch** | Embedded 5-port L2 fabric | PPE execution |

## 7. What is established

- The FE/DMA, embedded switch, GMACs, PPE register set, FOE table format and CPU exception path
  exist in the inspected source lineages.
- The 2018 and vendor code target MT7621 for IPv4 HNAPT/HNAT and use a 64-byte local entry/4K table
  configuration.
- The vendor QoS code is compile-time gated by `CONFIG_NET_MEDIATEK_HW_QOS`, which the inspected
  Kconfigs gate on MT7623.
- Upstream declares MT7621/MT7623 as `offload_version 1` with V1 80-byte entries and no accounting.

## 8. What is unknown

- The exact physical relationship among PPE, PSE, QDMA and the FOE cache.
- Whether MT7621 implements IPv6 3T/5T/6RD, DS-Lite/6RD, QoS, accounting or cache control.
- The actual FOE table size, entry size, hash function, associativity and collision behavior.
- The actual EdgeOS 3.0.1 driver, configuration and offload enablement.
- Which CPU-reason codes and counters are available without a driver/module change.
- Whether any accelerated path can coexist with the embedded switch's own forwarding and QoS.

These unknowns are carried into the register atlas, FOE atlas, primitive catalog and capability
ledger; they are not resolved by this diagram.
