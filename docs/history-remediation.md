# History remediation record

**Status:** completed locally, before publication.
**Original baseline:** `05bdf2a29dddde99049e474ed2522cba193298ee`
**Original tree:** `0d96067eb178c0e3f2a8c766acc902da910d0e29`
**Signed history HEAD at record time:** `e7c205634d36cf4ef8c0bfaa5f9c41feaf1c8685`
**Signed tree at record time:** `78df8d09ae9e66e931690a150757ef728d09eadd`
**Final published HEAD:** recorded in [`publication-record.md`](publication-record.md) after the push gate.

This record documents the rewrite of the unpublished local history. The original history is preserved
outside the publication repository; the history intended for publication is fully re-signed.

## 1. Recovery material

| Item | Value |
|---|---|
| Recovery bundle | `~/forwarding-atlas-recovery/phase1-original-05bdf2a.bundle` (private, outside the repository) |
| Bundle SHA-256 | `425f2f331ad03e3966785fd2b5674ff195a16613cf7708dbfad50831d5fdc16e` |
| Bundle verification | `git bundle verify` reports a complete history with `refs/heads/main` and `HEAD` at `05bdf2a` |
| Recovery record | `~/forwarding-atlas-recovery/README.txt` (private) |

The recovery bundle contains the original sensitive strings by design. It is not in the repository,
not tracked, and must not be published.

## 2. Replacement policy

The rewrite replaced unintended development identifiers in every reachable file revision:

| Original text | Replacement |
|---|---|
| development hostname (redacted) | `the development host` |
| lowercase development hostname (redacted) | `the development host` |
| absolute workspace path (redacted) | `~/forwarding-atlas` |
| home-path prefix containing the username (redacted) | home-path placeholder (then generalized in the remediation commit) |

The maintainer's public name and email, the project attribution, the public repository URL and the
intended public contact details were preserved.

The remediation commit additionally:

- generalized the home-path scanner from a literal placeholder to a generic home-path regex so
  the test does not embed a username;
- updated the publication-readiness audit to record the rewritten history and recovery bundle.

## 3. Commit mapping

The original commits were rewritten by `git filter-repo` and then replayed with `git commit-tree -S`
to produce signed commits. Commit messages, authorship, committer identity and author/committer dates
were preserved; tree contents are identical to the corresponding rewritten commits.

| Original | Subject | Rewritten signed |
|---|---|---|
| `b7ff36a974fc` | chore: initialize Forwarding Atlas research repository | `e4a19f0bce14` |
| `600ba4d67687` | docs(research): establish charter, questions, hypotheses and limitations | `7c8ad73fecdc` |
| `aa77bfd00cf7` | docs(literature): add verified bibliography, matrix and gap analysis | `ae3b419eabb9` |
| `1ae82130a7a4` | docs(platform): add sourced MT7621 and EdgeRouter X inventory | `ef1194ba0751` |
| `b8c50826bdc7` | docs(methodology): define stimulus matrix, measurement plan and ADRs | `3eeb3ed53b17` |
| `ba994db6165b` | feat: implement synthetic DUT, inference engine and validation suite | `dfb6cffa0448` |
| `dd7f95799740` | test(experiments): add synthetic results and hypothesis evidence | `2094df2cef12` |
| `ac9cc58348dd` | docs(safety): add physical gate, disclosure policy and publication audit | `b5f3cedb3d30` |
| `0a1c71109ffe` | fix: address independent review findings | `102948a03592` |
| `05bdf2a29ddd` | test(experiments): refresh synthetic results against review-fix code | `f38657124cc9` |

The remediation commit added after the rewrite is
`e7c205634d36cf4ef8c0bfaa5f9c41feaf1c8685` (`fix: complete host-identifier history remediation`).
This document is committed immediately after it.

## 4. Signing verification

- Every commit reachable from `main` is signed (`git log --format='%h %G?'` reports `G`).
- Signing identity: `Vadim Petrov <vadim@vadimpetrov.com>`.
- SSH ED25519 key fingerprint: `SHA256:QzPNKkxx459G3BwjI5GXY40fXB4tbUwhY3yEm99BMds`.
- The author/committer metadata and commit messages were preserved during replay.
- Signing material was not exposed; no new key was generated.

## 5. Functional equivalence

The original worktree at `05bdf2a` and the remediated signed worktree at `e7c2056` differ only in:

- `tests/test_docs.py` — the home-path scanner pattern was generalized;
- `docs/publication-readiness.md` — the audit records the completed rewrite.

This record adds `docs/history-remediation.md`. No executable code, schema, fixture, synthetic
result, measurement plan or research claim changed. The full regression suite, lint, formatting,
schema validation and isolated namespace probe are rerun after the remediation.

## 6. Object and reachability verification

- `git log --all -S` searches for the redacted development hostname and the redacted home-path prefix return no commits.
- `git grep` at HEAD finds no development hostname or absolute home path; the only home-path-like
  string is the generalized scanner regex.
- `git fsck --full` reports a clean object graph.
- The recovery bundle verifies and contains the original history.
- The rewritten signed history is the only reachable history on `main` after the rewrite.
- Local `git filter-repo` metadata and the recovery bundle are not part of the published tree.

## 7. Residual risks

- A private recovery bundle contains the original identifiers; it must remain outside the
  repository and access-controlled.
- The publication record must record the final published HEAD and confirm the remote contains only
  the rewritten history.
- A final `git log -p` content review and remote-side verification are required before calling the
  publication complete.

## 8. Related documents

- [`publication-readiness.md`](publication-readiness.md)
- [`publication-record.md`](publication-record.md) — created after publication
- [`../SECURITY.md`](../SECURITY.md)
- [`safety/physical-execution-gate.md`](safety/physical-execution-gate.md)
