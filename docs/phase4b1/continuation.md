# Phase IV-B.1 continuation record

**Purpose:** Durable handoff for the ACL evidence recovery and IPv6 hardware-classification
increment.

## 1. Position

- Branch: `phase4b/hardware-reclamation`
- Base: Phase IV-B `8bdbfec` (PR #5, open/unmerged)
- Qualification commit: `b59716a` (signed); the handoff record is the following commit
- PR #5: updated with the Phase IV-B.1 deliverables; **not merged**
- No live action

## 2. Completed workstreams

| Workstream | Artifact |
|---|---|
| RFC/discussion/supersession pins | `research/hardware-reclamation/acl-rfc-recovery.md`, `source-corpus.yaml` |
| Utility lineage/capabilities | `research/hardware-reclamation/acl-utility-lineage.md` |
| Architecture/atlas/MT7621 applicability | `research/hardware-reclamation/acl-architecture.md` |
| IPv6 grammar/matrix | `research/hardware-reclamation/acl-ipv6-grammar.md` |
| Offline model/codec | `tools/acl_codec.py`, `research/hardware-reclamation/acl-offline-model.md` |
| Policy cost/sharing | `tools/acl_policy.py`, `research/hardware-reclamation/acl-policy-compilation.md` |
| ACL/PPE composition | `research/hardware-reclamation/acl-ppe-composition.md` |
| FOE boundary investigation | `tools/foe_boundary.py`, `research/hardware-reclamation/foe-boundary.md` |
| Experiment package | `experiments/hardware/proposed/acl-ipv6-classification.md` |
| Ledger/source reconciliation | `research/hardware-reclamation/ledger.yaml`, `research/silicon-discovery/source-corpus.yaml` |
| Review/audit | `docs/phase4b1/review.md`, `audit.md` |

## 3. Principal findings

1. **RFC recovered and pinned.** The 2021-07-28 patch defines VTCR functions 4/5 pattern, 8/9 mask
   and 10/11 action; 16-bit `BIT_CMP`/`CMP_PAT`; offset types including `MT7530_ACL_IPV6_HEADER`;
   per-port `PORT_ACL_EN`; and an action word with CPU/port forward, drop, priority, mirror, counter
   and VLAN/mangle fields. The demonstrated rule is an unconditional CPU trap (mask zero), not
   arbitrary IPv6 classification. The RFC was superseded by the author's port-matrix/FID fix and is
   not merged upstream. No TCAM claim.
2. **Utility lineage.** Ralink `switch_gsw.c` is compiled for the MT7620/MT7621 path and implements
   the same VTCR/VAWD pattern/mask/action/rate/trTCM tables. MediaTek `switch_fun.c` exposes direct
   table writes with 64/32/32 (MT7530-class) and 256/128/128 (MT7531-class) index limits. Neither
   establishes MT7621 capacity; no utility exercises IPv6 offset type 6.
3. **Architecture.** The source-scoped model is a 16-bit masked pattern, a 64-bit pattern-selection
   mask, a 64-bit action entry, 32-entry rate/trTCM tables and 8 counter indices. Rule precedence,
   simultaneous-rule combination, comparator width/`CMP_SEL`, byte order and physical implementation
   remain unknown.
4. **IPv6 grammar.** The fixed-header word map is precise, but untagged IPv6 classification is
   hypothetical; VLAN/double-tag/extension-header/fragment/encapsulation cases are unresolved or
   unsupported. SRv6 SID-function classification is distinct from endpoint execution.
5. **Offline model.** `tools/acl_codec.py` encodes/decodes the source-confirmed fields and preserves
   reserved bits. Under the recovered 64-bit entry, a 256-pattern table cannot be fully referenced;
   whether MT7531 uses bank/group selection or multiple mask entries is unresolved.
6. **Policy cost.** Eight /64 tenants cost 40 independent patterns vs 12 shared (70% savings);
   sixteen tenants cost 80 vs 20 (75% savings). MT7531's nominal 256 patterns do not help a naive
   16-tenant independent policy because rule 13 reaches pattern index 64.
7. **FOE boundary.** The source skip list is 7/128 = 896; contiguous 80-byte entries compute 8/128 =
   1,024 because entry 115 (9,200–9,279) crosses 9,216. No fixed base offset reproduces the source
   list; 115 is reachable through the vendor two-way hash path (current upstream writes the exact
   hash entry). The maintainer question is prepared; no bug assertion and no upstream patch.
8. **No live action.** No register, table, SRAM, classifier, module or router access. The experiment
   is a proposal only.

## 4. Next actions

1. Obtain an independent review when the review provider is reachable; two subagent attempts failed
   at the host boundary with TLS handshake timeouts. The direct review findings are recorded in
   `review.md`.
2. Establish MT7621 ACL capacity, comparator width/`CMP_SEL`, offset semantics and rule precedence on
   a recoverable platform under the experiment gate. Do not use the production ER-X.
3. Ask the FOE maintainer whether entry 115 is intentionally excluded; do not submit an upstream
   patch without the hardware constraint and review.
4. Do not merge PRs #2/#3/#4/#5 without owner approval.

## 5. Checkpoint

- All Phase IV-B.1 commits SSH-signed.
- Full regression/audit recorded in `docs/phase4b1/audit.md`.
- No live contact, register/SRAM/classifier/table access, module load or configuration change.
