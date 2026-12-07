# Ranked native IPv6 capability candidates

## Ranking

| Rank | ID | Candidate | Class | Confidence | Risk |
|---:|---|---|---|---|---|
| 1 | B | Complete IPv6 L4 population in the vendor HNAT driver | B — software restriction | high (source + binary) | R2 offline / R3 lab |
| 2 | A | MT7530 ACL reclamation for IPv6 service classification | A — dormant capability | medium (access path), low (IPv6 grammar) | R3 |
| 3 | E | Enable IPv6 flow-label hashing (`BIT_IPV6_HASH_FLAB`) | E — undocumented mode | medium | R2 lab |
| 4 | C | Proactive IPv6 FOE entry programming (offline codec first) | C — alternative model | medium (format), low (write path) | R3/R4 |
| 5 | D | ACL + FOE composition for IPv6 service/tenant steering | D — novel composition | low-medium | R3/R4 |
| — | F | Rejected leads | F | — | — |

The first three are investigated in depth; C/D are scoped as follow-ups.

## B — Complete IPv6 L4 population

**Mechanism.** In `PpeFillInL4Info`, add IPv6 branches that write
`ipv6_5t_route.dport/sport` from `PpeParseResult.uh/th` for `IPV6_5T_ROUTE`; in
`PpeFillInL3Info`, write `ipv6_3t_route.prot = ip6h->nexthdr` for `IPV6_3T_ROUTE`.
The parser already extracts the values; the entry struct already has the fields.

**Evidence.** `PpeParseLayerInfo` copies TCP/UDP source/dest into
`PpeParseResult.th/uh` at source lines 1315-1323/1347-1355. The 80-byte
`_ipv6_5t_route` has `dport`/`sport` at 0x24; `_ipv6_3t_route` has `prot` at 0x24.
No assignment to `ipv6_5t_route.sport/dport` or `ipv6_3t_route.prot` exists anywhere
in `net/nat/hw_nat`; the fields are only read by dump/ioctl code. The binary's
`PpeFillInL4Info` has no IPv6 branch.

**Existing software behavior.** A 5T entry carries valid IPv6 addresses, L2 fields
and type, but zero ports. A 3T entry carries a zero protocol. The hardware may treat
the zero fields as wildcards, as a specific flow, or as an invalid entry; this is not
established.

**Potential hardware behavior.** If the PPE matches the 5T fields, the completed entry
would distinguish flows between the same address pair and enable native IPv6 5-tuple
hardware forwarding. If the hardware ignores those fields for IPv6, the change is
harmless but does not unlock 5T.

**Competing explanations.** (a) The omission is an incomplete software path; (b) the
hardware intentionally ignores ports/protocol for IPv6 route entries; (c) another
component (firmware/microcode) fills the fields; (d) IPv6 5T is vestigial and only 3T
is usable. No evidence supports (c); (b)/(d) require a lab test.

**Native IPv6 application.** Functional native IPv6 5-tuple forwarding; per-flow
service differentiation; hardware accounting per flow.

**Required intervention.** A source-compatible experimental driver extension, built
off-device, then tested on a recoverable lab ER-X. No live driver installation or
production mutation in this phase.

**Correctness constraints.** Port byte order; 5T vs 3T view overlap at 0x24; extension
headers (currently downgraded to 3T); IPv6 fragments; multicast; flow-label hashing
(disabled); the 4500/4500 UDP exception is IPv4-only.

**Expected hardware benefit.** The smallest change with the largest chance of turning
the existing IPv6 parser/entry format into actual 5T hardware execution.

**Falsification.** After a lab patch, the entry readback still shows zero ports; the
PPE reports no hit/bind for the flow; traffic falls back to CPU; or the hardware
drops/misroutes the flow. Any of these rejects the "incomplete software" explanation.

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

## E — IPv6 flow-label hashing

**Mechanism.** Set `BIT_IPV6_HASH_FLAB` (1<<18) in `PPE_FLOW_SET` so IPv6 5T/6RD
flows hash on the flow label instead of source/destination ports.

**Evidence.** `frame_engine.h` defines the bit; `PpeSetFoeEbl` comments it out and
enables `BIT_IPV6_HASH_GREK` instead. The shipping binary's `PPE_FLOW_SET` value
`0x1a007700` does not include bit 18.

**Existing behavior.** IPv6 flows hash on ports (when populated) or on the available
addresses; the flow label is copied to `iblk2.dscp` only partially (traffic class and
top flow-label nibble).

**Potential behavior.** Flow-label-based ECMP/service differentiation; useful for
SRv6/EVPN-style identification if the label is meaningful. Flow labels are often zero,
so the benefit is deployment-dependent.

**Competing explanations.** The bit may be unimplemented on MT7621; enabling it may
break 5T hashing; the flow label may not be stable.

**Required intervention.** One-bit lab experiment; no production.

**Falsification.** No hash change; no traffic distribution change; 5T bind failures.

## C — Proactive IPv6 FOE programming

**Mechanism.** Build 80-byte IPv6 3T/5T entries offline and install them through a
controlled write path, independent of reactive conntrack.

**Evidence.** The 80-byte layout, type field, table base and reservation scheme are
recovered. `tools/shipping_foe.py` encodes/decodes the entries without hardware access.

**Existing behavior.** The driver builds entries reactively from `PpeTxHandler`; there
is no proactive userspace writer in the shipping software.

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
  types and entry construction are present. Functional 5T is unproven because of the
  L4 gap.
- **"An 80-byte entry proves IPv6 5T works."** Rejected: format presence is not
  hardware execution; the ports are zero.
- **"The missing 115 is a shipping workaround."** Rejected: the shipping list is
  identical to the upstream list; no 115 handling exists.

## Recommendation

Pursue B first. It is the smallest, best-evidenced change that could convert existing
IPv6 parsing into actual 5T hardware execution. Keep A as the second track for
classification-based IPv6 services. Treat E as a low-cost lab experiment and C/D as
later work requiring a write path.
