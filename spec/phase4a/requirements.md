# Phase IV-A requirements — native IPv6 silicon exploration

**Status:** Approved scope derived from the owner charter of 2026-12-07.
**Branch:** `phase4a/native-ipv6-silicon`, stacked on Phase III `664cc39`.
**Boundary:** Offline only. No router contact, register/FOE write, module load, configuration change,
firmware installation or physical experiment.

## 1. Objective

Determine what **native IPv6 network acceleration** the MediaTek MT7621 acceleration subsystem can
provide, separating six claims that Phase III sometimes collapsed:

1. MT7621 **silicon** capability.
2. Generic **upstream MediaTek** capability.
3. **MT7621-specific upstream implementation**.
4. **Historical EdgeOS** behaviour.
5. **EdgeOS 3.0.1** actual behaviour.
6. Behaviour **verified on the owner's device**.

IPv4 acceleration is out of scope except where it supplies reusable hardware evidence. No IPv4
control is required; any indispensable IPv4 control needs separate owner approval.

## 2. Functional requirements

| ID | Requirement |
|---|---|
| R-01 | Preserve Phase II-C negative findings and Phase III false leads; do not rewrite published history. |
| R-02 | Publish a Phase III closure correction that reclassifies IPv6 evidence without erasing Phase III's valid negative results. |
| R-03 | Record the PR dependency graph and a safe merge order for PR #2, PR #3 and the Phase IV-A PR; merge none without owner approval. |
| R-04 | Reconcile OpenWrt #6999, the February 2022 OpenWrt commit, the April 2022 linux-mediatek series, upstream Linux 5.19, and OpenWrt #10572 into a six-claim evidence report. |
| R-05 | Establish the native IPv6 FOE architecture: parser registers, 3T/5T/6RD formats, full 128-bit address participation, protocol/port/flow-label/traffic-class/hop-limit treatment, L2 rewrite, VLAN, next hop, extension headers, exceptions, expiry and egress. |
| R-06 | Resolve the 64-byte vendor versus 80-byte upstream V1 entry-layout conflict as far as offline evidence permits, and mark what remains unknown. |
| R-07 | Produce a source-pinned implementation map from the Linux forwarding decision through neighbour resolution, flow creation, FOE preparation, hashing, installation, hardware recognition, egress, exception and aging. |
| R-08 | Analyse IPv6 3-tuple versus 5-tuple semantics, including protocol participation, port participation, flow label, coexistence, precedence and extension headers. |
| R-09 | Assess proactive IPv6 state programming: whether a bound entry can be prepared without a preceding flow, whether unidirectional/static state is representable, and what invalidation/ownership rules are mandatory. |
| R-10 | Produce an IPv6 extension-header research matrix separating parser recognition, traversal, port extraction, lookup eligibility, transit, endpoint processing, mutation and exception delivery. |
| R-11 | Assess hardware-assisted SRv6 by operation (End, End.X, End.DX6, End.DT6, encapsulation/decapsulation), without claiming acceleration from one expressible constituent operation. |
| R-12 | Assess IPv6 EVPN/VXLAN underlay and overlay acceleration at operation level; distinguish outer UDP transit from VXLAN encapsulation/decapsulation, VNI/MAC state and split-horizon. |
| R-13 | Assess IPv6 policy and SADR steering with exact-match FOE state, including invalidation on policy, route, next-hop, neighbour, interface, firewall and BGP changes. |
| R-14 | Assess native IPv6 observability (accounting, MIB, CPU reasons, sampling, table occupancy) without forcing all traffic to the CPU and without assuming a read is non-mutating. |
| R-15 | Assess IPv6 multicast, separating embedded-switch L2 replication from IPv6 multicast routing. |
| R-16 | Assess IPv6 hardware service differentiation (traffic class/DSCP, queue selection, metering, policing, scheduling), without using MT7623 code as MT7621 proof. |
| R-17 | Build a compatibility/composition matrix for IPv6 primitives and reject compositions that do not yield additional hardware-executed networking functionality. |
| R-18 | Extend the offline FOE codec with independent upstream V1 IPv6 3T/5T/6RD layouts; preserve unknown bits and reject reserved-field misuse. |
| R-19 | Provide an IPv6-only hardware-programming prototype that accepts a forwarding intent and returns packet format, match, entry type, state, field encoding, egress, unsupported operations, dependencies, invalidation events, evidence class and verification requirements. It must never write hardware. |
| R-20 | Replace the IPv4/IPv6 R1 comparison with an IPv6-native path-discrimination design and prepare a concrete, recoverable R3 proactive-state proposal. |
| R-21 | Produce a ranked IPv6-specific capability ledger, a modern protocol acceleration matrix, accounting/multicast/QoS findings, integration memos and a coexistence/recovery assessment. |
| R-22 | Run independent technical review, full regression, provenance/publication audit and signed checkpoint commits; open a public PR subject to qualification. |
| R-23 | Produce an exception-reason coverage matrix: TTL/hop-limit, IPv6 fragments, MTU/PMTU, VLAN violations, TCP FIN/SYN/RST, option headers, tunnel options, multicast, sampling, pre-bind and invalid. Classify each as acceptable, unsafe or UNKNOWN and feed R1/R3. |
| R-24 | Maintain a traceability table mapping each owner-charter section to requirements, tasks and artifacts, so the 25-section charter can be audited without relying on prose. |

## 3. Non-functional requirements

| ID | Requirement |
|---|---|
| N-01 | Every substantive claim carries an evidence label and a capability status; source definitions are not promoted to silicon facts. |
| N-02 | MT7621 claims are separated from MT7623/MT7622/MT798x claims; shared headers are not proof. |
| N-03 | The prototype has no MMIO, DMA, `/dev/mem`, module-load or write backend; tests assert that absence. |
| N-04 | The new programming interface accepts no IPv4 address and no NAT operation. It rejects unknown capabilities rather than silently falling back to software. |
| N-05 | The codec uses explicit formats, endianness and provenance; fixture validation is independent of the encoder. |
| N-06 | Documentation is CC BY 4.0; tools/tests are Apache-2.0; no proprietary firmware or vendor binary is redistributed. |
| N-07 | No private host paths, credentials, production identifiers or private IPv4 addresses appear in committed artifacts. |
| N-08 | All commits are SSH-signed; no force-push, merge, tag or release. |
| N-09 | The D2 `RECOVERY_REQUIRED` state and H7-P physical-mutation lock are recorded as active blockers; their currency must be re-verified at any future gate. Phase IV-A does not clear, replace or bypass them. |
| N-10 | No physical experiment, traffic generation, router login or unsupported register read is performed. |

## 4. Acceptance evidence

Phase IV-A is complete when:

- the closure correction and six-claim evidence report are published;
- the IPv6 FOE atlas, implementation map and entry-layout assessment are source-pinned;
- 3T/5T, proactive state, extension-header, SRv6, EVPN/VXLAN, SADR, observability, multicast, QoS and
  composition analyses exist with explicit unknowns;
- the codec round-trips IPv6 V1 3T/5T/6RD fixtures and the IPv6-only intent prototype produces
  deterministic, schema-valid output with no write path;
- the R1 and R3 proposals are internally consistent with the coexistence gate;
- full `pytest`, Ruff, format, data validation and documentation-link checks pass;
- independent review and publication audit are recorded;
- the stacked PR is open and unmerged.

## 5. Explicit non-goals

- Proving MT7621 IPv6 capability from source alone.
- IPv4 NAT/NAPT/CGNAT/DS-Lite/6RD/6to4/NAT64/DNS64/464XLAT optimisation.
- Replacing the production EdgeOS kernel, driver or firmware.
- Executing R1/R2/R3 or contacting the ER-X.
- Building a general-purpose match-action compiler or a live FOE backend.
- Claiming SRv6, VXLAN, EVPN or multicast routing offload from transit acceleration.
