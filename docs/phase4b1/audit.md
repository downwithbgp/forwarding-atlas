# Phase IV-B.1 qualification audit

**Date:** 2026-12-07
**Branch:** `phase4b/hardware-reclamation`
**Base:** Phase IV-B `8bdbfec` (PR #5, open/unmerged)
**Scope:** ACL evidence recovery and IPv6 hardware classification, offline. No live register, table,
SRAM, classifier, module, firmware or router access.

## 1. Artifacts

| Artifact | Status |
|---|---|
| `spec/phase4b1/requirements.md`, `design.md`, `tasks.md`, `traceability.md` | complete |
| `research/hardware-reclamation/acl-rfc-recovery.md` | complete; RFC/follow-up/v2 pinned |
| `research/hardware-reclamation/acl-utility-lineage.md` | complete; Ralink/MediaTek lineage |
| `research/hardware-reclamation/acl-architecture.md` | complete; atlas and MT7621 applicability |
| `research/hardware-reclamation/acl-ipv6-grammar.md` | complete; frame-form matrix |
| `research/hardware-reclamation/acl-offline-model.md` | complete; codec/limits |
| `research/hardware-reclamation/acl-policy-compilation.md` | complete; sharing/cost examples |
| `research/hardware-reclamation/acl-ppe-composition.md` | complete; candidate matrix |
| `research/hardware-reclamation/foe-boundary.md` | complete; arithmetic/maintainer question |
| `research/hardware-reclamation/mt7530-acl.md` | updated to the Phase IV-B.1 evidence position |
| `research/hardware-reclamation/ledger.yaml` | schema-validated, 12 resources |
| `research/silicon-discovery/source-corpus.yaml` | 7 new pinned sources; gaps preserved |
| `tools/acl_codec.py`, `acl_policy.py`, `foe_boundary.py` | offline only; no hardware backend |
| `tests/test_acl_codec.py`, `test_acl_policy.py`, `test_foe_boundary.py`, `test_phase4b1_data.py` | 47 tests |
| `experiments/hardware/proposed/acl-ipv6-classification.md` | proposal only; not executed |
| `docs/phase4b1/review.md`, `continuation.md` | review disposition and handoff |

## 2. Checks

| Check | Result |
|---|---|
| Phase IV-B.1 codec/policy/boundary tests | **42 passed** (23 codec + 12 policy + 7 boundary) |
| Phase IV-B.1 data/artifact tests | **5 passed** |
| Focused final gate (new tests + Phase IV-B data + FOE codec + docs + manuscript) | **91 passed** |
| Full `pytest -q` | **372 collected, 5 skipped, exit 0** |
| `ruff check .` | clean |
| `ruff format --check .` | 229 files already formatted |
| `git diff --check` | clean |
| `forwarding-atlas validate-data` (project venv) | **36 artifacts validated** |
| Manuscript build (`latexmk -pdf`) | `main.pdf` up to date, exit 0 |
| Manuscript text/honesty tests | 11 passed (included in the focused gate) |
| Documentation links / sensitive-token scan | 3 passed (included in the focused gate) |
| Signatures | qualification and handoff commits SSH-signed (verified after commit) |
| Live action | **none** |

The full-suite log is the detached run recorded during this session; the five skip markers are the
project's existing privileged/network-namespace and environment-dependent tests, not skipped
Phase IV-B.1 tests.

## 3. Deliverable traceability

| Mission deliverable | Artifact |
|---|---|
| 1. Recovered and pinned RFC evidence | [`acl-rfc-recovery.md`](../../research/hardware-reclamation/acl-rfc-recovery.md), source-corpus entries |
| 2. Historical switch utility lineage | [`acl-utility-lineage.md`](../../research/hardware-reclamation/acl-utility-lineage.md) |
| 3. MT7621-specific applicability assessment | [`acl-architecture.md`](../../research/hardware-reclamation/acl-architecture.md), [`mt7530-acl.md`](../../research/hardware-reclamation/mt7530-acl.md) |
| 4. ACL register and table atlas | [`acl-architecture.md`](../../research/hardware-reclamation/acl-architecture.md) §2 |
| 5. IPv6 hardware classification grammar | [`acl-ipv6-grammar.md`](../../research/hardware-reclamation/acl-ipv6-grammar.md) |
| 6. Offline ACL representation | [`acl-offline-model.md`](../../research/hardware-reclamation/acl-offline-model.md), [`tools/acl_codec.py`](../../tools/acl_codec.py), [`tests/test_acl_codec.py`](../../tests/test_acl_codec.py) |
| 7. Resource-constrained IPv6 policy examples | [`acl-policy-compilation.md`](../../research/hardware-reclamation/acl-policy-compilation.md), [`tools/acl_policy.py`](../../tools/acl_policy.py) |
| 8. Pattern-sharing feasibility/cost | [`acl-policy-compilation.md`](../../research/hardware-reclamation/acl-policy-compilation.md) §4 |
| 9. ACL/PPE composition assessment | [`acl-ppe-composition.md`](../../research/hardware-reclamation/acl-ppe-composition.md) |
| 10. FOE boundary-reservation investigation | [`foe-boundary.md`](../../research/hardware-reclamation/foe-boundary.md), [`tools/foe_boundary.py`](../../tools/foe_boundary.py), [`tests/test_foe_boundary.py`](../../tests/test_foe_boundary.py) |
| 11. Narrow future physical ACL experiment | [`acl-ipv6-classification.md`](../../experiments/hardware/proposed/acl-ipv6-classification.md) |
| 12. Updated reclamation ledger | [`ledger.yaml`](../../research/hardware-reclamation/ledger.yaml), [`source-corpus.yaml`](../../research/silicon-discovery/source-corpus.yaml) |
| 13. Independent review and regression | [`review.md`](review.md), this audit |

## 4. Safety and coexistence

- No router contact, register/table read or write, SRAM access, module load, firmware change,
  classifier installation, table reallocation or configuration change.
- No utility was executed; no indirect ACL table read was attempted.
- D2/H7-P and the other concurrent-project restrictions remain recorded blockers. No recovery marker
  was cleared.
- No hardware was purchased and no restricted manufacturer material was obtained or redistributed.
- PR #5 is updated but **not merged**.

## 5. Publication state

The branch remains stacked on Phase IV-A `phase4a/native-ipv6-silicon`; PR #5 is open/unmerged. The
qualification commit is recorded in the continuation record and PR body after the commit. The
follow-up handoff commit records that hash; final HEAD is in PR #5.
