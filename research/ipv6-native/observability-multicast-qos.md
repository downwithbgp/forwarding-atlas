# IPv6 observability, multicast and QoS findings

**Scope:** Campaigns H, I and J. Offline source analysis; no register read, counter read or traffic.
**Rule:** a counter read is not assumed non-mutating; no unsupported register access.

## 1. Native IPv6 observability

### 1.1 What exists

| Source | What it could show | Evidence | Limit |
|---|---|---|---|
| CPU reason / FOE index (RXD4) | Why a packet was exceptioned and which entry was involved | SOURCE-DERIVED | Only exceptioned packets |
| Packet sampling bit | A sampled packet to the CPU | SOURCE-DERIVED | Control path unknown |
| Keepalive exceptions | Flow liveness | SOURCE-DERIVED | Generates CPU traffic |
| PPE MIB / accounting | Byte/packet counts | Upstream MT7621 `.has_accounting` false; vendor `AC_BASE` | MT7621 accounting not enabled; AC_BASE ownership unclear |
| FOE debugfs | Entry state/occupancy | SOURCE-DERIVED | Driver/module access; not R0 |
| Switch counters | Port/L2 counters | SOURCE-DERIVED | Switch, not PPE |

### 1.2 Installed versus used

An entry can be installed but never hit. Without a per-entry counter or an exception reason that
identifies the hit, a populated table is not proof of hardware forwarding. The upstream MT7621 path
does not enable `has_accounting`; the vendor UBNT `AC_BASE` timer is board-specific and its ownership
is unresolved.

### 1.3 Read safety

- A counter read may clear or latch a counter; do not assume it is non-mutating.
- Do not use `/dev/mem`, unsupported debugfs or module loading.
- Do not activate NetFlow or another CPU-dependent observation facility merely to obtain statistics.
- A future R0/R1 must use only supported interfaces and record observer effects.

### 1.4 Verdict

Observability is a strong research axis but not a capability. The first step is a supported-interface
inventory, not a register read. An installed entry and a used entry must be distinguished by
converging evidence.

## 2. IPv6 multicast

### 2.1 What exists

- IB2 `multicast` bit (bit 8) in the FOE entry.
- `MTK_PPE_GLO_CFG.MCAST_TB_EN` (bit 7) and `MCAST_ENTRIES` (bits 13:12).
- CPU reasons `MULTICAST_TO_CPU` (0x18) and `MULTICAST_TO_GMAC1_CPU` (0x19).
- The embedded switch can replicate Ethernet multicast per its MDB/VLAN configuration.
- `CONFIG_IPV6_MROUTE` is present in the vendor configuration (per the SADR/EVPN records).

### 2.2 What is not established

- IPv6 multicast routing (PIM-SM/SSM, MLD snooping) offload.
- Hardware replication of IPv6 multicast groups as a routing function.
- Interaction between the PPE multicast bit and the embedded switch MDB.
- Egress bitmap semantics for IPv6 multicast.
- VLAN isolation of replicated groups.

### 2.3 Distinction

| Function | Hardware candidate | Verdict |
|---|---|---|
| Ethernet L2 multicast replication | Embedded switch MDB | Possible; switch, not PPE routing |
| IPv6 multicast routing | None | Software (PIM/MLD) |
| PPE multicast-to-CPU | IB2 bit/reason | Source-derived; control path unknown |
| Hardware egress bitmap | IB2/switch fields | Not established for IPv6 routing |

Do not implement multicast protocol infrastructure unless a concrete hardware research opportunity
warrants it. The bounded conclusion is: L2 replication may be useful; IPv6 multicast routing offload
is not established.

## 3. IPv6 service differentiation

### 3.1 Fields

| Field | Position | Meaning | IPv6 relevance |
|---|---|---|---|
| `qid` | IB2 3:0 | Queue ID | Queue selection |
| `pse_qos` | IB2 4 | Force PSE QoS | Queue path |
| `dscp` | IB2 31:24 | DSCP value | Action-side remark/queue mapping |
| `port_mg` | IB2 17:12 | Port meter group | Metering candidate |
| `pcpl`/`mlen`/`alen` | vendor IB2 9–11 | Meter/accounting length | Semantics unused |

### 3.2 What the evidence supports

- The fields exist in the shared V1 layout.
- The vendor code sets `qid`/`fqos` only under `CONFIG_NET_MEDIATEK_HW_QOS`, which depends on
  `NET_MEDIATEK_MT7623`.
- The upstream flow-offload path sets a queue based on the output device, not on IPv6 traffic class.
- No inspected source maps IPv6 traffic class/DSCP to a queue on MT7621.
- No inspected source establishes metering, policing or bandwidth guarantees on MT7621.

### 3.3 Queue selection versus bandwidth guarantee

Selecting a queue is not a bandwidth guarantee. A guarantee requires a scheduler, shaping/policing
and a per-flow/queue rate configuration. The vendor QTX/QDMA helper is MT7623-gated and has a
source-level write defect (`reg` computed, `val` written); do not build on it without verification.

### 3.4 Verdict

IPv6 hardware service differentiation is **unproven** on MT7621. The fields are present; the
MT7623-gated implementation is not proof. A future experiment could test a single-variable queue-ID
change, but it needs a recoverable device and a QoS source pin. Do not use MT7623/MT798x details as
MT7621 evidence.

## 4. Cross-campaign conclusion

- Observability: candidate, supported-interface gap.
- Multicast: L2 replication possible; IPv6 multicast routing not established.
- QoS: fields present; queue selection unproven; bandwidth guarantee unsupported.
