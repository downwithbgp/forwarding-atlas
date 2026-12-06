# Phase II-B measurement detection limits

**Status:** Real packets through isolated Linux namespaces. **Software timestamps / virtual Ethernet
only** — no PHY, no hardware timestamping, no physical Ethernet, no MT7621 or ER-X claim.
**Branch:** `phase2b/oracle-free-inference`. **Source commit:** `96599bd` (manifest `dirty:false`).
**Artifact:** `analysis/results/phase2b-detection-limits.json` and its manifest.

This asks what the Linux veth/namespace measurement environment can reliably distinguish, not whether
the latent-regime learner is accurate. The replication unit is the **independent trial**, not the
packet: packets within a trial are autocorrelated, and treating them as independent is measured to be
badly anticonservative.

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
| Duration | 163.5 s |

The delay block is bracketed by baseline blocks, and the delay order is shuffled per repetition. The
offered-load block includes a fresh 5 ms condition rather than borrowing the baseline from a different
time. The trial-level test treats each trial's median as one observation; a block bootstrap resamples
contiguous blocks of packets (block size 10); a trial bootstrap resamples whole trials.

## 2. Baseline stability and autocorrelation

| Quantity | Value |
|---|---|
| Median of trial medians | 190.2 µs |
| Between-trial SD | 27.3 µs |
| Between-trial CV | 14.3 % |
| Trial median range | 147.3–255.5 µs |
| Within-trial MAD | 30.3 µs |
| Lag-1 autocorrelation | 0.138 |
| Effective sample size | 62.7 of 100 packets |

The baseline is not a fixed number: trial medians vary by a factor of 1.7 across 20 trials, and the
effective sample size is about 63 packets, not 100. A packet-level test that assumes 100 independent
samples overstates its evidence by roughly 1.6×.

## 3. Delay detection, power and minimum detectable effect

| Injected | Measured effect | Trial p | Power | Analytic MDE | Trials for 80 % | Packet-level "detection" |
|---|---|---|---|---|---|---|
| 50 µs | 62.3 µs | 0.0010 | 0.740 | 67.0 µs | 12 | 100 % |
| 100 µs | 113.3 µs | 0.0005 | 0.995 | 70.4 µs | 4 | 100 % |
| 250 µs | 262.2 µs | 0.0005 | 1.000 | 56.3 µs | 2 | 100 % |
| 500 µs | 527.8 µs | 0.0005 | 1.000 | 57.9 µs | 2 | 100 % |
| 1000 µs | 1035.3 µs | 0.0005 | 1.000 | 60.6 µs | 2 | 100 % |

**Empirical MDE: 100 µs** — the smallest injected delay detected with power ≥ 0.8. The analytic MDE
is 56–70 µs depending on the paired-difference SD, consistent with the empirical result. The 50 µs
condition is **marginal and reported as inconclusive for planning**: it was detected in this run at
p=0.001, but the estimated power is 0.74, below the 0.8 criterion, and 12 trials per group would be
needed to reach 0.8. A single significant p-value is not a reliable planning guarantee.

The measured effect exceeds the nominal injected delay by about 12–35 µs (for example, 250 µs nominal
→ 262.2 µs measured). The nominal delay is not the true measured effect; it adds to the baseline and
includes scheduling/queueing overhead. Power and coverage should target the measured effect.

## 4. Null calibration: which test is trustworthy

| Test | False-positive rate (nominal 5 %) |
|---|---|
| Trial-level permutation on trial medians | **5.2 %** |
| Packet-level permutation on pooled packets | **75 %** |
| Latent-regime inference on two baseline trials | **0 / 50** |
| Null trial-bootstrap CI coverage of zero | **96 %** |

The trial-level test is calibrated: 5.2 % at α=0.05 and 96 % coverage under the null. The packet-level
test is not usable on this environment: 75 % of unchanged baseline pairs are declared different
because autocorrelation and between-trial variation are treated as independent evidence.

The regime-inference false-positive rate was 0/50 in this run. With 50 pairs the one-sided 95 % upper
bound is about 5.8 %, so this is consistent with a small but non-zero risk, not proof of safety. The
p2b_08 negative control (3/3 `inconclusive`) is consistent with this run.

## 5. Offered-load sensitivity

| Offered interval | Median of trial medians | p95 | Between-trial SD |
|---|---|---|---|
| 1 ms | 129.6 µs | 228.2 µs | 13.9 µs |
| 2 ms | 154.4 µs | 290.1 µs | 15.8 µs |
| 5 ms | 175.1 µs | 331.4 µs | 45.0 µs |
| 10 ms | 263.7 µs | 413.9 µs | 35.8 µs |
| 20 ms | 304.5 µs | 465.9 µs | 31.0 µs |

**The baseline latency depends strongly on the offered load:** 129.6 µs at 1 ms versus 304.5 µs at
20 ms, a 2.35× difference, with p95 rising from 228 µs to 466 µs. A comparison across different
offered rates can therefore manufacture an apparent device effect. Every comparison in this phase
holds the offered interval fixed; any future experiment must do the same or report the load change
explicitly.

## 6. Confidence-interval coverage

| Injected | Coverage of nominal delay | Coverage of zero under null |
|---|---|---|
| 50 µs | 0.895 | — |
| 100 µs | 0.950 | — |
| 250 µs | 0.595 | — |
| 500 µs | 0.350 | — |
| 1000 µs | 0.180 | — |
| null | — | **0.960** |

The null coverage is the calibration result: 96 % for a nominal 95 % interval. The effect coverage
against the **nominal** injected delay falls for large delays because the measured effect is larger
than the nominal delay by the 12–35 µs offset described above; the observed CIs do contain the measured
effects. The table is therefore a bias diagnostic, not evidence that the bootstrap is broken. The
parametric bootstrap assumes approximately normal trial medians; it is not a universal guarantee.

## 7. What this establishes and does not

**Establishes:** the trial-level procedure is calibrated; the software-timestamp environment reliably
detects shifts of about 100 µs and larger with 10 trials per condition; 50 µs is marginal; packet-level
tests are invalid under the observed autocorrelation; offered load changes the baseline by more than a
factor of two; and the nominal injected delay is not the measured effect. These are the detection
limits a future physical experiment must respect, not a claim about any physical link.

**Does not establish:** behaviour below ~100 µs, behaviour on physical Ethernet, a Raspberry Pi, the
MT7621 or an ER-X, or behaviour on a different kernel, host or clock. The between-trial SD and the
offered-load dependence are properties of this virtual environment and must be re-measured for any
other apparatus.

## 8. Reproduction and provenance

```bash
.venv/bin/python -m pytest tests/test_detection_limits.py -q
.venv/bin/python -c "from forwarding_atlas.phase2b.detection_limits import run_experiment; run_experiment()"
```

The run manifest records `code.commit = 96599bd` and `dirty: false`: it was built while the tree was
clean, before the result files were written. The artifact and manifest live in `analysis/results/`.
No production ER-X, physical hardware or unrelated namespace was touched; zero `fa-` namespaces
remained after the run.
