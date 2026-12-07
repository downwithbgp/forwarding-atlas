# Ranked native IPv6 capability candidates

## Phase V-A.1 corrected ranking

The prior candidate B (CPU IPv6 field-write patch) is **withdrawn**: the absence of CPU
writes is expected hardware ownership, not evidence of zero fields. The ranking below
separates the prerequisite verification from the capability opportunities.

| Rank | ID | Candidate | Class | Confidence | Risk |
|---:|---|---|---|---|---|
| — | B | Complete IPv6 L4 population (withdrawn) | B — software restriction | contradicted by hardware-owned keys | — |
| 0 | B2 | Verify hardware-owned IPv6 keys | A — ownership verification | high architecture, medium exact | R3 lab |
| 1 | A | MT7530 ACL reclamation for IPv6 service classification | A — dormant capability | medium (access path), low (IPv6 grammar) | R3 |
| 2 | FL | IPv6 flow-label hash mode (`BIT_IPV6_HASH_FLAB`) | E — undocumented mode | medium | R3/R4 lab |
| 3 | 3T | IPv6 three-tuple route | B/A — conditional capability | low-medium | R3 lab |
| 4 | P | Precomputed intent + hardware-triggered binding | C — alternative model | medium (architecture), low (write path) | R3/R4 |
| 5 | C | Direct proactive FOE programming | C — alternative model | low | R4 |
| 6 | D | ACL + FOE composition for IPv6 service/tenant steering | D — novel composition | low-medium | R3/R4 |
| — | F | Rejected leads | F | — | — |

## B — withdrawn: complete IPv6 L4 population

**Status: withdrawn.** The prior hypothesis assumed `sport/dport/prot` were zero
because the CPU never wrote them. Phase V-A.1 evidence contradicts that:

- Hardware creates the UNBIND entry and reports its index on
  `HIT_UNBIND_RATE_REACH`; the CPU binds the same entry.
- Neither the shipping `PpeFillInL4Info` nor the historical `FoeBindToPpe` writes IPv6
  ports/protocol; the historical code is a direct CPU-binding implementation.
- Upstream `c4f033d9` states hardware performs flow detection/entry creation and
  software supplies egress routing.
- The CPU never clears the entry or replaces the key fields.

A CPU field-write patch would overwrite hardware-owned keys, disturb hash/collision
state, or be a no-op. **Do not implement it.** The exact field values remain a physical
observation question.

## B2 — verify hardware-owned IPv6 keys (prerequisite)

**Mechanism.** Capture the 80-byte UNBIND entry at `HIT_UNBIND_RATE_REACH` before the
CPU bind, and again after `PpeSetEntryBind`; compare addresses, ports, protocol,
flow-label mode and state.

**Evidence.** `lifecycle.md` and its field-ownership matrix; upstream commit
`c4f033d9`; historical and shipping bind paths.

**Disposition.** This is a verification task, not a hardware capability. If the raw entry
shows exact equality between the controlled ingress keys and the observed fields, and the
bind preserves them, B2 is supported and B is closed. If the hardware-created entry's raw
key fields are exactly zero, revisit B1; the absence of CPU writes alone is not that
observation. No production instrumentation.

## A — MT7530 ACL reclamation

**Mechanism.** Use the MT7530 ACL pattern/mask/action tables through the existing
VTCR path to classify IPv6 service/tenant identifiers and select a hardware action.

**Evidence.** `/sbin/switch` exposes `acl etype`, `acl dip`, `acl port`, `acl L4`
commands. `fe_do_ioctl` implements `RAETH_MII_READ/WRITE` and `RAETH_SW_IOCTL`;
`mt7530_mdio_w32/r32` reach `_mt7620_mii_write/read`; the kernel polls VTCR 0x90 and
prints `ACL table busy - timeout` (string present in vmlinux). The MT7530 driver's
`mt7530_vtcr` has no VTCR-specific lock.

**Existing software behavior.** EdgeOS configuration does not install ACL rules. The
HNAT ACL policy code (`acl_policy.c`) is excluded by `CONFIG_HNAT_V2=y`. The utility is
a manual, IPv4-oriented interface.

**Potential hardware behavior.** The ACL block can match EtherType/address/L4 fields
and apply drop/forward/priority/meter/counter actions. The Phase IV grammar includes an
IPv6-header offset type, but the shipping utility does not expose it.

**Competing explanations.** The MT7621 ACL capacity/comparator width is unknown; the
utility may be a generic MT7530 build that does not work on MT7621; IPv6 address
matching may not be supported by the utility; precedence/action combination is
unknown.

**Native IPv6 application.** Recognize IPv6 service/tenant IDs (EtherType, next header,
address prefix, flow label) and steer/drop/rate without per-packet CPU execution.

**Required intervention.** An original ACL rule installer using the existing ioctl/MII
path, or a source-compatible kernel helper. Start with readback-only table tests in a
lab; no production.

**Correctness constraints.** VTCR sequence atomicity (add a lock or serialize in
userspace); rule precedence; action semantics; IPv6 header offset type; table
capacity; counter ownership.

**Expected hardware benefit.** Hardware classification and steering for IPv6 services,
independent of the FOE/conntrack path.

**Falsification.** ACL write/readback mismatch; no classification effect; table
corruption or VTCR timeout; IPv6 rules rejected by the hardware.

## E — IPv6 flow-label hash mode

**Mechanism.** Set `BIT_IPV6_HASH_FLAB` (1<<18) in `PPE_FLOW_SET` to use the IPv6
flow label instead of transport source/destination ports as the **hash input** for
5T/6RD flows. The diagnostic code reinterprets the 32-bit ports field as
`(sport << 16 | dport) & 0xFFFFF` when the bit is set. Whether the hardware also
changes lookup matching is unresolved.

**Evidence.** `frame_engine.h` defines the bit and its comment; `PpeSetFoeEbl`
comments it out and enables `BIT_IPV6_HASH_GREK` instead. The historical HNAT v2
implementation also disables it. The shipping binary's `PPE_FLOW_SET` value
`0x1a007700` does not include bit 18. `foe_fdb.c` and `hwnat_ioctl.c` carry the
flow-label diagnostic interpretation.

**Existing behavior.** The bit is disabled; IPv6 flows hash on the hardware-owned
ports/addresses. The flow label contributes only the top nibble to `iblk2.dscp`.

**Potential behavior.** Flow-label-aware ECMP/service differentiation for 5T/6RD.
It is not established as transport-independent forwarding: the 5T/6RD parser still
depends on TCP/UDP, and ESP/extension headers have separate exception reasons.

**Competing explanations.** Hash-only selector vs lookup-key replacement; MT7621
silicon support; interaction with `BIT_IPV6_HASH_GREK`; zero/untrusted labels.

**Required intervention.** Lab-only bit experiment with controlled labels; no
production change.

**Falsification.** No hash/entry change; 5T bind failures; labels do not affect
distribution; lookup mismatch under the enabled mode.

## 3T — IPv6 three-tuple route

**Mechanism.** Address + protocol-based hardware route entry (no ports).

**Evidence.** The 80-byte 3T format and `BIT_IPV6_3T_ROUTE_EN`; `PpeFillInL3Info` writes
addresses/DSCP but not `prot`; `PpeFillInL4Info` is a no-op.

**Existing behavior.** Software parser assigns 3T to non-TCP/UDP/IPIP packets, but
hardware may report `HAS_OPTION_HEADER` or `IPV6_5T_6RD_WITHOUT_TCP_UDP` instead of
creating a usable 3T entry. Software classification is not hardware acceptance.

**Potential behavior.** Hardware forwarding for non-TCP/UDP packets without extension
headers (e.g. selected ICMPv6), if the hardware creates the 3T key.

**Competing explanations.** Extension headers are exceptions; non-TCP/UDP may be an
exception or a 3T fallback; `prot` ownership is hardware.

**Required intervention.** Lab observation of CPU reason and pre-bind entry for
ICMPv6, Hop-by-Hop, Fragment Header and ESP.

**Falsification.** `HAS_OPTION_HEADER`/no entry for the tested packet; no 3T BIND entry.

## P — Precomputed intent with hardware-triggered binding

**Mechanism.** Precompute software forwarding intent (L2/action/queue/policy) for a
known IPv6 service/tenant; let hardware create the lookup keys and trigger binding at
its rate threshold.

**Evidence.** Upstream `c4f033d9` shows hardware flow detection/creation and software
egress routing; the shipping CPU already binds hardware-created entries.

**Existing behavior.** Shipping binds reactively on `HIT_UNBIND_RATE_REACH`; it does
not precompute per-service intent.

**Potential behavior.** Proactive IPv6 service policy without direct table writes.

**Competing explanations.** Hardware collision/aging ownership; binding threshold;
software bookkeeping; whether the hardware honors the intent.

**Required intervention.** Model 2 design and lab verification; do not implement a
direct table writer.

**Falsification.** Hardware ignores/evicts the intent; no binding at the expected
threshold; action fields not applied.

## C — Proactive IPv6 FOE programming

**Mechanism.** Build 80-byte IPv6 3T/5T entries offline and install them through a
controlled write path, independent of reactive conntrack.

**Evidence.** The 80-byte layout, type field, table base and reservation scheme are
recovered. `tools/shipping_foe.py` encodes/decodes the entries without hardware access.

**Existing behavior.** Hardware creates entries on flow detection; the CPU binds the
hardware-selected entry. There is no proactive userspace writer in the shipping
software.

**Potential behavior.** Pre-programmed IPv6 flows for known service chains; requires
hardware bind/aging semantics.

**Competing explanations.** Hardware may require the bind state/timestamp and may age
out or reject static entries; the write path is not authorized.

**Required intervention.** A lab-only write backend and a recovery plan; R3/R4.

**Falsification.** Entries age out or are ignored; no hit; table corruption.

## D — ACL + FOE composition

**Mechanism.** Use the ACL block to recognize an IPv6 service/tenant ID and select a
FOE entry/queue/port action, combining classification with the flow table.

**Evidence.** ACL access path (A) and FOE `iblk2.qid`/`port_ag` fields are present.

**Existing behavior.** No shipping code composes them; ACL and FOE are separate.

**Potential behavior.** Hardware service chaining without per-packet CPU.

**Competing explanations.** The ACL action set may not select a FOE entry; IPv6 ACL
grammar is not exposed by the shipping utility; composition may require undocumented
fields.

**Required intervention.** Both A and C; high risk; later.

**Falsification.** ACL cannot select the desired action; FOE ignores the selected
entry; no end-to-end service path.

## F — Rejected leads

- **"The historical `mtk_offload.c` AF_INET6 rejection is shipping behavior."**
  Rejected: the shipping binary/source is `net/nat/hw_nat`, which parses IPv6.
- **"The HNAT ACL policy engine is present."** Rejected: `CONFIG_HNAT_V2=y` excludes
  `acl_policy.c`/`acl_ioctl.c` from the build.
- **"IPv6 acceleration is absent."** Rejected at the code level: the parser, packet
  types and entry construction are present. Functional 5T requires physical
  confirmation; the earlier L4-gap inference is withdrawn.
- **"An 80-byte entry proves IPv6 5T works."** Rejected: format presence is not
  hardware execution; the hardware owns the keys and exact values require observation.
- **"The CPU must write IPv6 ports/protocol."** Rejected by the hardware-owned model;
  the field-write patch is withdrawn.
- **"The missing 115 is a shipping workaround."** Rejected: the shipping list is
  identical to the upstream list; no 115 handling exists.

## Recommendation

Start with B2 verification: a lab pre/post-bind snapshot of a hardware-created UNBIND
entry. Do not implement the withdrawn CPU field-write patch. Keep A (MT7530 ACL) as
the concrete dormant-resource track, evaluate FL (flow-label hash mode) as a low-cost
lab experiment, and treat 3T and P as verification/design follow-ups. Direct proactive
FOE programming (C) remains high-risk; models 2/3 are the plausible proactive path.
