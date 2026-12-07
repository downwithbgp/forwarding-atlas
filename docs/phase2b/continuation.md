# Phase II-B continuation record

**Purpose.** Durable handoff for this phase: current task, exact commits, decisions, known failures,
artifacts, verification commands and the next executable action. Update after every verified milestone.

**Updated:** after Phase II-B closure and merge.

## 1. Position

- Repository: `forwarding-atlas`
- Accepted `main` after merge: `c703d2ce5f757a021d49e444d241066111ef48d5`
- Accepted tree: `b1bcac63994e07f6afc3dfea7d594ba6a63eb7c5`
- Phase II-B branch head: `63ecf265634544c798fb47b1c101f1cb044778fa`
- Working tree: clean.
- 33 Phase II-B commits are SSH-signed (`G`); the GitHub merge commit is unsigned (`E`).
- Closure record: [`closure-record.md`](closure-record.md).

## 2. Completed work

| Task | Commit | Result |
|---|---|---|
| p2b_00 | branch only | Development branch from published baseline `629e693`. |
| p2b_01 | `0f76d80` | Baseline reconciled. Published = local = `629e693`; Phase II-A artifact recomputes byte-for-byte. The 16-vs-14 count is explained: 16 case records = 10 first-pass + 4 blind + 2 controlled coverage probes; only 14 are scored because the 2 probes evaluate one device against two pools. Provenance caveat recorded: result manifests name the generation-time commit and `dirty: true`. |
| p2b_02 | `418fdc2` | Versioned selector correction. Root cause: selector only queried stimuli that split survivors, so a stimulus on which all survivors agree — and which can refute them all — was never queried. `CorrectedLearner` adds a refutation phase; `RuleLearner` untouched. Bare `ambiguous` replaced by an eight-cause taxonomy (seven non-identified). 13/14 verdicts preserved, exactly 1 intended change, 0 false refutations. |
| p2b_03 | `239f873` | Oracle-free observation interface. `PhysicalObservation` has no field that can carry a path class. Device separated from apparatus. Labels are not exposed in the observer's two-callable surface; the closures append to the log, an API-level quarantine with a documented closure residual risk. |
| p2b_04 | `a48fc68` | Latent processing-regime inference. Four interpretable methods; labels statistical only; count estimated 1–4; `inconclusive` first-class. CUSUM replaces Wald SPRT after a test showed SPRT settles on the null and never reports a later shift. |
| p2b_05 | `4089b13` | Eleven synthetic observation environments with measurement-channel models. 8/11 match declared expectations; the four cases carrying the scientific argument behave correctly. Three over-splitting failures preserved. Additive jitter artefact found and removed; jitter is multiplicative with CV capped at 0.5. |
| p2b_06 | `9830829` | Architectural attribution controls. Three-level licensing policy (performance / latent state / architecture); five controls; three intervention probes. All five tempting claims refused; ambiguity preserved. No physical claim. |
| p2b_07 | `0c42eae` | Experimental efficiency. Six validation approaches against a fixed learning phase on four scenarios, 20 paired trials each. Exhaustive is complete over the pool (25 stimuli when the model is correct); adaptive costs the same there and only saves under misspecification (7 vs 13.1). Random k=5 falsely accepts 40% of misspecified trials; risk 0.35 20%; cost-aware budget 10 100%, budget 12 0%. In refute-all, random reports false ambiguity 35% and cost-aware 100% although one unanimous stimulus refutes both survivors. All six preserve in-class ambiguity 20/20. |
| p2b_08 | `18b3faa`, `a405cbc`, `a468a86`, `2e9d5bc`, `b862841`, `c0d0607` | Linux forwarding surrogate. Three isolated namespaces + two veth pairs; real IPv6 packets; 6 scenarios × 3 reps; frozen raw `infer_regimes`; oracle-free `PhysicalObservation` traces. Measurement establishes every effect (DUT delay 35–44× non-overlapping; stateful 217–463× within-trial shift with 46.5% loss; apparatus-only delay 24–37×). Inference fails both positive-detection scenarios 0/3 (inconclusive on the clear 6 ms step and the stateful queue) and reports multiple once on the negative control (close pair inconclusive 3/3). Negative control 2/3, forwarding-disabled 3/3; apparatus-change claims refused. An always-inconclusive predictor would match 12/18, above the frozen learner's 11. Manifest `dirty:false`, source `b862841`, result hash `1c1a343d`; no `fa-` namespaces left. The result is validated by a dedicated `linux-surrogate` schema; the manifest records `candidate_pool_id: not-applicable: linux namespaces`. |
| p2b_09 | `605739c`, `96599bd`, `b862841`, `f1df8d7`, `728d087` | Measurement detection limits. Unpaired design (the pre-delay baseline block is not paired with the delay block); 20 baseline + 50 delay + 50 load trials, 12,000 observations, 165.7 s. Baseline median 181.1 µs, between-trial SD 26.6 µs (CV 14.5%), lag-1 0.141, effective sample size 63.5/100. Trial-level test calibrated in the evaluated conditions (4.3% FP, 95.6% null CI coverage); packet-level test 59% FP and unusable under violated exchangeability; regime-inference null 12% (6/50). Smallest tested effect detected 50 µs (p=0.002, post-hoc power 0.909 for this run); prospective planning MDE 33.3 µs under stated assumptions, not a bound on the true MDE; effects below 50 µs untested and no empirical power curve. Offered load changes baseline 2.33× (129.7 µs at 1 ms vs 302.5 µs at 20 ms). Measured effect differs from nominal delay by −6 to +37 µs; nominal-delay coverage is a bias diagnostic. Artifact source `f1df8d7`, `dirty:false`, result hash `afd92132`; no `fa-` namespaces left. |
| p2b_10 | `405a86b` | No-purchase single-ER-X roadmap. Six intrusion classes (passive, nonintrusive active, shared-resource-affecting, configuration-affecting, disruptive, recovery-sensitive); Q0–Q7 mapped to what one production unit could address in a future authorized maintenance window with temporary physical isolation; VLAN explicitly rejected as isolation; owner-input checklist; second ER-X optional, not a dependency. No contact, no purchase, no physical claim. |
| p2b_11 | `dc0212b` | Manuscript extension. Added oracle-free observation, selector correction, latent-regime inference, validation efficiency, eleven observation environments, attribution controls, the Linux surrogate, detection limits and the single-ER-X roadmap to sections 06–10; extended the abstract and conclusion; registered evidence tags E12–E20 with artifact/commit/result-hash entries. PDF builds at 29 pages. No physical result, no novelty claim; synthetic/software/physical separation preserved. |

| p2b_12 | `b9a48db` | Full qualification and public PR. Full regression suite green; privileged isolated tests green (`FORWARDING_ATLAS_NETNS=1`, `FORWARDING_ATLAS_REQUIRE_NETNS=1`); ruff, format, schema validation and the 29-page manuscript build green; all branch commits signed; no secrets, private IPv4 or host paths; zero `fa-` namespaces. Three independent review passes; blocking provenance and scientific-consistency findings fixed. PR: https://github.com/downwithbgp/forwarding-atlas/pull/1. No merge, tag or release; stops at the owner review gate. |
## 3. Outstanding work
- **Phase II-B is accepted and merged.** The merge commit is `c703d2c`; no tag or release exists.
  The next phase is Phase II-C on a new branch. There is no remaining Phase II-B code action.

## 4. Scientific decisions and rationale

- **Versioned correction, not in-place mutation.** The published Phase II-A learner and its fingerprint
  remain reproducible; `RuleLearner` is untouched and `CorrectedLearner` is a new class.
- **No acceleration assumption.** Regimes are statistical groupings; labels are `regime-0`, `regime-1`,
  never fast/slow/hardware. `inconclusive` is a valid result.
- **Observation alphabet is closed by type.** `PhysicalObservation` cannot carry a path class; adding
  one is a test failure.
- **Device and apparatus are separate objects.** This makes observationally identical architectures,
  apparatus-only changes and gradual transitions expressible.
- **Failures are preserved, not tuned away.** The three p2b_05 mismatches are documented as findings.
  A step-versus-trend mitigation was prototyped but reverted because it still rejected genuine
  three-block step data; the committed state is the tested one.
- **Attribution needs more than a partition.** A path claim requires a discriminating intervention and
  elimination of alternatives; a component claim additionally requires component-isolating evidence.
- **Ambiguity is preserved.** Where the interface cannot distinguish candidates, the control records
  that fact instead of choosing the more flattering explanation.
- **Validation guarantees are not interchangeable.** Exhaustive is complete over the pool; random and
  risk give rate bounds; coverage is conditional on its feature model; cost-aware bounds cost only.
  None of these is universal behavioural correctness.
- **A refutation probe is a distinct act from a split.** A unanimous stimulus can refute every
  survivor; a split-only search never asks it. p2b_07 measures the resulting false ambiguity.
- **Cost is not error.** The cheapest validations are the least safe; the trade-off is reported as a
  dial (risk threshold, stimulus budget), not as a single best method.
- **Independent trials are the replication unit.** Packets within a trial are autocorrelated and
  clustered by trial, and trial medians differ; the packet-level permutation assumes exchangeability
  and is reported only to expose its 59% false-positive rate, not as evidence. The experiment does
  not apportion that inflation among autocorrelation, trial-level heterogeneity and clustering.
- **Offered load must be matched.** Baseline latency changes 2.33× between 1 ms and 20 ms offered
  intervals; a load difference can mimic a device effect.
- **The nominal delay is not the measured effect.** The measured shift differs from the injected delay
  by −6 to +37 µs; power and coverage target the measured effect, and nominal-delay coverage is a bias
  diagnostic.
- **One production unit is a scoping constraint, not a purchase dependency.** The roadmap classifies
  experiments by intrusion and states what a future authorized window could address; questions that
  genuinely need dedicated hardware remain open rather than blocking the phase.
- **A VLAN is not isolation.** Shared forwarding resources remain shared; only temporary physical
  isolation or a dedicated unit changes that.
- **The Linux surrogate is historical evaluation data.** Its outcomes are known and will inform
  Phase II-C development, so it is not independent confirmatory evidence for the corrected learner.
  It may be used for diagnosis and regression testing only. The real-data inference qualification
  failed on this evaluation (0/3 on each clear positive scenario, one false positive in three
  negative controls), and that negative result is preserved.
- **The manuscript keeps the evidence types apart.** Synthetic, software-surrogate and physical claims
  are labelled separately; Phase II-B adds negative findings and the measurement/inference gap rather
  than smoothing them over. No novelty claim is made.
- **Three independent reviews closed the provenance and consistency gaps.** The first pass found
  blocking generation-time commit and dirty-manifest issues; the second and third found stale
  pre-regeneration numbers in the manuscript, roadmap and continuation. All are fixed and verified
  against the committed artifacts.
- **Measurement and inference are separate claims.** The Linux surrogate establishes the effects at the
  performance level; the frozen latent-regime method fails to convert them into verdicts. The failure
  is reported as the principal negative finding, not tuned away.
- **Real-data failures are preserved.** The clear-step false negative, the stateful false negative and
  the negative-control false positive are documented; a log-transform sensitivity did not resolve them and is
  not the frozen pipeline.
- **Apparatus control is enforced.** When the generator-side qdisc changes and the DUT does not, the
  attribution policy refuses both latent-variation and discrete-state claims.

## 5. Known failures and limitations

- `stable-single-regime` → `inconclusive` (change-point finds a short tail segment; mixture says one).
- `gradual-transition` → `multiple-regimes` (a piecewise-constant model approximates a ramp).
- `three-regimes` → `inconclusive` (mixture over-splits to four; methods disagree).
- A 20 % mid-run clock-drift step makes the structural method report two regimes on a one-regime
  device. The attribution policy catches it by refusing every device-state claim when the apparatus was
  not controlled.
- Overlapping architectures (20 ns apart at 20 % CV) are not separable at 120 packets: nearest-mean
  accuracy 0.529, aggregate permutation p=0.082, per-device inference `inconclusive`.
- Validation rates are synthetic, deterministic and pool-specific (1,024-hypothesis class; baseline
  and ambiguous pools; 20 trials). No noise or nondeterminism is modelled.
- Random k=5 has a 45.1% one-sided 95% upper bound on the counterexample rate, too weak for a unique
  identity claim. Risk 0.20 needs 14 clean tests but only 8 remain, so it is exhaustive in practice,
  not a confidence-bound result.
- Linux surrogate: veth on one kernel, software timestamps, shared `CLOCK_MONOTONIC`, no PHY or
  hardware timestamping; kernel 6.8.0-149-generic, x86_64, 3 repetitions.
- Frozen raw-latency inference on real veth data: clear 6 ms step → `inconclusive` 3/3 (change-point
  vs mixture disagreement); stateful TBF transition → `inconclusive` 3/3; close pair → inconclusive
  3/3; negative control → one false positive in 3 (2/3 inconclusive). The method can still over-split
  baseline data, so the control is not a guarantee.
- Detection limits: with 10 trials per condition the smallest tested effect detected is 50 µs (p=0.002,
  post-hoc power 0.909 for this run). The prospective planning MDE from baseline noise is 33.3 µs
  under the stated design assumptions; it is not a bound on the true MDE. Detection power was not
  established as a function of effect size, and effects below 50 µs (including the 33.3–50 µs
  region) are untested.
- Packet-level permutation tests are invalid here: 59% false positives on unchanged baseline pairs
  under α=0.05. The trial-level test is calibrated in the evaluated conditions (4.3%, null CI coverage
  95.6%); that is not a universal calibration.
- Regime-inference null rate was 12% (6/50), not proof of zero risk.
- The veth environment's baseline depends on offered load (2.33× from 1 ms to 20 ms); all
  comparisons here are load-matched.
- No physical experiment has been performed. Nothing here establishes a physical architecture, path or
  component.

## 6. Artifacts

- `manuscript/main.tex`, `manuscript/sections/06`–`10`, `appendix-traceability.tex`, `README.md` —
  Phase II-B manuscript extension (29-page build).
- `docs/phase2b/single-er-x-roadmap.md` — no-purchase single-ER-X roadmap.
- `src/forwarding_atlas/phase2b/detection_limits.py` — repeated-trial study and statistics.
- `tests/test_detection_limits.py` — statistics unit tests + gated end-to-end test.
- `analysis/phase2b-detection-limits.md` — detection-limit results and interpretation.
- `analysis/results/phase2b-detection-limits.json` + `.manifest.json` — artifact (source `f1df8d7`,
  `dirty:false`, result hash `afd92132`), validated by `schemas/detection-limits.schema.json`.
- `src/forwarding_atlas/phase2b/linux_surrogate.py` — frozen experiment, six scenarios, oracle-free trace.
- `tests/test_linux_surrogate.py` — unit tests + gated end-to-end netns test.
- `analysis/phase2b-linux-surrogate.md` — results, negative findings, limitations.
- `analysis/results/phase2b-linux-surrogate.json` + `.manifest.json` — held-out artifact (source
  `b862841`, `dirty:false`, result hash `1c1a343d`), validated by `schemas/linux-surrogate.schema.json`.
- `src/forwarding_atlas/measurement/harness.py` — opt-in packet trace, TBF helper, generic qdisc clear.
- `src/forwarding_atlas/phase2b/efficiency.py` — six validation approaches, prediction table, scenarios.
- `tests/test_efficiency_phase2b.py` — 11 tests pinning the guarantees and trade-offs.
- `analysis/phase2b-efficiency.md` — 20-trial results and the cost/error dial.
- `src/forwarding_atlas/phase2b/attribution.py` — licensing policy, controls, intervention probes.
- `tests/test_attribution.py` — 13 tests policing the claim gates and the controls.
- `analysis/phase2b-attribution-controls.md` — measured results and interpretation.
- `src/forwarding_atlas/phase2b/environments.py` — eleven observation environments.
- `analysis/phase2b-observation-environments.md` — 8/11 result and the three preserved failures.
- `src/forwarding_atlas/oracle_free/` — observation alphabet, channel, quarantine, observer.
- `src/forwarding_atlas/regimes/` — regime inference.
- `docs/phase2b/baseline-reconciliation.md`, `../../analysis/phase2b-selector-correction.md` — earlier
  Phase II-B records.

## 7. Verification commands

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m forwarding_atlas.phase2b.environments
.venv/bin/python -m forwarding_atlas.phase2b.attribution
.venv/bin/python -m forwarding_atlas.phase2b.efficiency
FORWARDING_ATLAS_NETNS=1 .venv/bin/python -m pytest tests/test_linux_surrogate.py -q
.venv/bin/python -c "from forwarding_atlas.phase2b.linux_surrogate import run_experiment; run_experiment(repetitions=3)"
.venv/bin/python -c "from forwarding_atlas.phase2b.detection_limits import run_experiment; run_experiment()"
git log --format='%H %G?' -8
git status --short
```

The full suite exceeds a two-minute foreground cap; run it in the background and read the completion
status rather than a truncated summary.

## 8. Next executable action

**Owner review gate.** The public PR is open at
https://github.com/downwithbgp/forwarding-atlas/pull/1. No merge, tag or release has been created and
none should be created until the owner reviews the Phase II-B evidence and decides. There is no
automatic next code action.
