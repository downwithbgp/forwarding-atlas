# IPv6 EVPN and VXLAN — operation-level memo

**Scope:** Campaign F. Read-only inspection of `edgeos-vxlan` and its EVPN research records; no
modification, module load, traffic or hardware access.
**Question:** Which parts of a modern IPv6 underlay/EVPN/VXLAN design can the MT7621 acceleration
subsystem execute?

## 1. Relevant project evidence

`edgeos-vxlan` provides native VXLAN for IPv4 and IPv6 underlays on EdgeOS 3.0.1 / MT7621. Its
records establish:

- a kernel `vxlan.ko` built against the vendor 4.14.54 ABI, with `udp_tunnel`/`ip6_udp_tunnel`;
- IPv6 underlay support, family-aware MTU defaults, VNI lifecycle and native EdgeOS integration;
- EVPN research using kernel VXLAN, bridge FDB and a private FRR runtime;
- EVPN FDB programming and tenant forwarding on the physical ER-X in later phases;
- no evidence of PPE/VXLAN offload; the acceleration state is not exposed.

The outer VXLAN packet is IPv6/UDP (destination port 4789). The inner frame is Ethernet. VNI, remote
MAC and EVPN route state live in software (kernel FDB/FRR).

## 2. Layers that must not be conflated

| Layer | What it is | Hardware candidate | Verdict |
|---|---|---|---|
| IPv6 underlay | Outer IPv6 header and route | 5T/3T flow lookup | **Candidate**, unproven |
| UDP encapsulation | Outer UDP source/destination port | 5T ports | **Candidate**, unproven |
| VXLAN header | 8-byte header, 24-bit VNI | None | **Software** |
| Inner Ethernet | Tenant frame | Switch L2 forwarding after decap | **Possible**, not VNI-aware |
| Bridge/FDB | Remote MAC/VNI state | None | **Software** |
| EVPN control plane | Type 2/3 routes, MAC mobility | None | **Software** |

Accelerating the outer IPv6/UDP packet is **ordinary underlay transit**. It is not VXLAN
encapsulation/decapsulation, VNI recognition or EVPN.

## 3. Operation matrix

| # | Operation | Hardware-executable? | Evidence / limit |
|---:|---|---|---|
| 1 | Outer IPv6/UDP transit | Candidate 5T | PPE flow lookup could match outer addresses/ports; S1 unproven |
| 2 | VXLAN encapsulation | No | No generic encap primitive; software `vxlan.ko` |
| 3 | VXLAN decapsulation | No | No VXLAN-aware decap; software `vxlan.ko` |
| 4 | VNI recognition | No | PPE has no VNI field/parser |
| 5 | Inner-frame recognition | No | PPE does not parse the inner Ethernet/IP frame |
| 6 | Inner L2 forwarding | Switch can forward after CPU decap | Not VNI-aware; no evidence of hardware post-decap handoff |
| 7 | Remote-MAC/VNI state | No | Kernel FDB/FRR |
| 8 | Post-decapsulation IPv6 forwarding | Possible after CPU/kernel decap | No evidence the inner packet reaches the PPE without a CPU pass |
| 9 | MAC mobility/withdrawal | No | EVPN control plane |
| 10 | Split-horizon | No | Software bridge/VXLAN policy |

## 4. EVPN control-plane state

The EVPN project's FDB/FRR state is not represented in the FOE:

- remote MAC reachability is a control-plane route;
- the VNI is a VXLAN device property;
- MAC mobility and withdrawal are EVPN events;
- split-horizon is a bridge/VXLAN forwarding policy.

A FOE entry could cache an **outer underlay flow** to a remote VTEP, but it would not encode the VNI,
the inner MAC or the EVPN route. Any EVPN state change must be handled in software; the hardware
entry, if any, is just an outer flow.

## 5. Verdict

- **Outer IPv6/UDP transit:** a candidate 5T acceleration, no S1 evidence.
- **VXLAN encap/decap, VNI and inner-frame processing:** software.
- **Inner L2 forwarding:** the switch can forward L2 after decapsulation, but it is not VNI-aware and
  no hardware post-decap path is established.
- **EVPN remote-MAC/VNI state:** software.

Do not equate accelerating outer IPv6 UDP packets with offloading VXLAN. Do not assume the embedded
switch can interpret VNIs. No EVPN hardware-offload claim is made.

## 6. What would change the assessment

- A parser/FOE description showing VXLAN header or VNI recognition.
- Evidence that decapsulated inner frames are handed to the PPE/switch without a CPU pass.
- A measured outer-underlay 5T hit with independent execution evidence.
- A control-plane-triggered hardware state path for remote MAC/VNI.
