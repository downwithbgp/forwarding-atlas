# Phase IV-B.2 qualification audit

**Date:** 2026-12-07
**Branch:** `phase4b/hardware-reclamation`
**Base:** Phase IV-B.1 `1402dd2`
**Scope:** Experimental admission and hardware readiness, offline. No router contact, register/table
access, module load, configuration change, ACL install or FOE write.

## 1. Artifacts

| Artifact | Status |
|---|---|
| `spec/phase4b2/` | requirements, design, tasks, traceability |
| `docs/phase4b2/review.md` | independent review and dispositions |
| `docs/phase4b2/foe-inquiry.md` | recipient table and draft; not sent |
| `docs/phase4b2/readiness.md` | blockers, D2/H7-P, single-device, equipment |
| `docs/phase4b2/campaign-ranking.md` | A–E ranking and recommendation |
| `docs/phase4b2/pr-integration.md` | merge-order plan; no merge |
| `experiments/hardware/proposed/acl-ipv6-classification.md` | corrected blocked readiness draft |
| FOE memo/tool, architecture, mask/64-bit caveats | corrected per review |
| `tests/test_phase4b2_data.py` | artifact/readiness assertions |

## 2. Checks

| Check | Result |
|---|---|
| Full `pytest -q` | **381 collected, 5 skipped, exit 0** |
| Phase IV-B.2 targeted gate | **42 passed** (7 data + 8 FOE + 24 codec + 3 docs) |
| `ruff check .` | clean |
| `ruff format --check .` | 240 files formatted |
| `git diff --check` | clean |
| `forwarding-atlas validate-data` | 36 artifacts |
| Manuscript text tests | included in the full suite |
| Independent review | fresh read-only subagent `sa_20261207_182425_000000000_8c28447b2a59`; 47 Phase IV-B.1 tests re-run; four blocking findings corrected |
| Signatures | qualification/handoff commits SSH-signed (verified after commit) |

## 3. Review disposition summary

- **Blocking fixed:** A1 target driver (vendor vs DSA), A4 counter readout, A5 null-result logic,
  C1 mask/selection-entry attribution.
- **Should-fix fixed:** A2 recovery, A3 footprint/action, A6 interrupt, A7 FDB/default, A8 vendor
  ioctl hazard, B1 64-bit generalisation, F1/F2/F4 FOE citation/geometry, G1 vendor VTCR, G3 quote,
  H1/H2 references.
- **Deferred model-only:** E1/E2/E3/E5 action/counter/meter cost assumptions, C2 zero-bitmap
  semantics, D1–D5 codec nits. No hardware claim depends on them; no policy is installed.

## 4. Safety and state

- No physical action, network scan, lock acquisition, coordination-file modification, email send or
  upstream patch.
- D2 remains `RECOVERY_REQUIRED` as last observed; H7-P remains fail-closed. No closure record was
  found; no authorization inferred.
- PR #5 is open and unmerged. PRs #2–#5 remain unmerged.

## 5. Publication state

Phase IV-B.2 is committed on the existing branch and PR #5 is updated; the final head is recorded in
the continuation record and PR body. No merge is performed.
