# Phase II-B closure record

**Status:** ACCEPTED AND MERGED.
**Repository:** <https://github.com/downwithbgp/forwarding-atlas>
**Accepted baseline before Phase II-B:** `629e6933192ae6cc3a5cfab45d51d382a0590631`
**Phase II-B branch head:** `63ecf265634544c798fb47b1c101f1cb044778fa`
**Pull request:** #1, merged `2026-12-07T00:15:48Z`
**Merge commit on `main`:** `c703d2ce5f757a021d49e444d241066111ef48d5`
**Tree at acceptance:** `b1bcac63994e07f6afc3dfea7d594ba6a63eb7c5`
**Closure correction commit:** `63ecf26` (signed)

## History identity

The merge preserved the Phase II-B development history. Between `629e693` and `c703d2c` there are 33
SSH-signed commits (`G`) plus the GitHub merge commit `c703d2c` itself, which is unsigned
(`E`). No force push, squash, tag or release was used. The branch head `63ecf26` is the closure
correction; `a186fd2` is the pre-closure qualification record.

## Scientific closure corrections

Commit `63ecf26` made the narrow corrections required before acceptance:

- The 33.3 µs figure is reported only as a **prospective planning MDE** under stated design
  assumptions. The **smallest tested effect detected** is 50 µs. Post-hoc power at 50 µs describes
  the observed run only. No empirical power curve or bound on a "true MDE" is claimed; effects below
  50 µs (including 33.3–50 µs) are untested.
- The observed **59 % packet-level false-positive rate is preserved**. The experiment records
  within-trial autocorrelation, between-trial heterogeneity, clustered observations and
  permutation-exchangeability failure as contributors, and explicitly does not apportion the
  inflation among them.
- Trial-level calibration is scoped to the evaluated conditions (20 baseline trials, 5 ms offered
  interval, 100 packets per trial, that host and kernel).
- The Linux namespace/veth surrogate is classified as **historical evaluation data**. Its outcomes
  are known and inform Phase II-C, so it is not independent confirmatory evidence for a corrected
  learner; it may be used for diagnosis and regression testing.
- The README and manuscript state that the real-data inference qualification failed. Historical
  observations, predictions, evaluation criteria and recorded outcomes were not modified.

## Evidence identities

| Artifact | Source commit | Dirty | Result hash |
|---|---|---|---|
| Selector correction (`analysis/results/phase2b-selector-correction.json`) | `0f76d80` | `true` (generation-time caveat) | `76934109bc1479cccc74ac0ccf579fa97b290b403f35ce1f7a982a4c8af930f0` |
| Linux namespace/veth surrogate (`analysis/results/phase2b-linux-surrogate.json`) | `b862841` | `false` | `1c1a343d563ec838a60385c98b2e554c08eca56211e64ee3439a50a1d37a98e0` |
| Measurement detection limits (`analysis/results/phase2b-detection-limits.json`) | `f1df8d7` | `false` | `afd9213231559b03d9d5d06b16a7ebf791e408fb139f9c5b2e48bff5a523a5a0` |

The selector-correction artifact retains its documented generation-time `dirty:true` provenance
caveat. The Linux surrogate and detection-limit artifacts were generated from clean trees.

## Qualification at acceptance

- Full regression suite: exit 0.
- Ruff check and format check: clean.
- Data validation: 36 artifacts validated.
- Manuscript: builds at 30 pages.
- Publication audit: no private IPv4 addresses, host paths or secret markers in the tree.
- Signatures: 33 signed Phase II-B commits; merge commit unsigned.
- GitHub checks for PR #1, run `47721033254`: `lint and unit tests` and
  `isolated Linux namespace probe` both succeeded.
- No tag or release was created.

## What acceptance does not establish

Acceptance records that the Phase II-B investigation is complete and that its negative results are
preserved. It does not qualify the real-data inference algorithm: the frozen learner detected neither
clear positive Linux-surrogate scenario (0/3 on each) and produced one false positive in three
unchanged negative controls. Phase II-C starts from this baseline to investigate whether a corrected,
versioned, layered inference contract can do better under independent evaluation.
