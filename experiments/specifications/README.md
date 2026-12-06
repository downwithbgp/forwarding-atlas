# Experiment specifications

The canonical machine-readable experiment registry is [`registry.yaml`](registry.yaml). This page
explains its fields, the phase gate, and how to add an experiment without weakening the evidence
discipline.

## Status

**Design only.** No experiment in this directory is authorized for physical execution. The
`II-proposed` experiments require the gate in
[`../../docs/safety/physical-execution-gate.md`](../../docs/safety/physical-execution-gate.md). The
`I-synthetic` experiment is off-device and may run in the synthetic environment.

## Registry fields

| Field | Meaning |
|---|---|
| `id` | Stable experiment ID. Do not reuse or renumber. |
| `title` | Short human-readable title. |
| `family` | `packet-structure`, `temporal`, `resource`, `configuration`, `measurement`, `controls`, `model`. |
| `track` | `A` (black-box), `B` (instrumented), `C` (source archaeology), or a declared combination. |
| `phase` | `I-synthetic` or `II-proposed`. |
| `hypothesis_ids` | Registry IDs the experiment can discriminate. |
| `question_ids` | Research question IDs. |
| `purpose` | What the experiment is for, in one paragraph. |
| `independent_variables` | Variables deliberately changed, with levels. |
| `dependent_variables` | Observations and how they are operationalised. |
| `controlled_variables` | What is held fixed and how. |
| `positive_control` | A known-good observation that proves the measurement path works. |
| `negative_control` | A deliberate non-effect or wrong path that proves discrimination. |
| `competing_explanations` | At least two explanations and the observations that would distinguish them. |
| `expected_observations` | What each candidate explanation predicts; not a promise of results. |
| `falsification` | The observation that would count against the hypothesis. |
| `measurement_limitations` | Known confounders and resolution limits. |
| `safety` | What must not be done; isolation and abort conditions. |
| `equipment` | Required hardware/software, with unconfirmed items marked. |
| `repetitions` | Repetition count and independence. |
| `statistics` | Planned analysis and uncertainty reporting. |
| `authorization` | Gate/authorization requirement. |

## Rules for adding an experiment

1. **One primary question.** An experiment may inform several hypotheses, but it needs one primary
   discrimination target.
2. **At least two competing explanations.** A single explanation is a confirmation exercise, not a
   test.
3. **Both controls.** A positive control proves the observation path works; a negative control proves
   the experiment can see the difference.
4. **No production target.** The production ER-X is never an experimental target in Phase I.
5. **Bounded execution.** Every physical experiment has a maximum rate, flow count, duration,
   traffic volume and abort condition.
6. **Uncertainty.** Timing claims state resolution and uncertainty; a point estimate alone is
   incomplete.
7. **Preserve negative results.** A failed or ambiguous experiment is recorded, not deleted.
8. **Schema validation.** The registry is validated by `tests/test_experiments.py` against
   `schemas/experiment-registry.schema.json` once the software phase lands.

## Incremental sequence

The matrix is designed to be executed in stages, not all at once:

1. **Measurement validity** — calibration, controls, capture-loss checks.
2. **Packet-structure boundaries** — frame size, payload invariance, extension headers,
   encapsulation.
3. **Temporal state** — first packet, warm-up, idle expiry, burst/bidirectional.
4. **Resource limits** — flow count, occupancy, candidate collisions, load transitions.
5. **Configuration semantics** — offload toggle, route/neighbour/firewall/VLAN/encapsulation
   changes.
6. **Model selection** — freeze predictions, compare with observations, report ambiguity and
   misspecification.

Each stage is a gate: do not proceed to a more invasive stage until the previous stage's controls
and measurement validity are established.

## Relationship to synthetic experiments

The synthetic DUT is not a substitute for a physical experiment. It tests whether the inference
machinery works, whether it reports ambiguity, and whether it detects model misspecification. A
synthetic pass is **necessary but not sufficient** for a physical claim (H-017).
