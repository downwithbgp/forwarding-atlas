# MT7530 ACL engine — Phase IV-B.1 update

**Status:** Source recovery complete; physical verification still absent. This memo supersedes the
Phase IV-B assessment, which was written before the RFC was retrieved. The detailed evidence is in
the Phase IV-B.1 documents listed below.

## 1. What changed

The 2021-07-28 RFC, its follow-up and the superseding v2 series are now pinned, as are the Ralink
and MediaTek switch-utility lineages. The ACL block is no longer an unretrieved lead:

| Topic | Document |
|---|---|
| RFC identity, patch fields, supersession | [`acl-rfc-recovery.md`](acl-rfc-recovery.md) |
| Utility lineage and capability matrix | [`acl-utility-lineage.md`](acl-utility-lineage.md) |
| Register/table atlas and MT7621 applicability | [`acl-architecture.md`](acl-architecture.md) |
| IPv6 grammar and frame-form matrix | [`acl-ipv6-grammar.md`](acl-ipv6-grammar.md) |
| Offline entry model/codec | [`acl-offline-model.md`](acl-offline-model.md) |
| Resource-constrained policy analysis | [`acl-policy-compilation.md`](acl-policy-compilation.md) |
| ACL/PPE composition | [`acl-ppe-composition.md`](acl-ppe-composition.md) |

## 2. What the recovered sources establish

- The RFC defines VTCR functions 4/5 pattern, 8/9 mask and 10/11 action; 16-bit `BIT_CMP`/`CMP_PAT`
  halves; offset types including `MT7530_ACL_IPV6_HEADER`; per-port `PORT_ACL_EN`; and an action
  word with CPU/port forward, drop, priority, mirror, counter and VLAN/mangle fields.
- The Ralink `switch_gsw.c` is compiled for the MT7620/MT7621 path and implements pattern/mask/action
  writes, 16-bit masked compares, two-pattern IPv4 matches, port maps, drop, rate and trTCM.
- The MediaTek `switch_fun.c` exposes direct table writes with 64/32/32 (MT7530-class) and
  256/128/128 (MT7531-class) index limits.
- The RFC's demonstrated rule is an **unconditional CPU trap** (mask zero), not arbitrary IPv6
  classification. The RFC was superseded by a port-matrix/FID fix and is not merged upstream.

## 3. What remains unknown

- MT7621 pattern/mask/action capacities, comparator width, `CMP_SEL`, offset base and byte order.
- Rule precedence, simultaneous-rule combination, default behaviour and counter/meter ownership.
- Physical implementation (TCAM vs SRAM/masked match); no TCAM assumption is made.
- Whether the IPv6 offset type behaves as the working model assumes across VLAN tags, extension
  headers, fragments and encapsulation.
- Any physical execution on the owner's device.

## 4. Verdict

**SOURCE-DERIVED, not silicon-verified.** The ACL block is a credible IPv6 classification substrate
and the best remaining switch-side lead, but the hardware-verification blocker remains. The first
physical test is the counter-only proposal in
[`experiments/hardware/proposed/acl-ipv6-classification.md`](../../experiments/hardware/proposed/acl-ipv6-classification.md);
it is not authorised or executed.
