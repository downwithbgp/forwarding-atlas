# Evidence policy

This policy defines how claims are labelled, how evidence is recorded, and how different evidence
types may be combined. It applies to code, documentation, data and commit messages.

## 1. Labels

| Label | Definition | Typical source |
|---|---|---|
| **Documented** | Stated in a primary public document: a standard, datasheet, vendor manual, kernel documentation or release note. | RFC, vendor manual, kernel doc |
| **Source-derived** | Inferred from public source code, patches or build configuration; not observed on the target. | Linux driver, OpenWrt patch, GPL source |
| **Experimentally supported** | Observed in a controlled experiment with a recorded environment, controls and uncertainty. | Run manifest + analysis |
| **Synthetic** | Observed only in the synthetic DUT or another explicitly artificial system. | Synthetic run |
| **Hypothesised** | A falsifiable conjecture with no decisive evidence yet. | Hypothesis registry |
| **Contradicted** | Reliable evidence conflicts with the claim. | Experiment or primary source |
| **Unknown** | Not established; a named experiment or source is required. | Default for unstudied properties |
| **Owner-reported** | Provided by the owner but not independently verified in this project. | Conversation, inventory |

### 1.1 Choosing a label

Ask, in order:

1. Was the claim observed on the target device under a controlled experiment? → **Experimentally
   supported** (or **Contradicted**).
2. Was it observed only in a synthetic DUT, emulator or namespace? → **Synthetic**.
3. Is it stated in a primary public document? → **Documented**.
4. Is it inferred from public source code? → **Source-derived**.
5. Is it a conjecture with a falsification test? → **Hypothesised**.
6. Is it a fact supplied by the owner but not verified here? → **Owner-reported**.
7. Otherwise → **Unknown**.

Do not use "Documented" for a secondary summary when the primary source is available. Do not use
"Source-derived" for a behaviour observed on the target. Do not use "Synthetic" as a synonym for
"preliminary".

### 1.2 Compound claims

A sentence that mixes evidence types must be split, or each clause must carry its own label. For
example:

> The driver installs flow entries in the PPE (source-derived), but the ER-X's first-packet
> behaviour has not been measured (unknown).

A compound claim with one label is a common source of overclaiming.

## 2. Provenance

### 2.1 Documents and source code

- Cite a stable identifier: RFC number, DOI, ISBN, vendor document number, kernel commit hash, tag or
  pinned file path.
- Record the access date for web sources that can change.
- Prefer the primary source over a secondary summary.
- Do not cite a search-result snippet as if it were the source.

### 2.2 Experiments

Every executable run records a **run manifest** containing:

- schema version and run ID;
- creation timestamp in UTC;
- code commit and dirty-worktree status;
- experiment definition hash and seed;
- Python version, package version and relevant dependency versions;
- operating system, kernel, architecture and CPU count;
- a redacted host label (no hostname, username, IP address or MAC address by default);
- observation count, unknown count and result hash.

The manifest must not contain credentials, production addresses, packet payloads from third parties
or personal information.

### 2.3 Synthetic results

A synthetic result is labelled `Synthetic` and must state:

- the synthetic DUT configuration or a hash of it;
- the hidden ground truth, if the analysis relies on it;
- the stimulus domain and the number of queries;
- the learner's hypothesis class and any known circularity;
- the held-out validation domain;
- the exact command and commit used to reproduce it.

### 2.4 Physical results

A physical result additionally requires:

- an authorization record and the exact device identity;
- the configuration before, during and after the experiment;
- independent observation where required;
- calibration and uncertainty analysis;
- a statement of what was not measured;
- a preservation location for captures and logs, with hashes.

## 3. Combining evidence

- **Track A + Track C:** a source-derived prediction may be compared with a black-box observation.
  The comparison is valuable, but the observation remains the evidence for the behavioural claim.
- **Track A + Track B:** instrumentation may explain a black-box observation. The explanation is
  labelled instrumented, and the observer effect is analysed.
- **Synthetic + physical:** synthetic success may justify a physical experiment, but it is not
  evidence for the physical result. A physical result that contradicts a synthetic prediction is a
  finding about the model, not a reason to discard the physical observation.
- **Documented + observed:** a documented feature that is not observed may be disabled, unreachable,
  misconfigured, or outside the stimulus domain. The discrepancy is recorded, not resolved by
  assuming the documentation is wrong.

## 4. Uncertainty

Every quantitative claim states:

- the measured quantity and unit;
- the sample size and aggregation method;
- the uncertainty interval or distribution;
- the resolution limit of the instrument;
- known confounders;
- whether the uncertainty is statistical, systematic, or both.

A point estimate without an uncertainty statement is treated as incomplete. A difference that is
smaller than the calibrated uncertainty is not reported as an effect.

## 5. Negative and ambiguous results

- Negative results are retained in the repository history and summarised in the analysis.
- Ambiguous results are reported as ambiguity sets, not collapsed to a single answer.
- A failed hypothesis is a result. It may be more informative than a successful one.
- A model that passes its tests but is observationally equivalent to a simpler model is not
  preferred merely because it is more complex.

## 6. Pre-registration

For a physical experiment, the following are frozen before execution:

- hypothesis ID and statement;
- stimulus sequence and controls;
- expected observations under each competing explanation;
- stopping and abort conditions;
- analysis method and uncertainty model;
- safety envelope and authorization record.

The freeze is recorded as a commit hash and timestamp. Exploratory analyses performed after seeing
the data are labelled exploratory and are not used to confirm the pre-registered hypothesis without
a new experiment.

## 7. Blinding and prior knowledge

If the analyst knows the expected outcome, the experiment is not blinded. The report says so. Prior
knowledge from source archaeology is documented in the hypothesis registry before the experiment.
The project does not describe an experiment as blinded when the analyst can identify the device,
configuration or expected result.

## 8. Corrections

If a claim is found to be wrong:

1. correct the artifact;
2. add a note explaining what was wrong and why;
3. update the hypothesis status and experiment record;
4. preserve the old result in history;
5. do not silently rewrite a published result.

Corrections are part of the scientific record, not an embarrassment.
