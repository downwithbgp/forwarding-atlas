# Phase IV-B.1 tasks

## P4B1-T01 — Recover and pin the ACL RFC and supersession

- Retrieve the RFC from the primary LKML archive and the Openwall alternative.
- Retrieve the follow-up and the v2 cover letter that superseded the ACL approach.
- Record URLs, dates, SHA-256 hashes, patch blob indexes and provenance.
- Verification: hashes reproducible; no claim of merge or TCAM.

## P4B1-T02 — Recover the historical utility lineage

- Pin the Ralink `switch_gsw.c` and the MediaTek `switch_fun.c`/`switch_753x.c` sources.
- Trace repository licence/ancestry and chip-specific capacity conditions.
- Extract the ACL command/table encoding and the capability table.
- Verification: no utility execution; capacities labelled by source and chip class.

## P4B1-T03 — Reconstruct the ACL architecture

- Reconcile RFC register/command definitions with both utility lineages.
- Produce the register/table atlas and the candidate pipeline.
- Assess MT7621 applicability and distinguish all evidence scopes.
- Verification: no physical/T CAM claim; unknowns preserved.

## P4B1-T04 — Establish the IPv6 hardware grammar

- Map IPv6 fixed-header fields to 16-bit words and offset types.
- Build the frame-form capability matrix (untagged, VLAN, double-tag, extension headers, fragments,
  encapsulation).
- Distinguish address classification from SRv6 endpoint execution.
- Verification: every row labelled source-supported, hypothetical, unsupported or unresolved.

## P4B1-T05 — Build the offline ACL model and codec

- Implement pure encode/decode functions for pattern, mask/rule-selection and action entries.
- Preserve unknown/reserved bits; provide independent fixtures.
- Verification: roundtrip/property tests; no I/O or hardware access.

## P4B1-T06 — Build resource-constrained IPv6 policy examples

- Implement a configurable capacity/cost model.
- Compare independent, shared, word-aligned and conditional hierarchical strategies.
- Quantify pattern savings and guard costs.
- Verification: deterministic examples; every policy labelled.

## P4B1-T07 — Assess ACL/PPE composition

- Map ACL actions to the switch/CPU/GMAC/PPE path.
- Distinguish physical path from logical destination.
- Verification: no arbitrary recirculation or metadata-preservation assumption.

## P4B1-T08 — Investigate the FOE boundary reservation

- Pin the introducing commit and the exact code.
- Enumerate boundary-crossing entries offline.
- Test entry-115 reachability and prepare a maintainer question.
- Verification: arithmetic tests; no hardware access; no upstream patch.

## P4B1-T09 — Prepare the physical experiment package

- Define ownership, locking, preservation, controls, observations, falsification and recovery.
- Prefer a dedicated counter; port override/drop is separately authorised.
- Verification: offline package only; no execution.

## P4B1-T10 — Reconcile the ledger and source corpus

- Update HR-001/HR-002/HR-003/HR-008 and add ACL table resources as needed.
- Add pinned sources and remove resolved gaps; preserve hardware-verification gaps.
- Verification: schema/reference tests.

## P4B1-T11 — Review, qualify and update PR #5

- Independent review of the spec and final diff; fix findings.
- Run targeted and full regression, Ruff, data validation, manuscript and publication checks.
- Commit signed, push, update PR #5, do not merge.
- Verification: all checks green; no live action; PR unmerged.
