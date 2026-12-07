# Phase II-B experimental efficiency

**Status:** Synthetic, deterministic, off-device only. No physical experiment has been performed.
**Branch:** `phase2b/oracle-free-inference`. **Baseline:** `629e693`.
**Command:** `.venv/bin/python -m forwarding_atlas.phase2b.efficiency`
**Seeds:** trials 0–19 per scenario; pool order shuffled per trial; random and risk samples independently seeded per trial.

This compares six ways to validate a candidate hypothesis after the learning phase has stopped. The
learning phase is held fixed and shared, so the comparison isolates validation. The question is not
"which method is best" but "what does each one guarantee, and what does it cost to get it?"

## 1. Design

- Hypothesis class: the 1,024-hypothesis Phase II-A core rule class.
- Pools: the committed `baseline` (17 stimuli) and `ambiguous` (16 stimuli) pools.
- Prediction table: every hypothesis's observation signature on every stimulus is memoised once
  (33,792 predictions for both pools). The table is shared; table construction is not charged to any
  approach. Each approach's computational cost is the number of predictions it consults.
- Learning: greedy worst-case splitting, exactly as the Phase II-A learner, no validation inside the
  learning loop. It uses 9 queries on the baseline pool and 8 on the ambiguous pool, leaving 8
  unqueried stimuli in every scenario.
- A trial runs the learning phase once, then each of the six approaches from the same survivors,
  queried set and pool order. Physical cost is counted by a `CountingObserver`; computational cost is
  counted in predictions consulted.

Two failure modes are measured against evaluator-side ground truth:

- **False acceptance** — a hypothesis is accepted although the pool contains a stimulus on which it
  differs from the true device. When the true device is outside the class, every acceptance is also a
  model-class overclaim.
- **False ambiguity** — the approach stops with survivors although the pool contains a stimulus that
  would split them or refute them all. The refutation case is the p2b_02 defect: a stimulus on which
  every survivor agrees can refute the entire class, and a rule that only rewards splitting never
  asks it.

## 2. Scenarios

| Scenario | True device | Pool | Pool-equivalence class | Refutation witness |
|---|---|---|---|---|
| identifiable | in-class, uniquely identified | baseline | 1 | none |
| ambiguous | in-class, two equivalent hypotheses | ambiguous | 2 | none |
| misspecified | payload-dependent drop outside the class | baseline | 0 | 1 stimulus |
| refute-all-survivors | same misspecified device, two survivors | ambiguous | 0 | 1 stimulus |

The misspecified device drops packets carrying `payload_tag="blocked"`. No hypothesis in the class can
represent that, so its equivalence class on the pool is empty. Learning never queries the blocked
stimulus because all survivors agree on it, which is precisely why validation has to look.

## 3. Results

Twenty paired trials per scenario. Costs are packet stimuli presented to the device.

### Identifiable (correct answer available)

| Approach | Verdict | Stimuli | Stimuli tested | False accept |
|---|---|---|---|---|
| exhaustive | accepted 20/20 | 25.0 | 8.0 | 0 |
| random (k=5) | accepted 20/20 | 15.8 | 5.0 | 0 |
| adaptive | accepted 20/20 | 25.0 | 8.0 | 0 |
| coverage | accepted 20/20 | 12.0 | 4.0 | 0 |
| risk-bounded (0.35) | accepted 20/20 | 21.6 | 7.0 | 0 |
| cost-aware (budget 10) | accepted 20/20 | 9.0 | 4.0 | 0 |

All six accept the true hypothesis. The differences are cost only. Adaptive search costs exactly what
exhaustive costs when there is no counterexample to find: adaptivity buys early refutation, not a
general measurement saving.

### Ambiguous (no correct singleton exists)

| Approach | Verdict | Stimuli | False ambiguity |
|---|---|---|---|
| exhaustive | ambiguous 20/20 | 25.0 | 0 |
| random (k=5) | ambiguous 20/20 | 16.1 | 0 |
| adaptive | ambiguous 20/20 | 25.0 | 0 |
| coverage | ambiguous 20/20 | 12.0 | 0 |
| risk-bounded (0.35) | ambiguous 20/20 | 25.0 | 0 |
| cost-aware (budget 10) | ambiguous 20/20 | 9.0 | 0 |

All six preserve the ambiguity; no approach falsely accepts a singleton. This is the desirable
negative result: cheap validation does not manufacture certainty when the pool cannot distinguish the
alternatives.

### Misspecified (all acceptances are wrong)

| Approach | Verdict | Stimuli | Counterexample found | False accept |
|---|---|---|---|---|
| exhaustive | refuted 20/20 | 13.1 | 100 % | 0 |
| random (k=5) | accepted 8, refuted 12 | 11.2 | 60 % | **40 %** |
| adaptive | refuted 20/20 | 7.0 | 100 % | 0 |
| coverage | refuted 20/20 | 7.0 | 100 % | 0 |
| risk-bounded (0.35) | accepted 4, refuted 16 | 14.7 | 80 % | **20 %** |
| cost-aware (budget 10) | accepted 20/20 | 9.0 | 0 % | **100 %** |

The single counterexample is one of eight unqueried stimuli. A uniform sample of five misses it with
probability 3/8 = 37.5 %; random's observed 40 % is consistent. Risk at threshold 0.35 stops after
seven clean tests, so it misses only when the counterexample is the one untested stimulus (1/8 =
12.5 %); the observed 20 % is finite-sample variation. Cost-aware at a 10-stimulus budget stops before
the 12-stimulus cumulative cost of reaching the counterexample and accepts every time.

Adaptive and coverage find the counterexample in **7 stimuli**, cheaper than exhaustive (13.1): the
payload tag is a novel feature, so a novelty-ordered search and a coverage model that includes payload
tags both reach it early. That is a real saving, but it is conditional on the counterexample living in
a category the search model notices.

### Refute-all-survivors (the p2b_02 case)

| Approach | Verdict | Stimuli | Counterexample found | False ambiguity |
|---|---|---|---|---|
| exhaustive | refuted 20/20 | 13.0 | 100 % | 0 |
| random (k=5) | ambiguous 7, refuted 13 | 12.2 | 65 % | **35 %** |
| adaptive | refuted 20/20 | 7.0 | 100 % | 0 |
| coverage | refuted 20/20 | 7.0 | 100 % | 0 |
| risk-bounded (0.35) | refuted 20/20 | 15.9 | 100 % | 0 |
| cost-aware (budget 10) | ambiguous 20/20 | 9.0 | 0 % | **100 %** |

This is the case a split-only learner cannot see. Two survivors agree on every remaining candidate;
the blocked stimulus would refute both. Exhaustive, adaptive, coverage and risk all query it and
refute the class. Random misses it three times in eight and reports ambiguity. Cost-aware never
reaches it and reports ambiguity every time.

Risk's behaviour here is instructive: its acceptance rule requires a singleton, and the survivors are
two, so it does not stop at the risk threshold; it continues through the pool and refutes. The
risk bound is a bound on the counterexample rate *given that a singleton is being validated*, not a
license to stop while the version space is still ambiguous.

## 4. The cost/error dial

The same stopping rules at different settings, on the misspecified scenario, 20 trials each. These
are not extra approaches; they show that the trade-off is a dial.

| Setting | False accept | Mean stimuli | Mean tested | Refuted |
|---|---|---|---|---|
| risk 0.50 | 40 % | 11.3 | 3.6 | 60 % |
| risk 0.35 | 10 % | 13.1 | 4.2 | 90 % |
| risk 0.20 | 0 % | 13.4 | 4.3 | 100 % |
| cost budget 10 | 100 % | 9.0 | 4.0 | 0 % |
| cost budget 12 | 0 % | 12.0 | 5.0 | 100 % |
| cost budget 14 | 0 % | 12.0 | 5.0 | 100 % |

Two cautions:

- **The risk 0.20 result is not the 0.20 bound.** Reaching a one-sided 95 % upper bound of 0.20 requires
  14 clean tests; only eight unqueried stimuli remain. The rule exhausts the pool and accepts on
  pool completeness. Its zero error is exhaustive validation, not the confidence bound.
- **The cost 12/14 results are pool-specific.** The counterexample's cumulative cost is 12 stimuli.
  A budget of 12 reaches it; 10 does not. On a different pool the same dial would have a different
  break-even point. A cost bound is not a risk bound.

## 5. Guarantees and assumptions

| Approach | Guarantee | Assumptions |
|---|---|---|
| exhaustive | A sole survivor is behaviourally equivalent to the true device on every stimulus in the pool. | Deterministic observations; the pool is the input space of interest. |
| random (k=5) | Zero mismatches in k draws give a one-sided 95 % upper bound of `1-0.05**(1/k)` on the counterexample rate (45.1 % at k=5). | Uniform sampling; exchangeable stimuli; a counterexample is visible as a mismatch. |
| adaptive | Complete over the pool, like exhaustive, but stops early when a counterexample is found. | The feature model ranks novel behaviour usefully; a counterexample is visible as a mismatch. |
| coverage | Every tag in the declared feature model is exercised at least once. | The model covers the behaviours that matter; unmodelled categories are invisible. |
| risk-bounded (0.35) | After n clean tests, a one-sided 95 % upper bound on the counterexample rate is `1-0.05**(1/n)` (34.8 % at n=7). | Independent exchangeable draws; a rate statement, not universal correctness. |
| cost-aware | Total stimulus cost does not exceed the declared budget. | A cost bound is the only guarantee; acceptance carries no correctness claim. |

No approach provides universal behavioural correctness. Exhaustive validation is universal **over the
pool**, not over the input space; the other guarantees are probabilistic, model-conditional or
cost-only. The distinction is the point of the table.

## 6. Findings

1. **Exhaustive validation is the only approach with a pool-level completeness guarantee, and it is
   the most expensive in the correct-model case** (25 stimuli). The cheaper complete-over-pool
   alternatives (adaptive) cost the same when there is nothing to refute.
2. **Random held-out validation is cheap and can be badly wrong.** At k=5 it falsely accepted a
   refuted hypothesis in 40 % of misspecified trials. Its 95 % upper bound at k=5 is 45 %, which is
   too weak to support a unique-identity claim.
3. **Risk-bounded stopping exposes the confidence/cost trade-off directly.** Tightening the bound from
   0.50 to 0.35 to 0.20 reduced false acceptance from 40 % to 10 % to 0 % while raising mean stimuli
   from 11.3 to 13.1 to 13.4. The tightest setting degenerated to exhaustive over the available pool.
4. **Cost-aware selection is the cheapest and least safe.** At a 10-stimulus budget it accepted a
   refuted hypothesis in every trial. At 12 stimuli it refuted every time, because the counterexample
   happened to cost 12. Cost is not error.
5. **Coverage and adaptive search found the counterexample in 7 stimuli versus 13.1 for exhaustive.**
   Both savings depend on the counterexample being behaviourally novel (a payload tag present nowhere
   else). Neither can bound what its feature model does not represent.
6. **Refutation of all survivors is a distinct capability.** In the refute-all scenario, random
   reported ambiguity in 35 % of trials and cost-aware in 100 %, although a single unanimous stimulus
   would have refuted both survivors. A split-only search never asks that stimulus; this is the same
   defect p2b_02 corrected, now measured as a cost.
7. **Cheap validation did not manufacture certainty in the ambiguous scenario.** All six approaches
   reported ambiguity in 20/20 trials, so the false-acceptance differences above are not an artefact
   of approaches being unable to say "ambiguous".

## 7. What this establishes and does not

**Establishes:** the six validation approaches have materially different cost/error profiles on the
same frozen learning phase; those profiles are measurable; exhaustive validation is complete over the
pool but not free; random and risk-bounded stopping buy measurement with false acceptance; cost-only
stopping has no correctness guarantee; coverage and adaptive search can exploit behavioural novelty;
and a unanimous refutation probe is a distinct experimental act from a split.

**Does not establish:** anything about a physical device, a noisy observer, or an input space larger
than the pool. The rates are for one synthetic hypothesis class, one pair of pools and 20 trials per
scenario. The coverage feature model is a design choice, not a measured property of any apparatus. The
comparison assumes deterministic observations; under noise, compatibility semantics and repeated
probes would change every number.

**No physical claim is made.** This is a synthetic, deterministic, off-device experiment.

## 8. Scope of the device under test

The devices are synthetic `SyntheticDut` configurations from the same rule family the learner predicts
over: the identifiable case is a hypothesis-class member and the misspecified case is a
re-parameterisation outside the class on the pool. This compares search and validation rules over a
known model family, not inference over an independently implemented device. The Phase II-A independent
devices are the stronger test; the Phase II-B Linux surrogate is the real-packet test.

