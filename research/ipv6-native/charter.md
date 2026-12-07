# Forwarding Atlas Phase IV-A — native IPv6 silicon charter

**Version:** 1.0.0
**Date:** 2026-12-07
**Owner and maintainer:** Vadim Petrov
**Status:** Offline research only. No physical experiment, router contact, register write, FOE write,
module load, configuration change or firmware installation is authorized or performed.

## 1. Mission

Extract the maximum useful **native IPv6 network acceleration** from the MediaTek MT7621
acceleration subsystem. Determine whether existing fixed-function silicon can support modern IPv6
networking beyond what conventional drivers and firmware expose.

IPv4 acceleration is not an objective. IPv4 is not required as an experimental control. Historical
IPv4 implementations are examined only where they provide actionable evidence about reusable
hardware primitives, register semantics, parser behaviour or internal dispatch paths. Any genuinely
indispensable IPv4 control must be separately justified and approved by the owner.

## 2. Scope

### 2.1 In scope

- Native IPv6 routing and forwarding offload.
- IPv6 three-tuple and five-tuple FOE entries.
- Full 128-bit source/destination matching, transport protocol/port participation, flow label,
  traffic class and hop-limit handling.
- IPv6 parser behaviour, extension headers and exception reasons.
- Proactive IPv6 forwarding-state programming from routing/policy state.
- Layer-2 rewriting, VLAN, next-hop representation and egress selection as they apply to IPv6.
- Hardware-assisted SRv6, IPv6 EVPN/VXLAN underlay/overlay and IPv6 SADR as operation-level
  research questions.
- IPv6 observability, multicast and service differentiation.
- Offline representation, validation and experiment design.

### 2.2 Out of scope

- IPv4 routing, NAT/NAPT, CGNAT, DS-Lite, 6RD/6to4, NAT64/DNS64, 464XLAT or other legacy
  compatibility optimisation.
- Replacing the production EdgeOS kernel, driver, module or firmware.
- Active traffic, register/FOE writes, module loading, configuration changes or hardware purchases.
- Claiming silicon capability from a source definition, a driver declaration or a historical report.
- Building a live programming backend or a general match-action compiler.

## 3. Six claims that must stay separate

| Claim | Question | Default evidence label |
|---|---|---|
| **S1 Silicon** | Does the MT7621 block physically implement the parser/entry/action? | UNKNOWN until measured |
| **S2 Upstream generic** | Does the upstream MediaTek driver/model define it? | SOURCE-DERIVED |
| **S3 Upstream MT7621** | Does the MT7621-specific upstream data/selection use it? | SOURCE-DERIVED |
| **S4 Historical EdgeOS** | Is there credible historical evidence a vendor build used it? | UNVERIFIED-HISTORICAL |
| **S5 EdgeOS 3.0.1** | What does the exact shipping firmware do? | UNKNOWN without an artifact or live read |
| **S6 Owner device** | What has been observed on the owner's ER-X? | UNKNOWN until a verified observation |

A claim in one scope never promotes another. "Linux 5.19 defines IPv6 5T" is S2. "`mt7621_data`
selects V1" is S3. Neither is S1.

## 4. Evidence rules

Every substantive claim records:

1. an evidence label: DOCUMENTED, SOURCE-DERIVED, BINARY-DERIVED, LIVE-OBSERVED,
   EXPERIMENTALLY-VERIFIED, INFERRED, HYPOTHESIZED, CONTRADICTED, UNKNOWN;
2. a capability status: exposed by stock EdgeOS, implemented elsewhere, present but unused,
   potentially dormant, potentially undocumented, potentially composable, unsupported by the current
   driver, demonstrably unsupported, applicability uncertain;
3. a claim scope from §3;
4. a stable source pin: repository/tag/commit, file path and line range where available;
5. what the source does **not** establish.

A negative finding is a valid result. A source definition is not a silicon capability. A crash in
software is not a hardware erratum. A historical report without configuration, version, logs or
independent replication is not confirmation.

## 5. Central questions

1. Which native IPv6 forwarding classes actually traverse the MT7621 hardware acceleration path?
2. What do the V1 IPv6 3T/5T/6RD entries match, and which fields are ignored?
3. Can software install a valid IPv6 entry before a packet arrives, outside conntrack/flowtable?
4. How does the parser treat extension headers, fragments, hop-limit exceptions and MTU?
5. Can exact-match IPv6 state preserve routing-policy/SADR decisions with correct invalidation?
6. Which SRv6, EVPN/VXLAN and multicast operations are hardware-expressible, and which remain
   software?
7. What is the smallest physical experiment that would materially distinguish hardware from software
   forwarding?
8. What prevents that experiment now?

## 6. Silicon-generation discipline

MediaTek drivers share definitions across MT7621, MT7623, MT7622 and MT798x. Every IPv6 feature
records:

- source implementation and pinned revision;
- compatible string, SoC data and offload version;
- entry format and register-map selection;
- compile-time/runtime conditions;
- evidence for and against MT7621 applicability;
- unresolved questions.

MT7623/MT7622/MT798x implementation details are not MT7621 proof. `offload_version` is not the entry
size. Shared headers are not shared silicon.

## 7. Safety and coexistence

- The ER-X is a shared production and experimental resource.
- The external D2 `RECOVERY_REQUIRED` state and the fail-closed H7-P physical-mutation lock are
  recorded as active blockers; their currency must be re-verified at any future gate.
- No competing lock is created, cleared or substituted; no other project's coordination file is
  modified.
- SRv6, VXLAN, EVPN and SADR projects are read-only inputs.
- Any future live step requires the owning project's recovery clearance, a free H7-P lock, a fresh
  redacted baseline, owner authorization, an isolated topology and a recovery envelope.
- No live action is performed in Phase IV-A.

## 8. Execution priorities

1. Correct and expand the IPv6 evidence base.
2. Establish the native IPv6 FOE formats and driver requirements.
3. Resolve silicon-generation and entry-layout uncertainty.
4. Identify opportunities for proactive IPv6 state.
5. Investigate the IPv6 parser and extension-header capabilities.
6. Develop the minimal offline IPv6 programming prototype.
7. Identify the strongest opportunities for modern protocol acceleration.
8. Prepare a concrete, recoverable physical experiment.

Do not spend equal effort on every campaign. Prioritise evidence-supported leads. Do not start
another indefinite statistical-learning or generic benchmarking investigation.

## 9. Success levels

| Level | Criterion |
|---:|---|
| 1 | Established native IPv6 capability: a useful IPv6 operation is physically executable. |
| 2 | Recovered native IPv6 capability: silicon capability is exposed that stock EdgeOS does not use. |
| 3 | Extended native IPv6 capability: an additional modern IPv6 operation is accelerated. |
| 4 | Novel composition: primitives combine into a useful IPv6 capability not represented by existing driver abstractions. |
| 5 | Alternative programming model: practical management of hardware IPv6 state from modern routing/policy control planes. |

No level is claimed without corresponding evidence. Success is not measured by IPv4 NAT throughput,
repository size or synthetic inference accuracy.

## 10. Deliverables

The authoritative task/artifact map is `spec/phase4a/traceability.md`. The primary outputs are:

- a reconciled six-claim evidence report;
- a source-pinned IPv6 FOE architecture and implementation map;
- 3T/5T, proactive-state, extension-header and composition analyses;
- an offline IPv6 codec and intent prototype with no hardware backend;
- operation-level SRv6, EVPN/VXLAN and SADR memos;
- observability, multicast and QoS findings;
- a ranked IPv6-specific ledger;
- an IPv6-native R1 proposal and a recoverable R3 proposal;
- a coexistence/recovery assessment, independent review, audit and public PR.

## 11. What would falsify the programme

- A lawful EdgeOS 3.0.1 artifact showing no IPv6 offload path and no compatible silicon path.
- A controlled experiment showing the MT7621 parser rejects all IPv6 classes the driver would offload.
- Evidence that the V1 IPv6 entry is an upstream-only software construct with no hardware lookup.
- Evidence that proactive entries are always overwritten, ignored or aged before use.
- A hardware erratum that makes IPv6 flow state unsafe on MT7621.

A falsified hypothesis is a valid result and must be preserved.
