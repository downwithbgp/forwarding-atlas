# Phase II-B Linux forwarding surrogate

**Status:** Real packets through isolated Linux network namespaces. **Software forwarding only** — no
physical Ethernet, no hardware timestamping, no PHY, no MT7621 and no hardware-acceleration claim.
**Branch:** `phase2b/oracle-free-inference`. **Source commit:** `b862841` (manifest `dirty: false`, result hash `1c1a343d`).
**Artifact:** `analysis/results/phase2b-linux-surrogate.json` and its manifest.
**Dataset class:** **Historical evaluation data.** The outcomes are known and will inform Phase II-C
development, so this dataset is not independent confirmatory evidence for any corrected learner. It
may be used for diagnosis and regression testing only.

## 1. What was run

Three disposable namespaces (`fa-<tag>-gen`, `-dut`, `-recv`) connected by two veth pairs, with the
middle namespace forwarding IPv6 between the other two. The harness was qualified by the Phase II-A
measurement controls and by `tests/test_netns.py`. It creates only namespaced resources with a random
per-run tag, deletes them by exact name, and left no `fa-` namespace behind.

| Property | Value |
|---|---|
| Kernel | `6.8.0-149-generic` |
| Machine | `x86_64` |
| Python | 3.12.3 |
| Link | virtual Ethernet (veth) on one kernel |
| Clock | shared `CLOCK_MONOTONIC` across all three namespaces |
| Hardware timestamping | none |
| Physical Ethernet | none |
| Trials | 18 (6 scenarios × 3 repetitions) |
| Observations | 3,150 packet observations, 429 lost |
| Duration | 105 s |

The shared clock is a convenience that does **not** exist across physical hosts: a one-way delay is
computable here without clock synchronisation. That convenience is precisely why these numbers cannot
be carried over to a physical DUT.

## 2. Frozen learner and oracle-free contract

The learner was fixed before the held-out rows were produced:

```text
method: infer_regimes
max_regimes: 4
seed: 0
transform: none
minimum delivered observations: 6
```

The inference receives only `PhysicalObservation` values: delivered or not, egress port, payload tag,
latency and sequence. It cannot receive a qdisc configuration, a trial label or the ground-truth
regime. The `predict` function's only parameter is `observations`; a test asserts it. Lost sequence
numbers are present as `delivered=False` observations with no latency.

The calibration probe that chose the scenario parameters is not the evaluation. It established that
the harness could see a 6 ms delay and that a token-bucket shaper produced a within-trial transition.
No learner parameter was changed after the held-out run.

## 3. Scenarios and results

| Scenario | Ground truth | Measurement effect | Verdicts (3 reps) | Expected | Match |
|---|---|---|---|---|---|
| distinguishable | plain forwarding vs 6 ms DUT delay | medians 143–175 µs vs 6.18–6.25 ms; ratio 35.3–43.6×; non-overlapping; p=0.0025 | `inconclusive` ×3 | `multiple-regimes` | **0/3** |
| indistinguishable | 5 ms delay vs 5 ms + non-binding 1 Gbit/s rate | medians within 0.8 %; distributions overlap | `inconclusive` ×3 | `not-multiple` | 3/3 |
| stateful | token-bucket queue, initially full then overflowing | first-half 154–328 µs vs second-half 71.3 ms; ratio 217–463×; 46.5 % loss | `inconclusive` ×3 | `multiple-regimes` | **0/3** |
| apparatus-change | DUT unchanged; 6 ms delay on generator egress | medians 169–258 µs vs 6.18–6.21 ms; ratio 24.1–36.5×; non-overlapping | `inconclusive` ×3 | any; device claim refused | 3/3 |
| negative-control | no change | median ratios 1.01–1.35; overlapping | `inconclusive` ×2, `multiple` ×1 | `not-multiple` | 2/3 |
| forwarding-disabled | no forwarding | 50 sent, 0 received, 100 % loss, no latency samples | `inconclusive` ×3 | `inconclusive` | 3/3 |

Overall 11/18 rows match, but that aggregate is misleading: it includes the apparatus `any` case and
the two negative controls. **The two scenarios that ask the learner to detect a positive regime both
fail, 0/3.** An always-inconclusive predictor would match 12 of the 18 rows under the declared criteria
(the `not-multiple`, `inconclusive` and `any` rows), more than the frozen learner's 11. The match rate
is therefore not evidence of skill; the per-scenario verdicts are the result.

## 4. What the measurement establishes

The measurement apparatus clearly sees every effect it was asked to produce:

- **Distinguishable configurations are distinguishable.** The plain-forwarding and delayed groups do
  not overlap: every baseline sample is below 0.5 ms and every delayed sample is above 6.1 ms. The
  median ratio is 36–44× and the permutation test is at its 400-permutation floor (p=0.0025).
- **The stateful queue is visibly stateful.** The first half of the token-bucket trial has a median of
  154–328 µs; the second half is 71.3 ms, a 217–463× shift, with 46.5 % loss from queue overflow.
  The transition is real and large, not a noise artefact.
- **The apparatus-only change is the same size as the device change.** A 6 ms delay on the
  generator's egress produces a 24–37× median shift with the DUT untouched. One-way latency alone
  cannot tell the two apart.
- **The negative controls mostly behave.** Two unchanged baseline trials stay within a 1.01–1.35× median
  ratio and are inconclusive; one baseline pair is reported as multiple regimes (ratio 1.007). That is
  one false positive in three, and it is reported rather than smoothed. Disabling forwarding loses
  every probe, and the inference returns `inconclusive` for lack of delivered samples.

These are **performance-level** statements: what was observed under a stated configuration. They are
not latent-state or architecture claims.

## 5. What the inference fails to establish — the principal negative finding

The frozen latent-regime method does not turn the measurement effects into verdicts:

- **Clear two-regime case → `inconclusive` in 3/3.** The measurement has two non-overlapping groups
  and a 35–44× median ratio, but the change-point and mixture methods disagree about the count
  (calibration: change-point 2, mixture 4). The consensus rule therefore refuses to answer. This is a
  false negative on an effect that a simple threshold would classify perfectly.
- **Stateful transition → `inconclusive` in 3/3.** A 217–463× within-trial shift and 46.5 % loss are
  not resolved into regimes. The queue builds gradually and the latency-only method has no
  transition-shape test; the loss channel is not used by the regime inference at all.
- **Deliberately close pair → `inconclusive` in 3/3 in this run.** Two configurations whose medians
  differ by 0.3–0.8 % were not confidently split. The negative control below shows the method can still
  over-split baseline data.
- **Negative control → one false positive in 3.** Two of the three held-out negative-control trials
  were `inconclusive`; one was reported as `multiple-regimes` with medians 199.1 vs 200.5 µs (ratio
  1.007). The calibration probe also over-split a baseline pair once, so this is a stability finding,
  not a guarantee: the method can over-split baseline data depending on the particular trials.

A log-transform sensitivity check during calibration reduced the negative-control false positive but
did not resolve the clear-step false negative. It is **not** the frozen pipeline and is not used for
the held-out verdicts. The generalisable correction — dependence-aware (autocorrelation, trial
heterogeneity and clustering), heavy-tail-aware model
selection with a real transition-shape test — is left to the detection-limits work (p2b_09) and future
inference work, rather than tuned here after seeing the held-out rows.

**The real-data inference qualification therefore fails on this evaluation.** The measurement
establishes both clear positive effects and the frozen learner returns `inconclusive` in 3/3 for each.
This negative result is preserved. Because these outcomes are now known, the dataset is historical
evaluation data and cannot serve as independent confirmatory evidence for the Phase II-C correction.

## 6. Attribution: the apparatus control works

The apparatus-change scenario is the one where the policy matters most:

- The measurement shows a 6 ms shift, indistinguishable in magnitude from the DUT delay.
- The DUT configuration never changed; only the generator's egress qdisc changed.
- `AttributionEvidence(controlled_apparatus=False, structural_analysis=False)` licenses neither a
  statistical-variation claim nor a discrete-state claim. Both are refused.

A latent-variation claim is licensed only where the frozen method produced a non-inconclusive
structural result and the apparatus was controlled. In this run that is the one negative-control
`multiple-regimes` row; the inconclusive and no-observation rows license neither a variation nor a
discrete-state claim. The discrete-state claim is refused in all 18 rows because the method has no
transition-shape test. That is the p2b_06 policy doing its job: a timing cluster is not proof of a
discrete state, and a measured shift is not proof of a device change when the apparatus moved.

## 7. Limitations and non-claims

- **Virtual Ethernet on one kernel.** No PHY, NIC, switch fabric, hardware timestamping or physical
  calibration. Nothing here extrapolates to physical Ethernet, a Raspberry Pi, the MT7621 or an ER-X.
- **Shared `CLOCK_MONOTONIC`.** One-way delay is available without synchronisation here; that
  convenience disappears across hosts.
- **Software qdiscs, not forwarding architectures.** The "regimes" are `netem` delay, `netem`
  delay-plus-rate and a `tbf` token bucket. A Linux qdisc is not hardware acceleration.
- **Loss is a separate channel.** The stateful trial loses 46.5 % of probes; the latency-only regime
  inference ignores that observable entirely.
- **Three repetitions.** The rates are descriptive of these 18 rows, not estimates of a population.
- **The close pair is statistically but not behaviourally distinguishable.** With 100 packets, a
  0.3–0.6 % median difference can have a small permutation p-value; significance is not a regime.
- **The negative control is not a guarantee.** One of the three held-out negative-control trials was
  reported as multiple regimes, and the calibration probe over-split a baseline pair once. Stability
  across more repetitions remains open.
- **No physical experiment has been performed.** This is software-surrogate evidence.

## 8. Reproduction and provenance

```bash
# Unit tests, no privileges
.venv/bin/python -m pytest tests/test_linux_surrogate.py -q

# Full held-out experiment (creates and removes only fa-<tag> namespaces)
.venv/bin/python -c "from forwarding_atlas.phase2b.linux_surrogate import run_experiment; run_experiment(repetitions=3)"
```

The run manifest records `code.commit = b862841`, `dirty: false` and result hash `1c1a343d`: the
manifest was built while the tree was clean, before the result files were written, so the artifact
names the source snapshot that produced it. The result JSON and manifest live in `analysis/results/`.

No production ER-X, no physical hardware, no existing namespace, interface or unrelated resource was
contacted or modified. Namespace cleanup was verified: zero `fa-` namespaces remained after the run.
