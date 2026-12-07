# Phase III relationship to Phase II-C

**Branch:** `phase3/mt7621-silicon-discovery`
**Base:** accepted `main` at `e137f25e14f0a322b32652960ba72b89420f58e9`.
**Phase II-C branch:** `phase2c/real-data-inference`, head `69386b431fe444bc7bb065b722eda7869962bb55`.
**Phase II-C pull request:** <https://github.com/downwithbgp/forwarding-atlas/pull/2> (open, unmerged).

Phase III is based on the accepted public baseline, not on the unmerged Phase II-C branch. The two
lines of work are deliberately separate:

- Phase II-C is a preserved negative result about a generic regime-classification learner. It failed
  its frozen confirmatory evaluation and remains at the owner review gate. The closure review is
  recorded in `docs/phase2c/closure-review.md` on the Phase II-C branch; the result artifact,
  protocol, learner and thresholds are unchanged.
- Phase III is silicon-specific discovery on the MT7621 acceleration subsystem. It does not depend on
  the Phase II-C learner, does not attempt to rescue it, and makes no statistical-regime claim.
- Phase III may reuse the repository's evidence policy, schemas, experiment manifests, attribution
  policy and safety gates, but those artifacts do not dictate the research direction.
- If Phase II-C is later merged, this branch can be rebased or merged without changing its evidence.
  No Phase II-C commit is included in this branch.

The Phase II-C merge remains subject to the owner review gate. This branch neither merges nor
supersedes that gate.
