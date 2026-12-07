# Phase IV-B continuation record

> **Phase IV-B.1 update:** the missing ACL RFC was recovered; see
> [`../phase4b1/continuation.md`](../phase4b1/continuation.md). The next-action item to retrieve it
> is resolved; the hardware-verification item remains.

**Purpose:** Durable handoff for the Hardware Resource Reclamation campaign.

## 1. Position

- Branch: `phase4b/hardware-reclamation`
- Base: Phase IV-A `de5d3bf` (PR #4, open/unmerged)
- Phase III: `664cc39` (PR #3, open/unmerged)
- Phase II-C: `69386b4` (PR #2, open/unmerged)
- Working tree: qualification commit to follow; no live action

## 2. Completed workstreams

| Workstream | Artifact |
|---|---|
| Charter/spec | `research/hardware-reclamation/charter.md`, `spec/phase4b/` |
| MT7530 ACL | `research/hardware-reclamation/mt7530-acl.md` |
| FOE capacity | `research/hardware-reclamation/foe-capacity.md` |
| PSE SRAM | `research/hardware-reclamation/pse-sram.md` |
| Hardware-aware addressing | `research/hardware-reclamation/hardware-aware-ipv6-addressing.md` |
| Ledger/schema/tests | `research/hardware-reclamation/ledger.yaml`, `schemas/hardware-reclamation.schema.json`, `tests/test_phase4b_data.py` |
| Review/audit | `docs/phase4b/review.md`, `audit.md` |

## 3. Principal findings

1. MT7530 ACL: only `MT7530_VAWD1` (vlan/ACL write data) and an ACL IRQ line are established in
   mainline/downstream sources; the RFC's comparator/offset/action model was not retrieved. No TCAM
   assumption.
2. FOE capacity: one shared table/hash/cache for IPv4 and IPv6; 16K×80 B or 4K×64 B; boundary
   reservation 896–1,024 (unresolved); no per-family quota or IPv6-only table.
3. PSE SRAM: U-Boot resets/enables a PSE RAM block and defines FE SRAM bases; size, ownership,
   addressability and reclaimability remain UNKNOWN.
4. Hardware-aware IPv6 addressing: a word-aligned service/tenant/instance grammar is a hypothesis
   dependent on unverified ACL semantics.
5. No live action; all resources remain hypotheses/source-derived, not verified capabilities.

## 4. Next actions

1. Retrieve the MT7530 RFC/datasheet; confirm comparator/offset/rule/action semantics.
2. Obtain a lawful PSE SRAM/OpenOCD memory map; establish ownership/forwarding use.
3. Establish actual EdgeOS table/entry/cache configuration.
4. Build an offline ACL/address-rule model; only a separately authorized R3/R4 test on a recoverable
   platform may install rules or remap memory.
5. Do not merge PRs #2/#3/#4/#5 without owner approval.

## 5. Checkpoint

- All Phase IV-B commits SSH-signed.
- Full regression/audit recorded in `docs/phase4b/audit.md`.
- No live contact, register/SRAM access, table reallocation, module load or configuration change.
