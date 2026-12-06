# MT7621 open questions

These questions are specific to the platform inventory. They are not yet experiments; they are the
things the inventory could not establish. Each item names the evidence that would resolve it and the
Phase II gate it would require.

**Safety:** none of these questions authorizes contact with the production ER-X. Physical work
requires the gate in [`../../../docs/safety/physical-execution-gate.md`](../../../docs/safety/physical-execution-gate.md).

| ID | Question | Current label | Why it matters | Evidence needed | Phase II risk |
|---|---|---|---|---|---|
| P-01 | What exact MT7621 silicon revision, package and board revision is the specimen? | Unknown | Different revisions may have different PPE/switch behaviour | Authorized read-only identity query; board label; vendor documentation | Low (read-only) |
| P-02 | What kernel version and vendor patches does EdgeOS 3.0.1 actually run? | Owner-reported / Unknown | Upstream v4.14.54 lacks the modern PPE driver | Authorized `uname`, package inventory, GPL source identity | Low (read-only) |
| P-03 | Does EdgeOS 3.0.1 use a PPE/HNAT offload path at all, and is it enabled by default? | Unknown | The entire Q2/Q3/Q4 programme depends on it | Authorized read-only config/status and controlled functional probes | Medium (configuration/observation) |
| P-04 | What is the EdgeOS configuration interface for offload, and what are its defaults? | Unknown | Needed to design offload-enabled/disabled controls | Vendor documentation or authorized CLI inspection | Low/medium |
| P-05 | What is the FOE table size on the MT7621/EdgeOS? | Unknown | Capacity inference needs a candidate boundary | Controlled flow-count experiment; Track B counters if available | Medium |
| P-06 | What hash function and bucket/associativity does the target use? | Unknown | Collision inference needs candidate collision sets | Differential flow-key experiments; source evidence if vendor GPL source is obtained | Medium/high |
| P-07 | What are the age/bind-rate timer units and effective idle timeout? | Unknown | Q3/Q6 predictions depend on it | Idle-interval experiments with calibrated timing | Medium |
| P-08 | What is the packet pipeline order: switch → PPE → CPU, or PPE before switch? | Unknown | A path label must not conflate switch and PPE | Port-pair controls; configuration controls; Track B | Medium |
| P-09 | Are `eth1`–`eth4` always switched without CPU involvement? | Source-derived expectation | A fast `eth1↔eth2` result may be P1, not PPE | Port-pair experiment with CPU/interrupt observation | Low/medium |
| P-10 | Is `eth0` really a direct `gmac1` path on the ER-X? | Source-derived | A key differential control depends on it | OpenWrt DTS already says so; target confirmation via authorized inspection | Low |
| P-11 | What are the switch MAC/VLAN table sizes, aging and MTU behaviour? | Unknown | Switch state can masquerade as flow state | Datasheet or controlled L2 experiments | Medium |
| P-12 | What are the default LRO, checksum, VLAN and interrupt-coalescing settings? | Unknown | These can change timing and packet shape | Authorized `ethtool`/config inspection | Low |
| P-13 | Does EdgeOS expose counters that could corroborate a PPE path? | Unknown | Track B feasibility | Authorized counter/telemetry inventory | Low/medium |
| P-14 | Does the device support IPv6 extension-header offload, and which headers? | Unknown | Q5/Q2 feature matrix | Controlled IPv6 header experiments | Medium |
| P-15 | Does the device offload SRv6/VXLAN encapsulation or only simple routing/NAT? | Unknown | Q7 encapsulation questions | Controlled encapsulation experiments; vendor docs | Medium/high |
| P-16 | How does a configuration commit affect established PPE/flow state? | Unknown | Q6 transition prediction | Controlled config transitions with established flows | High |
| P-17 | Is there a separate PPE firmware image, and can it be updated independently? | Unknown | Firmware/driver responsibility boundary | Vendor GPL source, boot logs, authorized inspection | Low/medium |
| P-18 | Does the embedded switch participate in routing/bridging offload, or only L2? | Unknown | Path classification and Q1 | Port-pair and bridge/routing experiments | Medium |

## Cross-references

- Platform inventory: [`architecture.md`](architecture.md)
- Sources: [`sources.md`](sources.md)
- Hypothesis registry: [`../../../research/hypotheses/registry.yaml`](../../../research/hypotheses/registry.yaml)
- Physical gate: [`../../../docs/safety/physical-execution-gate.md`](../../../docs/safety/physical-execution-gate.md)
