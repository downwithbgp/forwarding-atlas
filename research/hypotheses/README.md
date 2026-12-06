# Hypothesis registry

The registry is the canonical list of falsifiable hypotheses. It is machine-readable YAML
([`registry.yaml`](registry.yaml)) so that experiments and analysis can reference stable IDs.

## Why a registry

A research programme accumulates claims faster than it accumulates evidence. The registry forces
each claim to have:

- a stable ID;
- a statement that could be false;
- the evidence track that can test it;
- competing explanations;
- the observations that would discriminate;
- a falsification criterion;
- links to experiment specifications;
- a status that changes only with evidence.

## Status vocabulary

| Status | Meaning |
|---|---|
| `proposed` | Falsifiable, no decisive evidence yet. |
| `documented` | Stated in a primary public document; not necessarily tested on the specimen. |
| `source-derived` | Inferred from public source code or patches; not observed on the specimen. |
| `synthetic-supported` | Supported only by the synthetic DUT or namespace experiments; used for methodological claims that are not physical hypotheses. |
| `synthetic-class-member-recovered` | A co-designed synthetic DUT's design/class behaviour was recovered; this is not evidence for the physical hypothesis. |
| `synthetic-contradicted` | Contradicted by the synthetic DUT or namespace experiments. |
| `synthetic-inconclusive` | Synthetic evidence did not discriminate the hypothesis. |
| `experimentally-supported` | Supported by a controlled physical experiment with stated uncertainty. |
| `contradicted` | Contradicted by reliable evidence. |
| `deferred` | Not testable in the current phase or with the current equipment. |

A status is not a truth value. `synthetic-class-member-recovered` says the learner recovered a
design parameter or in-class behaviour of a co-designed synthetic article; it is **not** evidence
that the physical hypothesis is true. `synthetic-supported` is reserved for methodological claims
that the synthetic experiments can actually address. `documented` says a source states the claim,
not that the specimen behaves that way.

## How to change a status

1. Add or update the experiment specification under [`../../experiments/`](../../experiments/).
2. Record the run manifest, analysis and uncertainty under [`../../analysis/`](../../analysis/).
3. Change the status in a commit whose message names the evidence (for example,
   `test(hypothesis): mark H-002 synthetic-supported from run fa-...`).
4. If the evidence is ambiguous, use `synthetic-inconclusive` or keep `proposed`; do not round up.
5. If the evidence contradicts the hypothesis, use the contradicted status and preserve the result.

## Reading the registry

The YAML is intentionally verbose. The `statement` is the claim; the `falsification` field is the
test; the `competing_explanations` field is the reason the test must be more than a single
observation. `dependencies` means the hypothesis is difficult to test without first establishing the
dependency, not that it is logically implied.

## Current Phase I status

The synthetic demonstration moved selected hypotheses to `synthetic-class-member-recovered` or
`synthetic-inconclusive`; H-017 is `synthetic-supported` as a methodological caution. The mapping
and evidence are in [`synthetic-evidence.md`](synthetic-evidence.md). No hypothesis is
`experimentally-supported` because no physical experiment has been executed. The physical
hypotheses remain untested: recovering a co-designed class member is not evidence about the MT7621
or EdgeOS.
