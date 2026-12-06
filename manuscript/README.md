# Working research manuscript

**Status:** Working research document. **Not submission-ready.** Synthetic and off-device evidence
only — no physical device has been measured.

**Title:** Active Behavioural Identification of Commodity Network Forwarding Systems

**Phase II-B:** adds an oracle-free observation interface, the versioned selector correction, latent
processing-regime inference, attribution controls, validation efficiency, a Linux namespace forwarding
surrogate and measurement detection limits. All are synthetic or software-surrogate evidence; no
physical device has been measured.

## Building

```bash
cd manuscript
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

The build writes `main.pdf` here. Build artifacts (`*.aux`, `*.bbl`, `*.log`, `main.pdf`, …) are
ignored by git: the manuscript is reproduced from source, not distributed as a binary.

The bibliography is `../research/literature/references.bib` — the same verified bibliography used by
the rest of the repository, so a citation cannot drift between the manuscript and the literature
review.

## Structure

| File | Content |
|---|---|
| `main.tex` | preamble, title, abstract, section includes, bibliography |
| `sections/01-problem.tex` | problem formulation and the four achievements that get conflated |
| `sections/02-related.tex` | related work |
| `sections/03-questions.tex` | research questions and what remains open |
| `sections/04-observation.tex` | observation model and the experimental interface |
| `sections/05-identifiability.tex` | identifiability definitions and the two device pairs |
| `sections/06-methodology.tex` | learners, independence, cost instrumentation, harness |
| `sections/07-synthetic.tex` | synthetic evaluation results |
| `sections/08-threats.tex` | threats to validity and the claimed/not-claimed table |
| `sections/09-physical.tex` | planned physical evaluation |
| `sections/10-conclusion.tex` | conclusion, status, next steps |
| `sections/appendix-traceability.tex` | evidence register mapping every tag to a committed artifact |

## Traceability

Every substantive assertion carries an evidence tag such as `\evid{E2}`. The appendix maps each tag to
an artifact, the commit that introduced it, and — for result files — the recorded result hash.

This is enforced by tests in `tests/test_manuscript.py`:

- every tag used in the text is registered in the appendix, and every registered tag is used;
- every `\cite` key exists in the verified bibliography;
- the manuscript contains no claim of physical results and no novelty claim;
- the manuscript states the absence of physical evidence.

The tests are a regression guard, not a semantic proof: a subtly reworded overclaim could still pass.
The substantive check is review.

## What this manuscript deliberately does not do

- It reports **no physical result** and no performance claim about any real device.
- It makes **no novelty claim**; the related-work section locates the question and says so explicitly.
- It does not present virtual-Ethernet measurements as physical Ethernet calibration.
- It does not extrapolate software timestamp accuracy to hardware timestamping.
