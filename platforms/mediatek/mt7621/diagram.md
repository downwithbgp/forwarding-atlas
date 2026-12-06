# MT7621 / EdgeRouter X conceptual architecture

This diagram is a **model with uncertainty boundaries**, not a vendor block diagram. Solid edges are
supported by a documented or pinned source-derived claim; dashed edges are hypothesised or unknown
for the specimen. The exact EdgeOS 3.0.1 implementation is not shown because it was not inspected.

```mermaid
flowchart LR
    subgraph EXT["External ports (ER-X)"]
        ETH0["eth0<br/>1 GbE RJ45<br/>direct GMAC"]
        ETH1["eth1<br/>1 GbE RJ45"]
        ETH2["eth2<br/>1 GbE RJ45"]
        ETH3["eth3<br/>1 GbE RJ45"]
        ETH4["eth4<br/>1 GbE RJ45<br/>PoE in/passthrough"]
    end

    subgraph SW["Embedded MT7621A switch (source-derived)"]
        SWP0["switch port 0<br/>disabled on ER-X"]
        SWP14["switch ports 1-4<br/>external"]
        SWP6["switch port 6<br/>CPU/conduit"]
    end

    subgraph SOC["MT7621 SoC (documented + source-derived)"]
        GMAC1["gmac1<br/>RGMII"]
        GMAC0["gmac0<br/>RGMII fixed-link"]
        FE["Frame Engine (FE)<br/>DMA rings / queues"]
        PPE["PPE / FOE table<br/>flow offload<br/>(source-derived candidate)"]
        CPU["2x MIPS 1004Kc<br/>880 MHz<br/>Linux + EdgeOS"]
        DDR["256 MB DDR3"]
        NAND["256 MB NAND"]
    end

    subgraph CTRL["Control and observation (mixed)"]
        DSA["DSA / switchdev<br/>source-derived"]
        TC["tc flower / flow offload<br/>source-derived mainline"]
        ETHTOOL["ethtool / LRO / checksum<br/>source-derived mainline"]
        EDGEOS["EdgeOS configuration<br/>and offload CLI<br/>unknown / owner-reported"]
        OBS["External observation<br/>packets, ports, timing"]
    end

    ETH0 <--> GMAC1
    ETH1 <--> SWP14
    ETH2 <--> SWP14
    ETH3 <--> SWP14
    ETH4 <--> SWP14

    SWP14 <--> SWP6
    SWP6 <--> GMAC0

    GMAC0 <--> FE
    GMAC1 <--> FE
    FE <--> CPU
    CPU <--> DDR
    CPU <--> NAND

    FE -.-> PPE
    PPE -.-> GMAC0
    PPE -.-> GMAC1

    DSA -.-> SWP14
    TC -.-> PPE
    ETHTOOL -.-> FE
    EDGEOS -.-> DSA
    EDGEOS -.-> TC
    EDGEOS -.-> ETHTOOL

    OBS -.-> ETH0
    OBS -.-> ETH1
    OBS -.-> ETH2
    OBS -.-> ETH3
    OBS -.-> ETH4

    subgraph UNKNOWN["Uncertainty boundary (do not treat as facts)"]
        U1["Exact PPE pipeline position<br/>before/after switch?"]
        U2["FOE table size, hash,<br/>eviction and timer units"]
        U3["EdgeOS kernel patches,<br/>vendor HNAT interface, defaults"]
        U4["Switch MAC/VLAN table sizes,<br/>aging, MTU and QoS behaviour"]
        U5["Firmware blobs,<br/>boot-time configuration"]
    end

    classDef solid fill:#eef6ff,stroke:#2b6cb0,stroke-width:2px,color:#1a202c;
    classDef dashed fill:#fffaf0,stroke:#c05621,stroke-width:1.5px,stroke-dasharray: 5 5,color:#1a202c;
    classDef unknown fill:#f7fafc,stroke:#718096,stroke-width:1.5px,stroke-dasharray: 3 3,color:#1a202c;
    classDef external fill:#f0fff4,stroke:#2f855a,stroke-width:2px,color:#1a202c;

    class ETH0,ETH1,ETH2,ETH3,ETH4 external;
    class SWP0,SWP14,SWP6,GMAC0,GMAC1,FE,CPU,DDR,NAND solid;
    class PPE,DSA,TC,ETHTOOL,EDGEOS dashed;
    class U1,U2,U3,U4,U5 unknown;
```

## Reading the diagram

### What is relatively well supported

- The ER-X has five external GbE ports (Documented).
- The MT7621A embeds a 5-port GbE switch; the MT7621N does not (Documented).
- OpenWrt models `gmac0` as the switch conduit and `gmac1` as direct `eth0` (Source-derived).
- The SoC has an Ethernet/FE block and a distinct PPE reset domain (Source-derived).
- Mainline v6.12 has a PPE/FOE driver with a hash table, packet types, CPU-reason codes and
  age/bind-rate parameters (Source-derived, mainline only).
- Mainline v4.14.54 has the FE driver but **not** the modern `mtk_ppe.c` (Source-derived /
  contradicted claim).

### What is uncertain

- Whether EdgeOS 3.0.1 uses a backported/vendor PPE driver, and what its interface looks like.
- The exact FOE table size, hash function, eviction policy and timer units on the MT7621 or in
  EdgeOS.
- Whether the PPE sits before or after the embedded switch in the packet pipeline.
- The switch's MAC/VLAN table sizes, aging and MTU behaviour.
- Whether `eth1↔eth2` traffic is always switched without the CPU, and whether `eth0↔eth1` traffic
  always traverses the PPE.
- The default offload state and configuration semantics in EdgeOS 3.0.1.

### Path labels are not physical proof

A low-latency observation could be:

1. L2 switching in the embedded switch (P1);
2. a CPU-bound path with warm caches and no obvious queuing (P5);
3. a PPE-offloaded route (P4);
4. a direct GMAC path (P3) with hardware LRO/checksum effects;
5. a combination of the above.

The methodology must use port-pair controls, configuration controls, first-packet/steady-state
contrasts and Track B corroboration to discriminate. The diagram does not license a claim that "the
PPE handled this packet."

## Suggested Phase II differential topology

A minimal, high-value comparison:

```text
Endpoint A -- eth1 ]                    [ eth2 -- Endpoint B     (switch-only candidate)
Endpoint C -- eth0 ]  ER-X  [ eth3 -- Endpoint D                 (SoC-traversing candidate)
```

Matched stimuli on `eth1↔eth2` and `eth0↔eth1` can separate switch-fabric behaviour from
SoC/PPE/CPU behaviour, before any offload configuration is changed. This is a proposed experiment,
not an executed one.
