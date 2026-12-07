# PR stack readiness and integration plan

**Status:** Assessment only. No PR is merged, rebased, squashed or force-pushed.

## 1. Current stack

| PR | Head | Base | State | Checks |
|---|---|---|---|---|
| #2 Phase II-C | `69386b4` | `main` | open, mergeable/clean | both success |
| #3 Phase III | `664cc39` | `main` | open, mergeable/clean | both success |
| #4 Phase IV-A | `de5d3bf` | `phase3/mt7621-silicon-discovery` | open, mergeable/clean | both success |
| #5 Phase IV-B | `1402dd2` (will advance with Phase IV-B.2) | `phase4a/native-ipv6-silicon` | open, mergeable/clean | both success at assessment time |

## 2. Integration order

Use merge commits, never squash/rebase/force-push:

1. **#2 → `main`** after explicit owner authorization and a fresh CI/mergeability check.
2. **#3 → `main`** after #2 lands. Both #2 and #3 target `main`; if #3 conflicts or its base becomes
   ambiguous, stop and ask the owner. Do not rebase it.
3. **#4 → `phase3/mt7621-silicon-discovery`** after #3 lands; keep the Phase III branch until #4 is
   merged. Re-check the base and CI.
4. **#5 → `phase4a/native-ipv6-silicon`** after #4 lands; keep the Phase IV-A branch until #5 is
   merged. PR #5 will advance with the Phase IV-B.2 commit, so re-check its head and CI first.

## 3. Preservation rules

- Keep the signed commits and merge commits; no history rewrite.
- Preserve negative findings and evidence provenance; do not squash review/audit/continuation
  records into a single commit.
- Do not delete `phase3/mt7621-silicon-discovery` or `phase4a/native-ipv6-silicon` before the
  dependent PR lands.
- If a conflict requires a rebase, stop and present the options to the owner; do not force-push.
- Re-run required checks after each merge and before the next merge.
- No PR is merged without explicit owner authorization, even if GitHub reports clean.

## 4. Owner decisions

- Approve the merge order and the merge-commit policy.
- Decide whether #2 and #3 land together or separately.
- Confirm branch retention through #5.
- Decide what to do if #3 cannot merge cleanly after #2; no silent rebase.
