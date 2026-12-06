# Literature search log

**Date:** 2026-12-06
**Operator:** Vadim Petrov
**Status:** Phase I search; not exhaustive.

## 1. Sources and tools

| Source | Use | Status |
|---|---|---|
| RFC Editor / IETF Datatracker | RFC metadata and BibTeX | Used |
| Crossref REST API | DOI metadata and BibTeX | Used |
| OpenAlex API | Discovery and metadata | Used |
| Publisher/public PDF pages | Verification and abstracts | Used selectively |
| USENIX proceedings pages | USENIX papers without DOI | Used |
| DBLP API | Attempted discovery | Unavailable (HTTP 500 during window) |
| Semantic Scholar API | Attempted discovery | Rate-limited (HTTP 429 during window) |
| General web search | Targeted verification | Used sparingly; not a primary index |

## 2. Query vocabulary

The following query families were used with OpenAlex (and, where useful, Crossref). Queries were
combined with manual snowballing from reference lists and known systems.

```text
black-box network device characterization
network device benchmarking methodology
active automata learning Mealy machine
symbolic automata learning
differential testing network protocols
adaptive experimental design
network forwarding verification
hardware flow offload
packet classification algorithms
flow table hashing eviction
measurement uncertainty networking
network observability data plane
reproducibility computer systems research
OpenFlow switch characterization
router fingerprinting
network function model learning
learning network protocols automata
NetKAT automata learning
programmable switch behavior inference
black-box testing SDN switches
infer forwarding behavior network device
black-box router behavior inference
network device state machine inference
hardware offload detection network
flow table occupancy inference
switch behavior learning
active learning network switch
black-box network function
data plane behavior inference
P4 switch behavior inference
SmartNIC offload inference
MT7621
MediaTek MT7621
EdgeRouter X
OpenWrt MT7621
hardware flow offloading Linux
Linux kernel flow offload
switchdev offload
distributed switch architecture Linux
network tomography
remote physical device fingerprinting
packet delay variation measurement
one-way delay measurement
network measurement reproducibility
Bayesian experimental design
information gain experiment selection
Mealy machine learning
L* learning regular sets
symbolic Mealy machine learning
register automata learning
```

## 3. Selection

- Candidate records screened: approximately 250–300 titles/abstracts across the queries.
- Matrix rows selected: **58**.
- Bibliography entries: **71** (58 matrixed works plus protocol/measurement RFCs and primary
  sources not individually matrixed).
- Selection favoured works that (a) define a method, (b) provide a directly relevant measurement or
  learning result, or (c) are a primary standard for a claim.

## 4. Verification workflow

1. Resolve each DOI through `https://doi.org/` with `Accept: application/x-bibtex`.
2. Fetch each RFC BibTeX record from `https://datatracker.ietf.org/doc/rfcNNNN/bibtex/`.
3. Normalise the citation key while preserving the bibliographic fields.
4. Cross-check every matrix `citation_key` against `references.bib`.
5. For USENIX papers without a DOI, use the public proceedings URL and verify the title/authors from
   the proceedings page.
6. For claims that depend on a specific source version (Linux, OpenWrt, vendor docs), pin a tag,
   commit or document version in the platform inventory.

The bibliography check is automated in `tests/test_literature.py`; the online DOI re-check is a
manual/tooling step because it depends on network access.

## 5. Known coverage gaps

- DBLP and Semantic Scholar were unavailable; some systems papers may be missing.
- Paywalled journals and vendor-internal work are underrepresented.
- Non-English literature is underrepresented.
- Grey literature (mailing lists, bug reports, operational runbooks) is used only for platform
  context and is labelled accordingly.
- The search window is a single day; a living review should be repeated before publication.

## 6. Notes on specific sources

- **RFC 9004** is a benchmarking update, not an SRv6 specification. The initial brief's grouping was
  corrected after metadata verification.
- **RFC 6815** is an applicability/safety statement, not a benchmarking method. It is included
  because it directly supports the no-production-traffic rule.
- **Batfish**: the classic 2015 paper was not assigned a DOI in the verified set; the matrix uses the
  2023 retrospective (`fogel2023lessons`) for the Batfish line of work. The 2015 paper may be added
  if a stable DOI is verified.
- **OFLOPS** is cited from the 2012 PAM paper (`rotsos2012oflops`), with the 2014 and 2018 follow-ups
  as separate rows.

## 7. Reproduction

The exact OpenAlex queries and the DOI/RFC verification workflow are recorded above. A future
`tools/literature_scan.py` will make the discovery step runnable; until then, the query list and
selection criteria are the reproducible specification.
