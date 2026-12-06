# Phase II-B continuation record

**Purpose.** Durable handoff for this phase: current task, exact commits, decisions, known failures,
artifacts, verification commands and the next executable action. Update after every verified milestone.

**Updated:** after p2b_06 (architectural attribution controls).

## 1. Position

- Repository: `forwarding-atlas`
- Branch: `phase2b/oracle-free-inference`
- Published baseline on `main`: `629e6933192ae6cc3a5cfab45d51d382a0590631`
- HEAD at this checkpoint: `9830829` (p2b_06); previous five commits are listed below.
- Working tree: clean.
- All Phase II-B commits are SSH-signed (`git log --format='%G?'`).

## 2. Completed work

| Task | Commit | Result |
|---|---|---|
| p2b_00 | branch only | Development branch from published baseline `629e693`. |
| p2b_01 | `0f76d80` | Baseline reconciled. Published = local = `629e693`; Phase II-A artifact recomputes byte-for-byte. The 16-vs-14 count is explained: 16 case records = 10 first-pass + 4 blind + 2 controlled coverage probes; only 14 are scored because the 2 probes evaluate one device against two pools. Provenance caveat recorded: result manifests name the generation-time commit and `dirty: true`. |
| p2b_02 | `418fdc2` | Versioned selector correction. Root cause: selector only queried stimuli that split survivors, so a stimulus on which all survivors agree — and which can refute them all — was never queried. `CorrectedLearner` adds a refutation phase; `RuleLearner` untouched. Bare `ambiguous` replaced by an explicit cause taxonomy. 13/14 verdicts preserved, exactly 1 intended change, 0 false refutations. |
| p2b_03 | `239f873` | Oracle-free observation interface. `PhysicalObservation` has no field that can carry a path class. Device separated from apparatus. Labels quarantined in a write-only `OracleLabelLog` the inference-facing observer cannot reach. |
| p2b_04 | `a48fc68` | Latent processing-regime inference. Four interpretable methods; labels statistical only; count estimated 1–4; `inconclusive` first-class. CUSUM replaces Wald SPRT after a test showed SPRT settles on the null and never reports a later shift. |
| p2b_05 | `4089b13` | Eleven synthetic observation environments with measurement-channel models. 8/11 match declared expectations; the four cases carrying the scientific argument behave correctly. Three over-splitting failures preserved. Additive jitter artefact found and removed; jitter is multiplicative with CV capped at 0.5. |
| p2b_06 | `9830829` | Architectural attribution controls. Three-level licensing policy (performance / latent state / architecture); five controls; three intervention probes. All five tempting claims refused; ambiguity preserved. No physical claim. |

## 3. Outstanding work

- **p2b_07** — experimental efficiency redesign: exhaustive vs randomized held-out vs adaptive
  counterexample search vs coverage-guided vs risk-bounded sequential stopping vs cost-aware selection;
  measure stimulus executions, reset cost, computational cost, false acceptance, false ambiguity,
  counterexample discovery and termination; include misspecified model classes; state every stopping
  rule's guarantees and assumptions.
- **p2b_08** — Linux forwarding surrogate: isolated netns + veth, independently controlled software
  forwarding behaviours, oracle-free observations, frozen learner, separately maintained ground truth;
  record execution environment and limitations.
- **p2b_09** — measurement detection limits: stability, autocorrelation, minimum detectable effect,
  sample size, false-positive rate, power, confidence-interval coverage, offered-load sensitivity,
  run-to-run variability; do not assume independent samples; no extrapolation to physical hardware.
- **p2b_10** — single-ER-X no-purchase roadmap: classify experiments by intrusion; distinguish passive,
  nonintrusive active, shared-resource-affecting, configuration-affecting, disruptive and
  recovery-sensitive; document owner-input questions; do not treat another ER-X as a dependency.
- **p2b_11** — manuscript extension: oracle-free methodology, selector correction, latent regime
  inference, measurement artefacts, attribution controls, efficiency, Linux surrogate, detection
  limits, negative findings, threats to validity; preserve synthetic / software / physical separation.
- **p2b_12** — independent review and qualification: oracle leakage, circular validation, post-hoc
  tuning, statistical overclaims, reproducibility, artifact provenance, publication safety; run full
  suite, privileged isolated tests, lint, format, schema validation, manuscript build; audit history;
  verify signatures; open public PR only after gates pass; do not merge.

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

## 5. Known failures and limitations

- `stable-single-regime` → `inconclusive` (change-point finds a short tail segment; mixture says one).
- `gradual-transition` → `multiple-regimes` (a piecewise-constant model approximates a ramp).
- `three-regimes` → `inconclusive` (mixture over-splits to four; methods disagree).
- A 20 % mid-run clock-drift step makes the structural method report two regimes on a one-regime
  device. The attribution policy catches it by refusing every device-state claim when the apparatus was
  not controlled.
- Overlapping architectures (20 ns apart at 20 % CV) are not separable at 120 packets: nearest-mean
  accuracy 0.529, aggregate permutation p=0.082, per-device inference `inconclusive`.
- No physical experiment has been performed. Nothing here establishes a physical architecture, path or
  component.

## 6. Artifacts

- `src/forwarding_atlas/phase2b/attribution.py` — licensing policy, controls, intervention probes.
- `tests/test_attribution.py` — 13 tests policing the claim gates and the controls.
- `analysis/phase2b-attribution-controls.md` — measured results and interpretation.
- `src/forwarding_atlas/phase2b/environments.py` — eleven observation environments.
- `analysis/phase2b-observation-environments.md` — 8/11 result and the three preserved failures.
- `src/forwarding_atlas/oracle_free/` — observation alphabet, channel, quarantine, observer.
- `src/forwarding_atlas/regimes/` — regime inference.
- `docs/phase2b/baseline-reconciliation.md`, `docs/phase2b/phase2b-selector-correction.md` — earlier
  Phase II-B records.

## 7. Verification commands

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
.venv/bin/python -m forwarding_atlas.phase2b.environments
.venv/bin/python -m forwarding_atlas.phase2b.attribution
git log --format='%H %G?' -8
git status --short
```

The full suite exceeds a two-minute foreground cap; run it in the background and read the completion
status rather than a truncated summary.

## 8. Next executable action

Begin **p2b_07** on the clean tree at `9830829`: build the experimental-efficiency comparison module,
declare each stopping rule's assumptions before measuring, and report total stimulus executions, reset
cost, computational cost, false acceptance, false ambiguity, counterexample discovery and termination
behaviour — including at least one misspecified model class and a case where all surviving candidates
are refuted.
