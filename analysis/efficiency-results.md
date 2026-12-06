# Experimental efficiency results

**Status:** Synthetic, off-device evidence only. **No physical experiment has been performed.**
**Run date:** 2026-12-06
**Command:**

```bash
.venv/bin/python -m forwarding_atlas.cli efficiency --root . --trials 12
```

Raw output: [`results/efficiency.json`](results/efficiency.json) and
[`results/efficiency.manifest.json`](results/efficiency.manifest.json).

---

## 1. What is being compared

Four stimulus-selection strategies, all driven through the *same* search loop and the same validation
fallback as the Phase I learner. Only the choice of the next stimulus differs:

| Strategy | Selection rule | Cost model |
|---|---|---|
| `exhaustive` | candidate order | skips candidates that cannot split the version space |
| `random` | seeded shuffle | same skip rule, reproducible |
| `greedy` | minimise the largest remaining group | **reproduces `RuleLearner.run` exactly** |
| `information` | minimise expected remaining version-space size | maximises expected information gain |

A test asserts that `greedy` produces the identical status and the identical query sequence as
`RuleLearner.run`, so the comparison is against the real learner and not a lookalike.

**Paired trials.** Every trial draws one distinguishable hidden configuration and one pool ordering,
then runs all four strategies on that same instance. Twelve trials, all 12 identified under every
strategy, so no strategy comparison is confounded by failure.

**Trials are drawn from distinguishable configurations.** The pool's separating power is computed
first, in one pass: 1,024 hypotheses, **512 distinguishable** by this pool, 514 distinct observation
profiles, largest indistinguishable class **256**. A configuration the pool cannot separate would make
every strategy terminate ambiguously and measure the pool rather than the strategy, so trials draw only
from the 512. The 256-member class is itself a finding: **half of the hypothesis class is
indistinguishable from its group-mates by this pool, for any strategy.**

Two design points protect the measurement itself:

- **Timing and memory are measured in separate passes.** `tracemalloc` inflates CPU time by ~4× on
  this workload (2.09 s clean vs 8.73 s instrumented on one run). Timing inside a `tracemalloc` block
  would misreport the cost the comparison is about.
- **Physical and computational cost are recorded separately** and never summed into one number.

## 2. Results (12 paired trials)

Medians, with range where it varies:

| Strategy | Learning stimuli | Validation stimuli | **Total stimuli** | Hypothesis simulations | CPU (s) | Peak mem (MB) |
|---|---:|---:|---:|---:|---:|---:|
| `exhaustive` | 23.5 (22–27) | 23.5 | **47** | 2,648 | 0.216 | 1.85 |
| `random` | 25.0 (22–27) | 22.0 | **47** | 2,617 | 0.215 | 1.87 |
| `greedy` | 22.0 | 25.0 | **47** | 25,082 | 1.794 | 2.37 |
| `information` | 22.0 | 25.0 | **47** | 25,082 | 1.766 | 2.40 |

Paired head-to-head on learning stimuli: `greedy` and `information` beat `exhaustive` in 6 of 12 trials
and tie in the other 6; they beat `random` in 7 of 12 and tie in 5. `exhaustive` beats `random` in 7 of
12, loses in 4, ties in 1.

## 3. The main finding: total measurement cost does not depend on the strategy

**Every strategy presents exactly 47 stimuli in every trial.** Not approximately — identically.

The reason is structural, not statistical. The learner's validation fallback
(`_validate_hypothesis`) checks the surviving hypothesis against **every unqueried candidate** before
declaring identification. Total stimuli therefore equal the sum over the whole pool, and a strategy
that finds the answer in fewer learning queries simply has more candidates left to validate. Learning
cost and validation cost are perfectly anti-correlated:

| Strategy | Learning | Validation | Sum |
|---|---:|---:|---:|
| `exhaustive` | 23.5 | 23.5 | 47 |
| `random` | 25.0 | 22.0 | 47 |
| `greedy` / `information` | 22.0 | 25.0 | 47 |

Selection strategy redistributes measurement cost between phases; it does not reduce it.

## 4. The direct answer: the most efficient strategies do not coincide

Computational ranking (by hypothesis simulations): `random` → `exhaustive` → `greedy` → `information`.
Measurement ranking (by stimuli): `exhaustive` → `random` → `greedy` → `information`.

**The rankings disagree.** The cheapest strategy to compute is not the cheapest to measure, and the
cheapest to measure is not the cheapest to compute. The differences are small in measurement terms
(22 vs 25 learning stimuli, ~12%) and large in computational terms (~9.5×, 2,648 vs 25,082
simulations, with a matching ~8× CPU difference). Greedy and information-gain selection buy a 12%
reduction in learning stimuli for roughly an order of magnitude more computation.

If a device is cheap to stimulate, `random` or `exhaustive` is the better choice: nearly the same
number of packets, a fraction of the compute. If access is expensive — the physical case — the 12%
saving is real, but it is the *only* saving available, and it is erased entirely by the validation pass.

## 5. `greedy` and `information` were indistinguishable here

On this pool and class the two rules selected the same stimuli in all 12 trials: identical learning
stimuli, identical simulations, identical CPU. Worst-case-split and expected-information-gain
coincide when the surviving partition is already near-uniform, which it is early on a pool designed
to split cleanly. **This is not a general equivalence** and is not claimed as one; it is a property of
this pool, and a pool with skewed group sizes would separate them. Reporting it as evidence that the
two criteria are equivalent would be exactly the kind of overclaim the scientific review flagged.

## 6. Consequences

1. **The validation pass dominates measurement cost.** Any programme that wants to reduce physical
   cost should attack the validation rule — for example an equivalence-query strategy over the pool —
   long before it tunes stimulus selection. Selection is the wrong lever.
2. **Half the hypothesis class is unidentifiable by this pool under any strategy.** 512 of 1,024
   hypotheses share an observation profile with another hypothesis. No selection policy can recover
   them. This bounds what the Phase II measurement plan can conclude and motivates the identifiability
   track.
3. **Computational cost is real and often dominates practice.** An ~9.5× simulation multiplier for a
   12% measurement saving is a poor trade on a cheap synthetic device. It may be a good trade on a
   physical device where each packet costs a maintenance window — but that is an assumption the
   physical programme must state, not inherit.
4. **The two costs must be reported separately.** Collapsing them into one "efficiency" number would
   have hidden that the rankings are opposed.

## 7. Limits

- **One pool, one class, twelve trials.** The pool is the Phase I baseline pool, designed by the same
  author as the hypotheses. A pool with different group structure could reorder the rankings.
- **Costs are synthetic.** CPU seconds are for a Python simulator; peak memory is `tracemalloc` peak
  for Python allocations only, not process RSS. Absolute values will not transfer to another
  implementation; the *ratios* are the claim.
- **No physical cost.** Physical stimulations are counted, not paid. The synthetic device does not
  model packet loss, timing uncertainty, setup latency, risk or access cost, all of which dominate a
  real experiment.
- **Total-stimulus invariance is a property of this learner design**, not of active learning in
  general. A learner without the exhaustive validation fallback would show a genuine total-cost
  difference between strategies.
- **The 256-member indistinguishable class** is a property of this pool and this hypothesis
  parameterisation, not evidence about any device.
