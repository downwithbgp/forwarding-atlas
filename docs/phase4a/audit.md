# Phase IV-A qualification audit

**Date:** 2026-12-07
**Branch:** `phase4a/native-ipv6-silicon`
**Base:** Phase III `664cc39` (PR #3, open/unmerged), itself based on `main` `e137f25`
**Scope:** Native IPv6 silicon exploration, offline. No router contact, register/FOE write, module
load, configuration change, firmware installation or physical experiment.

## 1. Regression and artifact checks

| Check | Result |
|---|---|
| Full `pytest -q` | 321 collected, 5 skipped, exit 0 |
| Post-review targeted gate | 64 tests passed |
| `ruff check .` | clean |
| `ruff format --check .` | 191 files formatted |
| `git diff --check` | clean |
| `forwarding-atlas validate-data` | 36 artifacts validated |
| Manuscript (`latexmk`) | successful |
| Documentation links | covered by `tests/test_docs.py`; clean |
| IPv6 codec | 3T/5T/6RD round trips, body/type mismatch, reserved fields, 5T port order, address words, IB2/L2 offsets |
| IPv6 intent | accepted 3T/5T, IPv4/NAT/mapped-address rejection, boolean rejection, static lifecycle, unknown egress, determinism, no-write backend |
| IPv6 ledger | schema, unique IDs/ranks, source and primitive references |
| Applicability | schema, claim scope, IPv6 features, source references |
| Experiment docs | R1/R3/coexistence present; Phase III campaign supersession pointer |

## 2. Provenance and publication audit

- All Phase IV-A commits are SSH-signed (`G`), including the qualification commit.
- Source pins are in `research/silicon-discovery/source-corpus.yaml`: Linux v5.19 and `817b2fdf`,
  OpenWrt `e3166643`, 22.03/23.05 patches, issues #6999/#10572, linux-mediatek 038380, vendor
  `kernel_e50`, and the firmware acquisition attempt.
- No proprietary firmware or vendor binary is committed. The EdgeOS 3.0.1 download returned HTML,
  not firmware; no firmware identity is claimed.
- No private IPv4 addresses, host paths, credentials, production identifiers or secret markers were
  found in the Phase IV-A artifacts.
- Documentation is CC BY 4.0; tools/tests are Apache-2.0; GPL source is cited/compared, not copied
  into the Apache-2.0 software tree.
- The Phase II-C branch (`69386b4`, PR #2) is unchanged and unmerged.
- The Phase III branch (`664cc39`, PR #3) is unchanged and unmerged.

## 3. Review disposition

Independent review recorded in `docs/phase4a/review.md`. All blocking and should-fix findings were
fixed: offload-version wording, claim-scope correction, applicability path, IB2 fixture, reserved
fields, independent address fixture, IPv4-mapped/boolean rejection, R1 cabling/offload baseline,
invalidation wording, claim-scope echo/timestamp and the duplicate heading.

## 4. Deliverable traceability

| # | Deliverable | Artifact |
|---:|---|---|
| 1 | Revised IPv6-native charter | `research/ipv6-native/charter.md` |
| 2 | Phase III closure / PR dependencies | `docs/phase4a/closure-and-dependencies.md` |
| 3 | Reconciled evidence report | `research/ipv6-native/evidence.md` |
| 4 | Silicon applicability matrix | `platforms/mediatek/mt7621/silicon-applicability.yaml` |
| 5 | Source-pinned implementation map | `research/ipv6-native/implementation-map.md` |
| 6 | IPv6 FOE format/lifecycle | `platforms/mediatek/mt7621/ipv6-foe.md` |
| 7 | 3T vs 5T analysis | `research/ipv6-native/three-tuple-vs-five-tuple.md` |
| 8 | Parser/extension-header matrix | `research/ipv6-native/extension-headers.md` |
| 9 | Proactive-state feasibility | `research/ipv6-native/proactive-state.md` |
| 10 | Offline prototype | `tools/foe_codec.py`, `tools/ipv6_intent.py` |
| 11 | Modern protocol acceleration matrix | `research/ipv6-native/composition.md` |
| 12 | SRv6 / EVPN-VXLAN / SADR memos | `research/ipv6-native/srv6.md`, `evpn-vxlan.md`, `sadr.md` |
| 13 | Accounting/multicast/QoS | `research/ipv6-native/observability-multicast-qos.md` |
| 14 | Ranked IPv6 ledger | `research/ipv6-native/ledger.yaml` |
| 15 | IPv6-native R1 | `experiments/hardware/proposed/ipv6-r1.md` |
| 16 | Recoverable R3 | `experiments/hardware/proposed/ipv6-r3.md` |
| 17 | Coexistence/recovery | `research/ipv6-native/coexistence.md` |
| 18 | Independent review | `docs/phase4a/review.md` |
| 19 | Regression/provenance audit | this document |
| 20 | Public PR | opened after this commit; base `phase3/mt7621-silicon-discovery`; unmerged |

## 5. Safety and coexistence

- No SSH connection, command, packet, register read or FOE write was sent to the ER-X.
- The external D2 `RECOVERY_REQUIRED` state and H7-P lock are recorded as active blockers; currency
  must be re-verified at any future gate.
- No competing lock, recovery marker or authorization mechanism was created.
- No sibling project was modified; SRv6, VXLAN/EVPN and SADR were read-only inputs.
- R1/R3 are proposals, not executions. R3 explicitly excludes the shared production ER-X.

## 6. Known unknowns

- MT7621 silicon IPv6 execution (S1) remains UNKNOWN.
- EdgeOS 3.0.1 actual offload behavior (S5) remains UNKNOWN; no firmware artifact.
- Owner-device behavior (S6) remains UNKNOWN; no live contact.
- Actual MT7621/EdgeOS entry size, table capacity, hash/cache behavior remain UNKNOWN.
- Extension-header traversal, IPv6 multicast routing, QoS and accounting on MT7621 remain UNKNOWN.

## 7. Publication state

The branch is ready to push after this qualification commit. The PR is stacked on Phase III and is
not merged. PR #2 and PR #3 remain open and unmerged. No tag or release is created.
