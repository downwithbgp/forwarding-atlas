# Publication readiness report

**Status:** **PUBLICATION AUTHORIZED; push gated by the checks below.**
**Audit date:** 2026-12-06
**Audit HEAD:** `24d9646` (results refreshed after the scientific-review corrections); the final published HEAD is recorded in [`publication-record.md`](publication-record.md).
**Auditor:** Vadim Petrov (self-audit)

---

## 1. Decision

The Phase I research package is **authorized for initial public publication**, subject to the final
remote-state check and push verification below. The production EdgeRouter X has not been contacted.
No release or version tag has been created.

Publication required:

1. owner authorization — **completed** in the Phase I-B/II-A instruction;
2. final full-suite verification — **completed** (83 passed, 1 opt-in skip);
3. a re-check of the remote state immediately before the push — **pending**;
4. push and remote verification — recorded in [`publication-record.md`](publication-record.md).

The remote `downwithbgp/forwarding-atlas` existed as an empty public repository at the last
read-only probe (2026-12-06T14:02:19Z, size 0, no refs). The local repository has **no remote
configured** and has not pushed to it.

## 2. Audit scope

The audit covers:

- Git history and commit signatures;
- tracked files, generated results and manifests;
- credentials, private keys and secret-like strings;
- personal information and host identifiers;
- production addresses, prefixes, topology and captures;
- third-party source code, quotations and citations;
- license scope and attribution;
- claim labels and support;
- reproducibility and test status;
- remote/publication state.

It does not cover a legal review, a security audit of third-party dependencies, or a peer review of
the scientific claims.

## 3. Checklist and findings

| Area | Result | Evidence / note |
|---|---|---|
| Credentials and private keys | **Pass** | No private-key blocks, cloud access keys or passwords found. The namespace test imports Python's `secrets` module; it contains no secret. |
| Personal information | **Pass with public contact** | The maintainer's name and public email are intentionally in `README.md` and `CITATION.cff`. The development hostname has been replaced with "the development host" in public docs. Run manifests use `host_label: redacted`. No home addresses, usernames, MAC addresses or personal network details. |
| Production addresses/topology | **Pass** | No private IPv4 ranges found. Synthetic traffic uses `2001:db8::/32` documentation space and `fd00:fa::/64` lab ULA space. The platform inventory describes a generic ER-X topology, not the owner's production addresses or provider assignments. |
| Sensitive packet captures | **Pass** | No PCAP/PCAPNG files. Only synthetic JSON observations. `.gitignore` excludes captures and local run directories. |
| Third-party source code | **Pass** | No third-party source code copied. Linux/OpenWrt sources are cited by commit/path/line anchors; RFCs and papers are cited, not reproduced at length. License texts are official. |
| Third-party figures/tables | **Pass** | Original tables and diagrams. Any quoted text is short and attributed. No vendor datasheet figures copied. |
| Attribution | **Pass** | Author: Vadim Petrov. No employer affiliation, sponsorship or endorsement claimed. No invented ORCID or DOI. |
| Citation metadata | **Pass with caveat** | 71 BibTeX entries verified against DOI/RFC metadata; USENIX entries use proceedings URLs without DOIs. RFC 9004 was corrected as a benchmarking update, not an SRv6 reference. Some records are cited from metadata/abstracts rather than full-text reading; the review says so. |
| Independent scientific review | **Pass with corrections** | The second scientific review found overclaims around oracle path labels, class-fixed parameters, the oracle-informed pool, misspecification generality and assumed-hash limits. Corrected in `d1a57b9`; results refreshed in `24d9646`. Remaining limitations are documented in [`scientific-review-2.md`](scientific-review-2.md). |
| Unsupported claims | **Pass with documented limitations** | Synthetic results are labelled synthetic and no physical results are claimed. Oracle labels, class-fixed parameters, oracle-informed pool, witness-backed misspecification and assumed-hash limits are explicitly scoped. No silicon-level attribution is asserted. |
| Employer-confidential material | **Pass** | Independent personal research; no employer data, internal addresses or confidential documents. |
| Licenses | **Pass** | Software Apache-2.0; documentation CC BY 4.0; original data CC0-1.0. Full texts in `LICENSES/`; scope map in `LICENSES/README.md`. |
| Dependency licenses | **Pass with caveat** | Runtime `jsonschema` (MIT); development `pytest`, `ruff`, `PyYAML` (permissive). No GPL code copied. This is not a legal opinion; a dependency audit should be repeated before release. |
| Remote/publication state | **Authorized; push gated** | Publish `main` normally after the final remote-state check; no force push, tags or releases. See [`publication-record.md`](publication-record.md). |
| Reproducibility | **Pass for synthetic, with a provenance caveat** | Deterministic seeds, fixtures, run manifests, CLI, schemas and tests. `result_hash` includes `elapsed_seconds`, so it is a record-integrity hash, not a bit-for-bit reproduction check; the observations/status/hypothesis sets are the reproducibility targets. Physical reproducibility is future work. |
| Test status | **Pass** | Full suite: 83 passed, 1 skipped (namespace test requires opt-in). Namespace probe: 1 passed when run with `FORWARDING_ATLAS_NETNS=1`. Lint, formatting and schema validation pass. |
| Security-sensitive findings | **None in Phase I** | No physical device was contacted. Responsible-disclosure policy is in [`safety/responsible-disclosure.md`](safety/responsible-disclosure.md). |
| Absolute local paths | **Pass** | History rewritten; no absolute home path remains in reachable commits. See [`history-remediation.md`](history-remediation.md). |
| Host identifiers | **Pass** | History rewritten; no development hostname remains in reachable commits. Manifests use `host_label: redacted`. See [`history-remediation.md`](history-remediation.md). |
| Large/binary artifacts | **Pass** | No binaries or captures. Largest committed files are synthetic JSON fixtures (~193 KB) and result JSON (~50 KB each). |
| Build artifacts | **Pass** | `.venv`, caches, build/dist and egg-info are ignored. No compiled or generated build artifacts committed. |
| Git history | **Pass** | Rewritten history is fully re-signed; no host identifiers remain in reachable commits. The original history is preserved in a private recovery bundle. See [`history-remediation.md`](history-remediation.md). |
| Commit identity | **Pass** | Git identity is the maintainer's public name/email. |

## 4. Findings requiring action before publication

### Required

1. **Owner authorization: completed** in the Phase I-B/II-A instruction. The push remains gated by the remote-state check and verification.
2. **Run the full test suite after this document is committed.** The docs-link test must pass with
   all safety/analysis files present.
3. **Re-check the remote state immediately before any push.** The repository may have changed since
   the last probe.
4. **Confirm the README's independence statement** and the intended public identity.

### Recommended

6. Decide whether to add an ORCID (only if the owner has one) and a DOI (after a release).
7. Consider a full `git log -p` secret review rather than content scans alone. The remediation record in [`history-remediation.md`](history-remediation.md) documents the rewrite and signing verification.
8. Consider adding per-file SPDX headers to source files for machine-readable licensing.
9. Consider regenerating the result manifests from a clean worktree. The current manifests record
   code commit `d1a57b9`; the baseline manifest has `dirty: false`, while later manifests have
   `dirty: true` because earlier result files were untracked/modified at manifest creation. The
   manifests are refreshed after the scientific-review corrections. This is disclosed in the
   analysis and does not invalidate the result hashes.
10. Consider a dependency license audit before a tagged release.
11. Seek independent scientific review before making a novelty or generalisation claim.

## 5. Claims and evidence summary

| Claim | Evidence status |
|---|---|
| The Phase I software implements a synthetic DUT and inference demonstration | Verified by code and tests |
| The synthetic rule learner recovers an in-class rule exactly in the baseline scenario | Verified by the committed synthetic result and manifest |
| The framework reports ambiguity for an unexercised feature | Verified by the ambiguous scenario |
| The framework rejects a misspecified rule as inconsistent | Verified by the misspecified scenario and validation counterexample |
| L\* recovers a 4-state machine with 150/150 held-out matches in the bounded scenario | Verified by the committed L\* result and manifest |
| The MT7621 inventory is sourced and uncertainty-labelled | Source-derived/documented, **not experimentally verified** |
| The literature gap is provisional and falsifiable | Documented as provisional; no novelty claim |
| The production ER-X behaves in any particular way | **Unknown. No claim is made.** |
| The method generalises to physical hardware | **Unknown. Not tested.** |

## 6. Publication gate

The pre-push gate is:

- [x] owner authorization recorded;
- [x] full test suite, lint, formatting and schema validation pass;
- [ ] remote state re-checked immediately before push;
- [x] no release/tag authorized;
- [x] history remediation and scientific-review corrections complete.

## 7. Sign-off

```text
Audit performed by: Vadim Petrov
Date:               2026-12-06
Publication status: NOT AUTHORIZED
Owner review:       ______________________  Date: __________
Publication approval: ____________________  Date: __________
```
