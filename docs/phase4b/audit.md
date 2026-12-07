# Phase IV-B qualification audit

**Date:** 2026-12-07
**Branch:** `phase4b/hardware-reclamation`
**Base:** Phase IV-A `de5d3bf` (PR #4, open/unmerged)
**Scope:** Hardware Resource Reclamation campaign, offline. No live register/SRAM access, table
reallocation, remapping or configuration change.

## 1. Artifacts

| Artifact | Status |
|---|---|
| `research/hardware-reclamation/charter.md` | complete |
| `research/hardware-reclamation/mt7530-acl.md` | complete; RFC/comparator details UNKNOWN |
| `research/hardware-reclamation/foe-capacity.md` | complete; shared-table arithmetic |
| `research/hardware-reclamation/pse-sram.md` | complete; U-Boot evidence, size/ownership UNKNOWN |
| `research/hardware-reclamation/hardware-aware-ipv6-addressing.md` | complete; hypothesis |
| `research/hardware-reclamation/ledger.yaml` | schema-validated, 8 resources |
| `schemas/hardware-reclamation.schema.json` | includes experiment_risk |
| `tests/test_phase4b_data.py` | schema/ID/source/verification tests |
| `docs/phase4b/review.md` | independent review disposition |
| `docs/phase4b/continuation.md` | handoff |

## 2. Checks

| Check | Result |
|---|---|
| Phase IV-B targeted gate | 49 tests passed |
| Full `pytest -q` | 325 collected, 5 skipped, exit 0 |
| `ruff check .` | clean |
| `ruff format --check .` | 204 files formatted |
| `git diff --check` | clean |
| `forwarding-atlas validate-data` | 36 artifacts validated |
| Manuscript build | successful |
| Documentation links | covered by `tests/test_docs.py`; clean |
| Publication grep | no host paths/private IPv4 in Phase IV-B artifacts |
| Signatures | all Phase IV-B commits SSH-signed |

## 3. Deliverable traceability

| Requirement | Artifact |
|---|---|
| MT7530 ACL investigation | `research/hardware-reclamation/mt7530-acl.md`, HR-001/HR-002 |
| FOE capacity/reclamation | `research/hardware-reclamation/foe-capacity.md`, HR-003/HR-004/HR-008 |
| PSE SRAM | `research/hardware-reclamation/pse-sram.md`, HR-005/HR-006 |
| Hardware-aware IPv6 addressing | `research/hardware-reclamation/hardware-aware-ipv6-addressing.md`, HR-007 |
| Reclamation ledger | `research/hardware-reclamation/ledger.yaml` |
| Unknowns/evidence discipline | ledger + memos |
| Offline-only safety | charter + no live action |
| PR | stacked on Phase IV-A; unmerged |

## 4. Safety

No router contact, register/SRAM access, memory remapping, table reallocation, classifier install or
configuration change. D2/H7-P remain recorded blockers. No sibling project modified.

## 5. Publication state

Branch ready to push after this qualification commit. PR stacked on `phase4a/native-ipv6-silicon`,
base `phase4a/native-ipv6-silicon`; not merged. PR #4 remains open/unmerged.
