# Phase II-B measurement detection limits

**Status:** Real packets through isolated Linux namespaces. **Software timestamps / virtual Ethernet
only** — no PHY, no hardware timestamping, no physical Ethernet, no MT7621 or ER-X claim.
**Branch:** `phase2b/oracle-free-inference`. **Source commit:** `f1df8d7` (manifest `dirty:false`,
result hash `afd92132`).
**Artifact:** `analysis/results/phase2b-detection-limits.json` and its manifest.

This asks what the Linux veth/namespace measurement environment can reliably distinguish, not whether
the latent-regime learner is accurate. The replication unit is the **independent trial**, not the
packet: packets within a trial are autocorrelated, their parent trials differ, and pooling ignores
that clustering. Treating packets as independent is measured to be badly anticonservative; the
experiment does not identify how much of the inflation each dependence source contributes.

## 1. Design

| Element | Value |
|---|---|
| Baseline trials | 20 independent trials, 100 packets each, 5 ms offered interval |
| Injected delays | 50, 100, 250, 500, 1000 µs, 10 trials each |
| Offered-load conditions | 1, 2, 5, 10, 20 ms, 10 trials each |
| Environment | kernel 6.8.0-149-generic, x86_64, Python 3.12.3 |
| Link | veth on one kernel |
| Clock | shared `CLOCK_MONOTONIC`; no hardware timestamping |
| Observations | 12,000 delivered packet latencies |
| Duration | 165.7 s |

The delay block is bracketed by baseline blocks, and the delay order is shuffled per repetition. The
offered-load block includes a fresh 5 ms condition rather than borrowing the baseline from a different
time. The design is **unpaired**: the first baseline block precedes the delay block, so matching delay
trials to baseline trials by repetition would carry block drift rather than a paired contrast. The
trial-level test treats each trial's median as one observation; a block bootstrap resamples contiguous
blocks of packets (block size 10); a trial bootstrap resamples whole trials.

## 2. Baseline stability and autocorrelation

| Quantity | Value |
|---|---|
| Median of trial medians | 181.1 µs |
| Between-trial SD | 26.6 µs |
| Between-trial CV | 14.5 % |
| Trial median range | 150.6–249.8 µs |
| Within-trial MAD | 29.9 µs |
| Lag-1 autocorrelation | 0.141 |
| Effective sample size | 63.5 of 100 packets |

The baseline is not a fixed number: trial medians vary by a factor of 1.66 across 20 trials, and the
effective sample size is about 64 packets, not 100. A packet-level test that assumes 100 independent
samples overstates its evidence by roughly 1.6×. The effective-sample-size calculation addresses
autocorrelation only; the between-trial spread is a separate violation of packet exchangeability and
is not captured by that factor.

## 3. Delay detection, power and effect-size coverage

| Injected | Measured effect | Trial p | Post-hoc power | Prospective planning MDE | Trials for observed effect | Packet-level "detection" |
|---|---|---|---|---|---|---|
| 50 µs | 44.1 µs | 0.0020 | 0.909 | 33.3 µs | 6 | 100 % |
| 100 µs | 107.9 µs | 0.0005 | 1.000 | 33.3 µs | 2 | 100 % |
| 250 µs | 258.0 µs | 0.0005 | 1.000 | 33.3 µs | 2 | 100 % |
| 500 µs | 537.4 µs | 0.0005 | 1.000 | 33.3 µs | 2 | 100 % |
| 1000 µs | 1005.6 µs | 0.0005 | 1.000 | 33.3 µs | 2 | 100 % |

**Smallest tested effect successfully detected: 50 µs.** This is the smallest delay tested; it was
detected at p=0.002, with a measured effect of 44.1 µs. A single successful detection at one effect
size does not establish a detection threshold or a minimum detectable effect.

**Prospective planning MDE: 33.3 µs.** This is a design calculation from the observed baseline
between-trial SD (26.6 µs) with ten trials per group, a two-sided α=0.05 test and 80 % power under a
normal approximation. It states what that design would be expected to detect if its assumptions held.
It is not an estimate of the true MDE and does not bound the smallest effect the procedure can detect.

**Empirically established detection power: none as a function of effect size.** The 50 µs condition's
post-hoc power of 0.909 uses the observed pooled spread and describes this run only; it is not a
prospective guarantee and does not establish the power at any other effect size. The 100 µs and larger
conditions are detected at the permutation floor (p=0.0005) with post-hoc power 1.000, again for this
run. No power curve was estimated.

**Untested or insufficiently sampled effect sizes:** every delay below 50 µs is untested, including
the 33.3–50 µs region. The experiment therefore cannot say whether any effect in that region would be
detected, and it cannot place a threshold more precisely than "50 µs was detected in this run".

The measured effect differs from the nominal injected delay by −6 to +37 µs (for example, 500 µs
nominal → 537.4 µs measured). The nominal delay is not the true measured effect; it adds to the
baseline and includes scheduling/queueing overhead. Power and coverage should target the measured
effect.

## 4. Null calibration: which test is trustworthy

| Test | False-positive rate (nominal 5 %) |
|---|---|
| Trial-level permutation on trial medians | **4.3 %** |
| Packet-level permutation on pooled packets | **59 %** |
| Latent-regime inference on two baseline trials | **12 % (6/50)** |
| Null trial-bootstrap CI coverage of zero | **95.6 %** |

The trial-level test is calibrated **in the evaluated conditions** (20 baseline trials, 5 ms offered
interval, 100 packets per trial, this host and kernel): 4.3 % false positives at α=0.05 and 95.6 %
coverage under the null. This is not a universal calibration; a different sample size, dependence
structure or environment need not preserve it. The 4.3 % and 95.6 % figures are resampling
diagnostics over 1000 dependent resplits of the same 20 baselines, not an independent-trial binomial
estimate.

The packet-level test is not usable on this environment: 59 % of unchanged baseline pairs are
declared different. The permutation assumes that packets are exchangeable between the two samples.
That assumption fails here in at least three ways: (i) packets within a trial are autocorrelated
(lag-1 0.141; effective sample size 63.5/100); (ii) trial medians differ substantially
(150.6–249.8 µs, between-trial SD 26.6 µs), so packets clustered by trial are not exchangeable across
trials; and (iii) the pooled analysis ignores the trial cluster, treating groups of dependent
observations as independent evidence. Drift or other nonstationarity between blocks may contribute
further. The experiment measures the resulting 59 % but does **not** apportion it among these
contributors; a claim that autocorrelation alone explains the inflation is not supported by this
design.

The regime-inference false-positive rate was 12 % (6/50) in this run. With 50 pairs the confidence
interval is wide; this is consistent with a small but non-zero risk, not proof of safety. The p2b_08
negative control (one false positive in three) is consistent with this run.

## 5. Offered-load sensitivity

| Offered interval | Median of trial medians | p95 | Between-trial SD |
|---|---|---|---|
| 1 ms | 129.7 µs | 205.9 µs | 22.8 µs |
| 2 ms | 150.0 µs | 254.3 µs | 12.4 µs |
| 5 ms | 194.3 µs | 350.4 µs | 27.9 µs |
| 10 ms | 247.8 µs | 438.4 µs | 28.4 µs |
| 20 ms | 302.5 µs | 537.0 µs | 17.5 µs |

**The baseline latency depends strongly on the offered load:** 129.7 µs at 1 ms versus 302.5 µs at
20 ms, a 2.33× difference, with p95 rising from 206 µs to 537 µs. A comparison across different
offered rates can therefore manufacture an apparent device effect. Every comparison in this phase
holds the offered interval fixed; any future experiment must do the same or report the load change
explicitly.

## 6. Confidence-interval coverage

| Injected | Coverage of nominal delay | Coverage of zero under null |
|---|---|---|
| 50 µs | 0.950 | — |
| 100 µs | 0.960 | — |
| 250 µs | 0.815 | — |
| 500 µs | 0.065 | — |
| 1000 µs | 0.945 | — |
| null | — | **0.956** |

The null coverage is the calibration result: 95.6 % for a nominal 95 % interval. The effect coverage
against the **nominal** injected delay is a bias diagnostic, not evidence that the bootstrap is broken:
the measured effect can be below or above the nominal delay. The 500 µs case is the clearest: the
measured effect is 537.4 µs, 37 µs above nominal, and the observed CI [525.2, 545.4] µs excludes the
nominal 500 µs, so the nominal-delay coverage is 0.065 even though the CI contains the measured effect.
The 1000 µs case is close to nominal and covers 0.945. The parametric bootstrap assumes approximately
normal trial medians; it is not a universal guarantee.

## 7. What this establishes and does not

**Establishes:** the trial-level procedure is calibrated; a 50 µs shift was detected with ten trials
per condition (the smallest delay tested), with a measured effect of 44.1 µs; the prospective planning
MDE from baseline noise is 33.3 µs under the stated design assumptions; packet-level tests are invalid
when exchangeability is violated by autocorrelation, between-trial heterogeneity and clustering (the
59 % is measured, not apportioned); offered load changes the baseline by 2.33×; and the nominal
injected delay is not the measured effect. These are detection-limit findings
for this environment, not a claim about any physical link.

**Does not establish:** detection probability below 50 µs (the 33.3–50 µs region and below are
untested), an empirical power curve, a universal detection threshold, behaviour on physical Ethernet,
a Raspberry Pi, the MT7621 or an ER-X, or behaviour on a different kernel, host or clock. The
between-trial SD and the offered-load dependence are properties of this virtual environment and must be
re-measured for any other apparatus.

## 8. Reproduction and provenance

```bash
.venv/bin/python -m pytest tests/test_detection_limits.py -q
.venv/bin/python -c "from forwarding_atlas.phase2b.detection_limits import run_experiment; run_experiment()"
```

The run manifest records `code.commit = f1df8d7`, `dirty: false` and result hash `afd92132`: it was
built while the tree was clean, before the result files were written. The artifact and manifest live in
`analysis/results/`. No production ER-X, physical hardware or unrelated namespace was touched; zero
`fa-` namespaces remained after the run.
