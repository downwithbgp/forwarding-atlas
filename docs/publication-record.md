# Publication record

**Status:** pending publication. This record is updated after the push gate.

| Item | Value |
|---|---|
| Repository | `downwithbgp/forwarding-atlas` |
| Intended remote | `https://github.com/downwithbgp/forwarding-atlas.git` |
| Original history HEAD | `05bdf2a29dddde99049e474ed2522cba193298ee` |
| Original tree | `0d96067eb178c0e3f2a8c766acc902da910d0e29` |
| Rewritten signed HEAD at history record | `12d5e0cfb7211556a93ff7673dc0d46e6755c5ee` |
| Rewritten signed tree | `8e51423629db8f64d1e030d4becf3e249fa1ab79` |
| Recovery bundle | private, outside the repository; see [`history-remediation.md`](history-remediation.md) |
| Publication mode | normal `git push origin main`; no force, no tags, no formal release |
| Published HEAD | pending |
| Published tree | pending |

## Pre-push checklist

- [ ] Owner authorization for publication recorded (this phase).
- [ ] Original history preserved in a private recovery bundle and verified.
- [ ] Unpublished history rewritten to remove development hostnames/absolute paths.
- [ ] Every published commit re-signed; signing verification recorded.
- [ ] Full regression suite, lint, formatting, schema validation and namespace probe pass.
- [ ] Independent scientific review completed and overclaims corrected.
- [ ] Publication-readiness audit complete.
- [ ] Remote is the intended owner-controlled, empty public repository.
- [ ] Remote state re-checked immediately before push.
- [ ] No credentials, private keys, personal infrastructure details, production addresses or
  sensitive captures in the published tree or history.
- [ ] No tags or releases created.

## Post-push verification

- [ ] `git ls-remote origin refs/heads/main` equals the local published HEAD.
- [ ] The remote tree matches the local published tree.
- [ ] A fresh clone contains only the intended files and history.
- [ ] Sensitive-token scans pass on the fresh clone.
- [ ] The public repository URL resolves.

## Notes

The production EdgeRouter X has not been contacted. Physical experimentation remains unauthorized.
This record does not create a software release or version tag.
