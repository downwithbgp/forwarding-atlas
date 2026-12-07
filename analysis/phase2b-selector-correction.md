# Versioned selector correction

**Status:** Synthetic and off-device only. No physical experiment has been performed.
**Baseline:** `629e693` (Phase II-A publication). **Branch:** `phase2b/oracle-free-inference`.
**Command:** `.venv/bin/python -m forwarding_atlas.phase2b.correction`
**Artifacts:** [`results/phase2b-selector-correction.json`](results/phase2b-selector-correction.json),
[`results/phase2b-selector-correction.manifest.json`](results/phase2b-selector-correction.manifest.json).

---

## 1. The defect, stated precisely

The Phase I/II-A selector scores a candidate by the size of its largest prediction group and stops when
no candidate can *split* the surviving set. That rule assumes a stimulus is only useful if it separates
survivors from each other.

It has a second use. A stimulus on which **every survivor agrees** can still refute them all at once, if
the device does not behave as they collectively predict. When the survivors are unanimous on every
remaining candidate, the selector sees `splittable = False`, declares `ambiguous`, and never asks
whether the hypothesis class is adequate.

Reconstructed on `blind_port_parity`: 8 survivors, 6 of 30 queries used, and the refuting stimulus at
pool index 1 was never queried. The learner stopped one query short of finding that the class is wrong.

## 2. The correction

`CorrectedLearner` (`src/forwarding_atlas/corrected.py`) adds a **refutation phase** after the splitting
phase stalls:

1. Collect unqueried candidates whose prediction is unanimous across survivors, cheapest first.
2. Query them. A mismatch refutes every survivor at once → `model-class-inconsistency`.
3. An agreement costs a stimulus and adds no discrimination, so the phase is bounded by the pool and by
   the learning-query budget.

This is the set-valued analogue of the singleton validation pass the learner already performs,
generalised from one hypothesis to the whole surviving set.

**The original learner is not modified.** `RuleLearner` keeps its behaviour and its fingerprint, so the
published Phase II-A results stay exactly as published. The correction is a separate learner with its own
fingerprint (`corrected.py` hashed together with `core.py`, `dut.py`, `inference.py`), and the artifacts
record both.

## 3. Eight termination causes, not one word

An `ambiguous` status conflates seven non-identified situations (the taxonomy has eight causes, including `identified`). The corrected learner reports which one, and
splits the one case the learner cannot decide by itself into an evaluation-side audit:

| Cause | Meaning | How it is established |
|---|---|---|
| `identified` | one survivor, validated | learner |
| `model-class-inconsistency` | the class is refuted | learner (splitting or refutation probe) |
| `budget-exhausted` | query budget reached first | learner |
| `measurement-uncertainty` | unknown observations blocked a decision | learner |
| `selector-failure` | a splitting candidate existed and was not taken | learner (guard; not observed) |
| `insufficient-experimental-coverage` | a stimulus outside the pool would have refuted or separated | **audit** |
| `genuine-observational-ambiguity` | equivalence asserted with a proof | caller-supplied proof only |
| `ambiguity-unresolved` | neither witness found nor proof given | audit |

The audit (`src/forwarding_atlas/phase2b/audit.py`) is deliberately outside the learner. It needs two
kinds of witness:

- **separation witness** — survivors differ from each other on some stimulus outside the pool. Found by
  simulation, **zero device observations**.
- **refutation witness** — survivors are unanimous outside the pool and the device disagrees. Requires
  device observations, so the *search* must not silently spend them beyond its declared pool.

If neither witness exists, the audit returns `unresolved`. It never upgrades "no witness found" to
"proven equivalent". A `GENUINE_AMBIGUITY` verdict requires an explicit proof string from the caller.

## 4. Results: 14 frozen cases, both learners

The reference universe used for classification has **136 sequences** across flow count, repetition
depth, intervening stimuli, timer gaps and control-plane transitions. It is never queried by the learner.

| | Original | Corrected |
|---|---|---|
| in-class → identified | 1 | 1 |
| out-of-class → inconsistent | 9 | 10 |
| out-of-class → ambiguous | 3 | 0 |
| out-of-class → insufficient coverage | 0 | 2 |
| out-of-class → identified (behavioural equivalence) | 1 | 1 |

**The three false ambiguities resolved:**

| Case | Original | Corrected | Basis |
|---|---|---|---|
| `blind_port_parity` | ambiguous (8 survivors) | **refuted** | probe at pool index 1 mismatched |
| `asymmetric_bidirectional` | ambiguous (8 survivors) | insufficient coverage | audit found a refuting stimulus outside the pool |
| `blind_warmup_3` | ambiguous (8 survivors) | insufficient coverage | audit found a refuting stimulus outside the pool |

The two audit-resolved cases are the more interesting result. Their survivors are genuinely unanimous
across the reference universe, so no amount of *discrimination* would have helped; the pool lacked a
stimulus that the device would have **failed**, and the audit found one outside it.

## 5. Bias and pathology assessment

| Check | Result |
|---|---|
| Verdicts preserved | **13 of 14** |
| Verdicts changed | 1 (`blind_port_parity`: ambiguous → inconsistent, the intended fix) |
| False refutations of an in-class device | **0** |
| In-class identification preserved | yes (same hypothesis) |
| Refutation probes spent (total, 14 cases) | 14 |
| Extra queries versus original (total) | 14 |
| `refutation_repeats` 1 vs 3 | identical status on all 14 cases |
| Determinism (repeat run) | identical |

**New selection bias, stated rather than waved away:** the refutation phase spends stimuli on candidates
that cannot discriminate among survivors. It is entered *only* after splitting stalls, so it cannot
displace a discriminating stimulus; the price is bounded by the pool and is visible in the query counts
rather than hidden in a total.

**Pathologies checked:** no in-class refutation, no verdict changed for a correctly-classified case, no
effect from requiring repeated mismatches on a deterministic device, and no dependence on trial order.

## 6. What this does not establish

- It does not show the corrected learner is *generally* better. It shows it fixes one specific,
  reproducible defect on 14 frozen cases.
- It does not resolve the two coverage-limited cases. They remain ambiguous with respect to the Phase II-A
  pool; the audit only explains why.
- It does not establish that the eight-way taxonomy is complete. `selector-failure` is a guard that never
  fired in these 14 cases, which is weak evidence that the corrected selector has no *splitting* defect —
  not proof.
- A finite reference universe cannot prove equivalence. `ambiguity-unresolved` is the honest verdict when
  no witness is found and no proof is supplied.

## 7. Consequence for the rest of Phase II-B

The correction changes what "ambiguity" means in every later experiment. From here on, an ambiguous
result must carry a cause, and a coverage claim must name the universe in which the witness was sought.
That is the discipline the latent-state and attribution work depends on.

## Provenance

The result manifest records the generation-time commit `0f76d80` and `dirty: true`, because it was
written before the artifact-ordering fix used in the later Phase II-B experiments. The result file
itself was committed at `418fdc2`; its result hash is `76934109...`. The code snapshot that produced
the result is `418fdc2`. This is the generation-time/dirty-worktree caveat identified in the baseline
reconciliation; it does not mean the result is unreproducible, because the command and the frozen cases
are committed. The later `phase2b-linux-surrogate` and `phase2b-detection-limits` artifacts were
generated on clean trees with `dirty: false`.
