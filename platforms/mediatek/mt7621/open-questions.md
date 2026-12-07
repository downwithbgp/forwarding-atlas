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

## Phase III status (2026-12-07)

Phase III is offline. Live R0 reconnaissance is deferred under the coexistence assessment; no router
contact was made. The following table records what the Phase III source work did and did not resolve.
See [`../../../research/silicon-discovery/continuation.md`](../../../research/silicon-discovery/continuation.md).

| ID | Phase III status | Evidence / note |
|---|---|---|
| P-01 | Unknown; live deferred | No identity query; the D2 recovery gate blocks live work. |
| P-02 | Owner-reported; source provenance only | `kernel_e50` and the vendor bundle are source-derived, not runtime evidence. |
| P-03 | Unknown | Offline source inventory exists; no EdgeOS 3.0.1 firmware/binary was available. |
| P-04 | Unknown | No EdgeOS CLI/config inspection. |
| P-05 | Unknown; sources conflict | Vendor 4K config, upstream 16K driver constant, SDK 8K default; actual value unknown. |
| P-06 | Partially addressed | Vendor 0x7ff/×2 linear-probe hypothesis and upstream `hash_offset` are recorded; actual hash unknown. |
| P-07 | Source-derived fields; units unknown | Aging/keepalive registers and fields are in the atlas; timer units are not established. |
| P-08 | Model only | The architecture model separates switch/FE/PPE paths; pipeline order is not measured. |
| P-09 | Source-derived | Switch-only path is the working model; not measured in Phase III. |
| P-10 | Source-derived | OpenWrt DTS model; EdgeOS DTS not verified. |
| P-11 | Unknown | Switch MAC/VLAN/QoS/ACL tables are not established. |
| P-12 | Unknown | No EdgeOS feature inspection. |
| P-13 | Unknown | Candidate counters/exception reasons identified; EdgeOS exposure unknown. |
| P-14 | Unknown | CPU-reason labels exist; IPv6 extension-header parsing is not established. |
| P-15 | No full tunnel offload | Only DS-Lite/6RD names; ordinary IPv6 transit is not endpoint offload. |
| P-16 | Unknown | No configuration-transition experiment. |
| P-17 | Unknown | No PPE firmware evidence. |
| P-18 | Unknown | Switch/PPE composition is a hypothesis. |

### New Phase III questions

- **Q-P3-01:** Why is hardware QoS gated on MT7623 in both the 2018 OpenWrt and vendor Kconfigs?
- **Q-P3-02:** What is `AC_BASE` — PPE MIB, board/CPLD agent, or another counter source?
- **Q-P3-03:** Which FOE entries are reserved on MT7621, and why?
- **Q-P3-04:** Does MT7621 implement IPv6 3T/5T/6RD, or is upstream V1 IPv6 for another SoC?
- **Q-P3-05:** What are the actual table size, entry size, hash and associativity?
- **Q-P3-06:** Do static/prebind entries persist, age, or only reserve slots?
- **Q-P3-07:** Which EdgeOS 3.0.1 offload path is enabled, and through which interface?
