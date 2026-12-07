# Publication record

**Status:** **PUBLISHED.**
**Repository:** <https://github.com/downwithbgp/forwarding-atlas>
**First published HEAD:** `332bf2a10bd85906bf15038229138ff8b7ab70cf`
**First published tree:** `8ff170ac7887fc50f136b0288f511f83d80014e9`
**Published at:** `2026-12-06T15:39:13Z` (GitHub `pushed_at` at verification)
**Publication mode:** normal `git push origin main`; no force push, no tags, no formal release.

## History identities

| Item | Value |
|---|---|
| Original history HEAD | `05bdf2a29dddde99049e474ed2522cba193298ee` |
| Original tree | `0d96067eb178c0e3f2a8c766acc902da910d0e29` |
| Rewritten signed history before publication | `332bf2a10bd85906bf15038229138ff8b7ab70cf` |
| Published tree | `8ff170ac7887fc50f136b0288f511f83d80014e9` |
| Recovery bundle | private, outside the repository; see [`history-remediation.md`](history-remediation.md) |
| Published history | 19 commits, all SSH-signed (`G`); no tags |

This record is a signed documentation commit on top of the first published HEAD. Its own hash is not
embedded here because that would be self-referential. The final remote HEAD is the value reported by:

```bash
git ls-remote origin refs/heads/main
```

after this record is pushed.

## Second publication (Phase II-A)

The Phase II-A work was published by a normal fast-forward push on top of the first publication. No
force push, no rewrite, no tags and no formal release.

| Item | Value |
|---|---|
| Published HEAD | `2169d03880786f65b528f1475eb7c8dc5bb50bca` |
| Published tree | `c6dc4dc53d3cfd18871762fd4270567f771bbb78` |
| Commits added | 5 (independent DUTs, identifiability, efficiency, measurement qualification, manuscript) |
| Push mode | normal `git push origin main` (`3fd655d..2169d03`), no force |
| Tags / releases | none |

The traceability appendix of the manuscript cites commit hashes for every claim, so this publication is
what makes those citations checkable by a reader.

## Pre-push checklist

- [x] Owner authorization for publication recorded (Phase I-B/II-A).
- [x] Original history preserved in a private recovery bundle and verified.
- [x] Unpublished history rewritten to remove development hostnames/absolute paths.
- [x] Every published commit re-signed; signing verification recorded.
- [x] Full regression suite, lint, formatting, schema validation and namespace probe pass.
- [x] Independent scientific review completed and overclaims corrected.
- [x] Publication-readiness audit complete.
- [x] Remote was the intended owner-controlled, empty public repository.
- [x] Remote state re-checked immediately before push (empty, public, default branch `main`).
- [x] No credentials, private keys, personal infrastructure details, production addresses or
  sensitive captures in the published tree or history.
- [x] No tags or releases created.

## Post-push verification

- [x] `git ls-remote origin refs/heads/main` equalled the local first-published HEAD
  `332bf2a10bd85906bf15038229138ff8b7ab70cf`.
- [x] The remote tree matched the local tree `8ff170ac7887fc50f136b0288f511f83d80014e9`.
- [x] A fresh HTTPS clone contained the same HEAD/tree and a clean worktree.
- [x] `git fsck --full` in the clone reported no errors.
- [x] All 19 reachable commits in the clone reported a good signature (`G`).
- [x] The clone contained no tags and no generated artifacts (`.venv`, egg-info, bundles, captures).
- [x] Sensitive-token scans on the clone found no development hostname or absolute home path.
- [x] The public repository URL resolves and the GitHub API reports `private: false`,
  `default_branch: main`, with a post-publication `pushed_at`.

## Notes

- No formal software release or version tag was created.
- At publication time, the production EdgeRouter X had not been contacted. The later
  owner-authorized read-only R0 inspection is recorded in
  [`phase5b/r0-record.md`](phase5b/r0-record.md); no further physical experimentation is
  authorized by the publication record.
- The publication record update commit is the final remote HEAD after it is pushed. The final answer
  records that value from `git ls-remote`.
- The recovery bundle contains the original sensitive history by design and remains private, outside
  the published repository.
