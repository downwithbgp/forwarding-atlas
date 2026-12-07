# Focused literature review for Phase II-C

**Scope:** statistical methods for detecting and characterising changes in dependent, heavy-tailed
packet-latency observations without oracle labels. This is a methods review, not a general survey.

## 1. Change-point detection

Killick, Fearnhead and Eckley (2012) introduce PELT, an exact segmentation algorithm with a linear
expected cost under a pruning condition. PELT is attractive when the loss is additive and the penalty
is chosen, but its exactness depends on the pruning assumption and on independent observations within
a segment. It is used here as a **comparator**, not as the default: packet latency is dependent and
the number of changes is not the only question.

Baranowski, Chen and Fryzlewicz (2019) propose narrowest-over-threshold (NOT) detection, which
returns change-point-like features and is designed for multiple changes without a global penalty
tuning. NOT is closer to the problem than a single split, but its threshold calibration still assumes
a noise model; a block-aware null is needed for dependent latency.

Fearnhead and Rigaill (2019) address outliers in change-point detection with a robust loss. This is
directly relevant: Phase II-B's Gaussian mixture over-split skewed latency tails, and a robust loss
is the simplest defence. Haynes, Fearnhead and Eckley (2017) give a computationally efficient
nonparametric approach, which avoids a Gaussian likelihood but still needs a dependence-aware
calibration when observations are autocorrelated.

Fryzlewicz (2014) wild binary segmentation shows that random interval selection can improve multiple
change-point detection over greedy binary segmentation. The Phase II-C design keeps binary
segmentation for interpretability but calibrates the selected model by block permutation rather than
trusting the greedy path.

## 2. Dependence and resampling

The Phase II-B packet-level permutation test produced 59 % false positives on unchanged data. The
literature is unambiguous that exchangeability, not independence alone, is the relevant condition:
moving-block bootstrap (Künsch, 1989), stationary bootstrap (Politis and Romano, 1994) and block
permutation preserve short-range dependence. The block length trades bias against variance and must
be reported. A trial-level bootstrap (resampling whole trials) is valid when trials are independent,
even if packets within a trial are not.

The Phase II-C design therefore uses two levels: whole-trial resampling when repeated trials exist,
and moving-block resampling within a trial otherwise. The block length is a stated function of the
series length, and residual autocorrelation is reported.

## 3. Robust location, scale and heavy tails

The median and median absolute deviation (Hampel, 1974; Rousseeuw and Croux, 1993) are robust to
skew and outliers. Latency distributions are right-skewed and clipped at zero; a Gaussian mixture is a
poor default. A robust median-shift statistic with a block bootstrap interval is simpler and more
interpretable. A scale/tail contrast is needed for distributional changes that do not move the
median.

Heteroskedasticity is not a nuisance to be averaged away: a change in variance can be the observable
signature of queueing or scheduling. The contract therefore reports location and scale changes
separately and does not force a location-only answer.

## 4. Missingness and loss

Little and Rubin's taxonomy is the relevant frame: loss can be missing completely at random, missing
at random, or missing not at random. Packet loss in a forwarding experiment is often informative —
overflow loss is a consequence of the queue state. Treating lost packets as absent latency samples
discards evidence. The Phase II-C contract keeps delivery/loss as a separate channel, reports the
loss rate, and returns `invalid_observation_conditions` when the observation process is too degraded
to support inference.

## 5. Step versus trend versus transient

A piecewise-constant model will approximate a ramp with steps; Phase II-B's `gradual-transition`
failure is exactly this. The literature on segmented regression and on change-point-like features
(Baranowski et al., 2019) supports fitting a local trend and comparing it with a step model rather
than assuming a step. A transient requires a return-to-baseline test, and a recurring pattern requires
at least two completed cycles.

## 6. Effect size, uncertainty and multiple testing

A p-value is not an effect size. The design reports the median shift and a block-bootstrap interval,
plus a relative effect. Candidate change points create a multiple-testing problem; a max-statistic
permutation calibration controls the family-wise error without a Bonferroni approximation that would
be very conservative under dependence. Where several metrics are reported, the protocol separates
them rather than collapsing them into one verdict.

## 7. Why not a Gaussian mixture or an HMM?

A Gaussian mixture assumes a parametric component shape and a fixed number of components selected by
BIC. Phase II-B showed it over-splitting skewed baseline and delayed groups. An HMM adds a hidden
state process and a transition model that the experiment does not identify; it would make the
architecture claim easier to state and harder to justify. Neither is selected for `phase2c-v1`.
PELT and a robust location-change detector are retained as benchmarks because they are simple,
established and falsifiable.

## 8. Selection

`phase2c-v1` selects:

- robust median/MAD statistics;
- block permutation for the null and block bootstrap for intervals;
- binary segmentation with a BIC-style penalty and a minimum segment length;
- a separate shape classifier (step, trend, transient, distributional, recurring, multiple,
  unresolved);
- loss/availability as a separate channel;
- a calibrated Level 1 test, with Level 2–5 reported independently.

The methodology ADR records the assumptions and the conditions under which each choice fails.

## References

- Baranowski, R., Chen, Y. and Fryzlewicz, P. (2019). Narrowest-over-threshold detection of multiple
  change points and change-point-like features. *JRSS B* 81(3), 649–672.
- Fearnhead, P. and Rigaill, G. (2019). Changepoint detection in the presence of outliers. *JASA*
  114(525), 169–183.
- Fryzlewicz, P. (2014). Wild binary segmentation for multiple change-point detection. *Annals of
  Statistics* 42(6), 2243–2281.
- Hampel, F. R. (1974). The influence curve and its role in robust estimation. *JASA* 69(346),
  383–393.
- Haynes, K., Fearnhead, P. and Eckley, I. A. (2017). A computationally efficient nonparametric
  approach for changepoint detection. *Statistics and Computing* 27, 1293–1305.
- Killick, R., Fearnhead, P. and Eckley, I. A. (2012). Optimal detection of changepoints with a
  linear computational cost. *JASA* 107(500), 1590–1598.
- Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals
  of Statistics* 17(3), 1217–1241.
- Little, R. J. A. and Rubin, D. B. (2019). *Statistical Analysis with Missing Data*, 3rd ed.
- Politis, D. N. and Romano, J. P. (1994). The stationary bootstrap. *JASA* 89(428), 1303–1313.
- Rousseeuw, P. J. and Croux, C. (1993). Alternatives to the median absolute deviation. *JASA*
  88(424), 1273–1283.
