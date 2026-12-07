# Phase II-B baseline reconciliation

**Baseline:** `629e6933192ae6cc3a5cfab45d51d382a0590631` (Phase II-A publication)
**Branch:** `phase2b/oracle-free-inference` (created from the baseline)
**Date:** 2026-12-06

This document reconciles the published Phase II-A evidence against the artifacts that produced it. It
alters no published result: everything here is either a verification or a correction of *description*.

---

## 1. Baseline verification

| Item | Value | Status |
|---|---|---|
| Published remote HEAD | `629e6933192ae6cc3a5cfab45d51d382a0590631` | matches local |
| Local HEAD at branch time | `629e693…` | matches remote |
| Working tree | clean (0 modified paths) | verified |
| Tree at `629e693` | `04966cc069cc609c283c7ccc39584dbb464b73bb` | computed |
| Tree at the Phase II-A push (`2169d03`) | `c6dc4dc53d3cfd18871762fd4270567f771bbb78` | see §5 |
| Commits | 26, all SSH-signed `G`; no tags; no release | verified |
| Branch | `phase2b/oracle-free-inference` from `629e693`; `main` untouched | verified |

The published Phase II-A result artifact recomputes byte-for-byte: hashing the result payload
(manifest excluded) reproduces the recorded `result_hash`
`d748ab720c45846f6898f86f79455c0e29a6e2c838e365ce5758d7daaf0f46d6`, and the recorded learner
fingerprint reproduces exactly (`55e20a10…`). The evidence is intact.

## 2. The 16-versus-14 count: explained

The Phase II-A report says "16 cases were evaluated" and then tabulates outcomes totalling 14. Both
numbers are correct and refer to different sets.

| Group | Records | Scored in `outcome_metrics` |
|---|---:|---|
| `rule_cases` (first-pass authored) | 10 | yes |
| `blind_rule_cases` (blind-authored) | 4 | yes |
| `pool_coverage_cases` (controlled probes) | 2 | **no** |
| **Total records** | **16** | **14** |

The two excluded records are `gate_only_designed_pool` and `gate_only_probe_pool`. They are the
*same device* evaluated against two pools — a controlled experiment about stimulus coverage, not two
independent held-out cases. Scoring them in the aggregate would:

- count one device twice, and
- inflate the refutation rate from 9/13 to 10/14 by adding a case that exists only to demonstrate the
  pool's effect.

`_outcome_metrics` therefore receives `rule_cases + blind_rule_cases` = 14 and the probes are reported
in their own field. The aggregate is right; the prose "16 cases" was counting records and the outcome
table was counting scored cases. The reconciliation is: **16 records, 14 scored, 2 controlled probes
reported separately.**

If the probes were folded in, the totals would be 1 recovered, 10 refuted, 3 ambiguity, 2 behavioural
equivalence — which would misrepresent a deliberate one-device-two-pools control as two independent
findings.

## 3. Recorded identities

| Identity | Value |
|---|---|
| Scenario | `phase2a-independent` |
| Result hash | `d748ab720c45846f6898f86f79455c0e29a6e2c838e365ce5758d7daaf0f46d6` |
| Experiment hash | `ab494ab4db1d30afa9610cbf146a592d224d52d74cfba153b8b60f5d5fa4726d` |
| Learner fingerprint | `55e20a10a781e908938237f5eac4c0c6e76a80d1938d4f3f24d08faf837ef14c` |
| Fingerprint covers | `core.py`, `dut.py`, `inference.py`, `mealy.py` (SHA-256 over their sources) |
| Hypothesis class | `core_hypotheses()`, 1,024 members, fixed at initial count 1,024 in every case |
| Learner | `RuleLearner(core_hypotheses(), max_queries=12)`, greedy worst-case-split selector |
| Stimulus pool | `generic_pool()`, 30 sequences, `candidate_pool_id = independent-generic` |
| Held-out behavioural suite | `held_out_pool()`, 15 sequences |
| Observation interface | `LearnerObserver`, closure-based; fields `outcome`, `egress_port`, `latency_bucket`, plus constant `observer_id="independent-dut"` and `path_class_source="oracle"` |
| L\* configuration | `MealyLearner(max_depth=3, random_walks=30, max_random_length=6, seed=0)` |
| L\* result | 5 states, 25 transitions, 256 membership queries, 871 observations, 100/100 held out |
| Observations | 699 total, 0 unknown |

**The observation interface is the problem Phase II-B must fix.** `path_class_source="oracle"` and the
`forwarded_hardware` / `forwarded_software` outcomes are oracle path labels emitted by the simulator.
They are not physically observable. §3 of the Phase II-B authorization is exactly this, and it is
addressed in the oracle-free observation interface.

## 4. Provenance caveat (new finding, affects interpretation only)

Every result manifest records `dirty: true` and a commit that is the *parent* of the commit that
introduced the artifact, not the artifact's own commit. For example `phase2a-independent.json` records
`commit = 3fd655d`, while the artifact was committed in `2fe1ca1`.

Cause: manifests are written at generation time, from a working tree that was not yet committed. This
is expected for a generate-then-commit workflow, and it means:

- the recorded commit identifies the code *state the run was generated from*, which is what matters for
  reproduction;
- it does **not** identify the commit that contains the artifact, so `git show <recorded-commit>:<path>`
  will not find it.

No result is invalidated. The practical consequence is that reproduction instructions must regenerate
from the recorded commit rather than locate the artifact at it. Phase II-B records results with the
generation-time commit *and* states the tree state explicitly.

## 5. One description to correct

The publication record's "Published tree" for the Phase II-A push (`c6dc4dc…`) is the tree of
`2169d03`, the Phase II-A commit. The current published HEAD is `629e693`, whose tree
(`04966cc…`) differs because it adds the publication record itself. Both values are correct for what
they describe and no edit is needed; this note prevents the two trees being mistaken for a mismatch.

## 6. Learner-query budget: a parameter worth recording

`max_queries=12` is configured, but observed query counts per case range over
`{6, 14, 15, 16, 19, 26, 30}`. Counts above 12 are not a budget violation: the budget bounds
*learning* queries, while the validation pass appends one query per unqueried candidate after the
version space reaches a singleton. This is also the mechanism behind the Phase II-A efficiency finding
that total stimulus cost is pool-sized rather than strategy-dependent, and it is the behaviour §7 of
Phase II-B redesigns.

## 7. What Phase II-B may and may not change

**May:** add new modules, new learners (versioned), new interfaces, new experiments and new results
files. Extend the manuscript and its bibliography. Add tests.

**May not:** alter any published result file, any Phase II-A analysis document, the published
manuscript's claims about Phase II-A, or `main`.

The historical evaluation stays exactly as published and remains the comparator for the corrected
learner in §2 of the Phase II-B work.
