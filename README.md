# Forwarding Atlas

**A reproducible, open research programme for inferring the forwarding behaviour of commodity network hardware from externally observable evidence.**

[![Status: Phase I research foundation](https://img.shields.io/badge/status-Phase%20I%20research%20foundation-blue)](#status)
[![No hardware execution](https://img.shields.io/badge/hardware-no%20execution%20authorized-red)](#safety-boundary)
[![License: Apache--2.0 / CC BY 4.0 / CC0--1.0](https://img.shields.io/badge/license-Apache--2.0%20%7C%20CC%20BY%204.0%20%7C%20CC0--1.0-lightgrey)](#licensing)

---

## Status

This repository contains the **Phase I research foundation**, the **Phase II-B off-device
investigation**, the **Phase II-C layered-inference qualification attempt**, the **Phase III
MT7621 silicon-discovery programme** and the **Phase IV-A native IPv6 silicon exploration** of
Forwarding Atlas. It is a scientific investigation, not a router optimisation project and not a
product.

- **One authorized read-only R0 inspection has been executed.** On 2026-12-07, inside an
  owner-granted window, the production Ubiquiti EdgeRouter X was contacted once read-only to
  record kernel identity, firmware identity and HNAT hook status. No configuration change,
  experimental traffic, table/register/FOE/ACL access, module load, kernel change or service
  restart was performed. See [`docs/phase5b/r0-record.md`](docs/phase5b/r0-record.md).
- **No physical experimental traffic or hardware-path results are reported.** Apart from the
  R0 identity/hook-status read, all executable results in this repository are from a synthetic
  device under test (DUT) and from isolated Linux network namespaces. R0 does not establish
  IPv6 offload, FOE entry creation, binding or forwarding.
- **Phase II-B real-data inference qualification failed.** The oracle-free latent-regime learner
  detected neither clear positive scenario (0/3 on the 6 ms step and 0/3 on the stateful token
  bucket) and produced one false positive in three unchanged negative controls, although the
  measurement apparatus detected every intended effect. The Phase II-B Linux surrogate is
  historical evaluation data, not independent confirmatory evidence. The failure is preserved;
  see [`analysis/phase2b-linux-surrogate.md`](analysis/phase2b-linux-surrogate.md).
- **Phase II-C confirmatory qualification failed.** The frozen layered learner achieved sensitivity
  0.85 (17/20) and a false-positive rate 0.15 (9/60) on a withheld 90-scenario synthetic set, missing
  both prospective targets (0.90 sensitivity, 0.05 FPR). No confirmed improvement over simpler
  baselines was demonstrated. No independent confirmatory real-packet qualification was completed,
  and the confirmatory baseline learners were not run. The reported aggregate abstention rate is
  structurally limited because it excludes the designated ambiguous cases. The negative result is
  preserved; see [`analysis/phase2c-confirmatory.md`](analysis/phase2c-confirmatory.md) and the
  [closure review](docs/phase2c/closure-review.md). No real-data or physical qualification is claimed.
- **Phase III MT7621 silicon discovery is in progress (offline).** The Phase III branch adds a
  pinned source corpus, driver-lineage map, silicon-applicability matrix, acceleration architecture,
  register atlas, FOE atlas and offline codec, primitive catalog, discrepancy analysis, ranked
  capability ledger, campaign assessments and a future experiment design. No live contact, register
  write, FOE write or physical experiment was performed. See
  [`research/silicon-discovery/charter.md`](research/silicon-discovery/charter.md) and
  [`research/silicon-discovery/continuation.md`](research/silicon-discovery/continuation.md).
- **Phase IV-A native IPv6 silicon exploration is complete (offline).** The Phase IV-A branch
  reconciles the OpenWrt/Linux IPv6 evidence, adds the V1 3T/5T/6RD FOE atlas and claim-scoped
  applicability, campaign analyses, a ranked IPv6 ledger, an offline IPv6 codec/intent prototype,
  and IPv6-native R1/R3 proposals. MT7621 silicon behavior and owner-device behavior remain
  unknown at the physical level; the shipping EdgeOS 3.0.1 firmware is analyzed offline in
  Phase V-A. No live contact, register/FOE write or physical experiment was performed in
  Phase IV-A. See
  [`research/ipv6-native/charter.md`](research/ipv6-native/charter.md) and
  [`docs/phase4a/continuation.md`](docs/phase4a/continuation.md).
- **Phase IV-B / IV-B.1 hardware resource reclamation is complete (offline).** The branch
  investigates the MT7530 ACL engine as a possible IPv6 classifier, shared FOE capacity,
  MT7621 PSE SRAM and hardware-aware IPv6 addressing. Phase IV-B.1 recovered and pinned the
  2021-07-28 ACL RFC, its follow-up and the superseding v2 series, plus the Ralink/MediaTek utility
  lineage. The ACL block is source-scoped (16-bit masked comparisons, offset types including an
  IPv6 header, pattern/mask/action tables, 64/32/32 or 256/128/128 utility capacities); MT7621
  physical capacity, comparator width, rule precedence and actual EdgeOS configuration remain
  unverified. Added an offline ACL codec/policy cost model, IPv6 grammar, ACL/PPE assessment and
  FOE boundary arithmetic. No live register/SRAM/classifier/table access or physical experiment was
  performed. See [`research/hardware-reclamation/charter.md`](research/hardware-reclamation/charter.md)
  and [`docs/phase4b1/continuation.md`](docs/phase4b1/continuation.md).
- **Phase V-A / V-A.1 shipping-firmware analysis is complete (offline).** The branch
  reconstructs the shipping EdgeOS 3.0.1 HNAT v2.50 driver from the GPL source and vmlinux:
  a 16,384 x 80-byte FOE table, native IPv6 3T/5T/6RD packet types, a hardware-created
  UNBIND entry and a CPU bind path that preserves the lookup keys. The earlier inference
  that IPv6 ports/protocol are zero because the CPU does not write them is **withdrawn**:
  the CPU's silence is not evidence of zero values. Hardware is the presumed key owner and
  the exact pre-bind values remain unobserved. No live contact, register/FOE/ACL write or
  physical experiment was performed. See
  [`docs/phase5a/executive-report.md`](docs/phase5a/executive-report.md) and the
  [exact physical verification protocol](docs/phase5a/physical-verification.md).
- **Phase V-B closure and R0 reconnaissance are complete.** The corrected protocol,
  observation-window record, R0 result and P1/P2/P3 designs are in
  [`docs/phase5b/`](docs/phase5b/README.md). R0 executed once on 2026-12-07 within the
  owner-granted window; kernel/firmware correspondence and HNAT hook status are recorded.
  FOE diagnostic qualification is complete: the shipping get-all path has no device node or
  userspace caller, so P1 remains design-only pending an R3 aggregate helper/node and an
  isolated topology. P1–P3 remain design-only, and no new R1–R5 authorization is granted.
- **Initial public publication is complete.** The public repository is
  [downwithbgp/forwarding-atlas](https://github.com/downwithbgp/forwarding-atlas). No formal software
  release or version tag is created.
- **Publication was gated by evidence.** The push followed history remediation, independent
  scientific review, publication audit and full regression. The published state is recorded in
  [`docs/publication-record.md`](docs/publication-record.md).

The first specimen is the MediaTek MT7621-based Ubiquiti EdgeRouter X running EdgeOS 3.0.1. The
long-term question is broader: can the internal forwarding behaviour of commodity hardware be
predicted from external observations without vendor documentation, SDKs or privileged
instrumentation?

## Research question

> To what extent can a predictive behavioural model of a commodity forwarding system be constructed
> using controlled packet stimuli and externally observable responses?

Subsidiary questions include whether switching, accelerated routing and software forwarding can be
distinguished; whether hardware-acceleration eligibility predicates can be inferred; whether flow
establishment and expiration can be modelled; whether resource limits and hashing behaviour leave
observable traces; and which architectural properties are fundamentally unidentifiable with the
available instrumentation. See [`research/questions.md`](research/questions.md).

## Why this is not ordinary benchmarking

Benchmarking standards answer questions such as "what throughput does this device sustain under a
defined load?" They do not, by themselves, answer "under which packet and state conditions does this
device take a different internal forwarding path, and what happens when those conditions change?"

Forwarding Atlas treats the device as a **stateful black-box system**. It separates three evidence
tracks:

| Track | Question | Allowed evidence |
|---|---|---|
| **A — Black-box inference** | What can be inferred from packet inputs, packet outputs and timing alone? | External stimuli and observations only; no counters, registers or driver internals |
| **B — Instrumented inference** | What additional knowledge do supported counters, interrupts and telemetry provide, and what observer effects do they introduce? | Device-supported telemetry, explicitly separated from Track A |
| **C — Implementation archaeology** | What do public drivers, patches and documentation say about the architecture? | Lawful public sources; never treated as equivalent to EdgeOS behaviour |

The tracks are deliberately kept distinguishable. A source-derived hypothesis is not an observation,
and a synthetic result is not a hardware result.

**Synthetic path-label caveat.** The Phase I synthetic DUT returns oracle
`forwarded_hardware`/`forwarded_software` labels. The rule and L\* results therefore demonstrate
in-class recovery on a co-designed article, not external path inference. A physical Track A
experiment must infer a path class from measured egress, timing and state history.

## Phase I deliverables

| # | Deliverable | Where |
|---|---|---|
| 1 | Initialised local repository with meaningful commits | this repository |
| 2 | Research charter and precise scope | [`research/charter.md`](research/charter.md) |
| 3 | Literature review and bibliography | [`research/literature/`](research/literature/) |
| 4 | Preliminary research-gap analysis | [`research/literature/gap-analysis.md`](research/literature/gap-analysis.md) |
| 5 | Sourced MT7621 architectural inventory | [`platforms/mediatek/mt7621/`](platforms/mediatek/mt7621/) |
| 6 | Hypothesis registry | [`research/hypotheses/registry.yaml`](research/hypotheses/registry.yaml) |
| 7 | Experimental stimulus and control matrix | [`experiments/specifications/`](experiments/specifications/) |
| 8 | Instrumentation feasibility assessment | [`research/methodology/instrumentation-feasibility.md`](research/methodology/instrumentation-feasibility.md) |
| 9 | Measurement uncertainty and calibration plan | [`research/methodology/measurement-plan.md`](research/methodology/measurement-plan.md) |
| 10 | Behavioural modelling ADRs | [`docs/adr/`](docs/adr/) |
| 11 | Synthetic DUT and inference demonstration | [`src/forwarding_atlas/`](src/forwarding_atlas/), [`analysis/phase1-synthetic-results.md`](analysis/phase1-synthetic-results.md) |
| 12 | Automated validation and regression tests | [`tests/`](tests/), [`schemas/`](schemas/) |
| 13 | Physical experimentation safety framework | [`docs/safety/physical-execution-gate.md`](docs/safety/physical-execution-gate.md) |
| 14 | Public publication readiness report | [`docs/publication-readiness.md`](docs/publication-readiness.md) |
| 15 | Proposed Phase II roadmap | [`docs/phase2-roadmap.md`](docs/phase2-roadmap.md) |
| 16 | Confirmed equipment inventory and owner questions | [`docs/equipment-inventory.md`](docs/equipment-inventory.md) |
| 17 | Physical experiment plan v2 | [`docs/physical-experiment-plan-v2.md`](docs/physical-experiment-plan-v2.md) |
| 18 | Working research manuscript | [`manuscript/`](manuscript/) |

## What the Phase I software does

The software is deliberately foundational and off-device. It provides:

- versioned, schema-validated experiment definitions, stimuli, observations and run manifests;
- a deterministic **synthetic DUT** with hidden forwarding-eligibility rules, a finite flow table,
  hash-bucket contention, idle expiry and configuration transitions;
- two inference demonstrations:
  - a finite-hypothesis **rule identification** engine that selects discriminating experiments and
    reports ambiguity instead of fabricating a conclusion;
  - an **active Mealy-machine learner** (L\*) that recovers stateful input/output behaviour without
    being told the DUT's rule structure;
- deliberately ambiguous and misspecified scenarios, including a noisy observer that returns
  `unknown` observations;
- automated evidence validation, document-link checks, deterministic seeds and run manifests;
- an isolated Linux network-namespace integration test for the measurement path.

The synthetic DUT is **not** a model of the MT7621. It is an instrumented test article for the
inference methodology. Recovering its rules does not establish that the real device has the same
rules.

## Current synthetic results

All results below are **synthetic, off-device evidence**. The synthetic DUT emits oracle path labels;
the candidate pool is designed around the synthetic features. No physical MT7621 result exists.

| Scenario | Synthetic result |
|---|---|
| Baseline rule | Identified on the 10 free parameters of the core class; four parameters are class-fixed and five DUT fields are unrepresented. |
| Ambiguous | Two hypotheses remain, differing only in SRv6 eligibility. This is pool-limited ambiguity, not unidentifiability. |
| Misspecified | The injected, witness-backed payload-dependent case is rejected as inconsistent. General misspecification detection is not claimed. |
| Noisy observer | Two hypotheses remain after one hidden observation; uncertainty is preserved. |
| Resource/hash | Bucket count and bucket capacity recovered under the assumed FNV-1a hash; global capacity remains ambiguous. |
| L\* | 4-state, 20-transition Mealy machine; 150/150 held-out matches for lengths 4–8, with a 98% rule-of-three lower bound. |
| Oracle-blind random pool | No candidate split the 1,024 core hypotheses. Exact recovery is conditional on a designed pool. |

See [`analysis/phase1-synthetic-results.md`](analysis/phase1-synthetic-results.md) for the full
results, manifests, negative results and limitations.

## Conceptual architecture (with uncertainty)

Solid components are documented or source-derived. Dashed components are hypothesised or unknown for
EdgeOS 3.0.1. This is a conceptual uncertainty diagram, not a vendor block diagram.

```mermaid
flowchart LR
    subgraph EXT["External ports (ER-X)"]
        ETH0["eth0"]
        ETH14["eth1-eth4"]
    end
    subgraph KNOWN["Documented / source-derived"]
        GMAC1["gmac1<br/>direct MAC"]
        SW["Embedded 5-port GbE switch"]
        GMAC0["gmac0<br/>switch conduit"]
        FE["Frame Engine / DMA"]
        CPU["2x MIPS 1004Kc<br/>880 MHz"]
    end
    subgraph UNK["Hypothesised / unknown for EdgeOS 3.0.1"]
        PPE["PPE / FOE flow offload"]
        TBL["table size, hash,<br/>eviction, timers"]
        FW["vendor patches /<br/>offload CLI"]
    end
    ETH0 <--> GMAC1
    ETH14 <--> SW
    SW <--> GMAC0
    GMAC0 <--> FE
    GMAC1 <--> FE
    FE <--> CPU
    FE -.-> PPE
    PPE -.-> TBL
    FW -.-> PPE
```

The full inventory, source anchors and uncertainty boundaries are in
[`platforms/mediatek/mt7621/architecture.md`](platforms/mediatek/mt7621/architecture.md).

## Quick start

Requirements: Python 3.11 or newer, `make`, and (for the optional namespace test) Linux with
`CAP_NET_ADMIN`.

```bash
git clone https://github.com/downwithbgp/forwarding-atlas.git
cd forwarding-atlas
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e '.[dev]'

make test          # unit, property, schema and document checks
make lint          # ruff check + format check
make demo          # run the synthetic inference demonstrations
make netns-test    # optional: isolated Linux namespace probe
```

If `make demo` is run before the committed example results are regenerated, it writes fresh JSON
results under `analysis/results/`. Committed examples identify the commit and environment that
produced them.

## Repository map

```text
research/            charter, questions, hypotheses, literature, methodology, limitations
platforms/           sourced platform inventories (MediaTek MT7621 first)
experiments/         experiment specifications, controls, synthetic scenarios
models/              learned-model artifacts and model documentation
schemas/             JSON Schemas for experiments, observations, manifests and models
src/forwarding_atlas package: DUT, inference, validation, manifests, CLI
tests/               unit, property, schema, integration and documentation tests
data/                small synthetic inputs and example manifests (no production data)
analysis/            reproducible synthetic results and analysis notes
papers/              publication planning and LaTeX source, when authorised
docs/                ADRs, safety gates, publication readiness, roadmap
tools/               small repository-maintenance utilities
```

The layout is intentionally small. Empty directories are not created merely to match a template.

## Evidence labels

Every non-obvious claim in this repository is expected to carry one of these labels:

| Label | Meaning |
|---|---|
| **Documented** | Stated in a primary public document (standard, datasheet, vendor manual, kernel documentation). |
| **Source-derived** | Inferred from public source code or patches; not observed on the target. |
| **Experimentally supported** | Observed in a controlled experiment; the environment and uncertainty are stated. |
| **Synthetic** | Observed only in the synthetic DUT or another explicitly artificial system. |
| **Hypothesised** | A falsifiable conjecture with no decisive evidence yet. |
| **Contradicted** | Public or experimental evidence conflicts with the claim. |
| **Unknown** | Not established; a named experiment or source is required. |

Owner-provided platform facts that have not been independently verified are labelled
**owner-reported** and are not treated as measurements.

## Safety boundary

The production ER-X is not an expendable research specimen. Phase I prohibits router login, remote
interrogation, production packet generation, port or VLAN changes, firmware installation, kernel
module loading, register access, offload reconfiguration, production traffic capture, stress testing
and service interruption. Physical experimentation requires a separate, explicit authorization gate:
[`docs/safety/physical-execution-gate.md`](docs/safety/physical-execution-gate.md).

If you are reading this repository and have network access: do not point any experiment at a device
you do not own or have explicit permission to test. The synthetic and namespace paths are the only
executable paths in Phase I.

## Licensing

This repository uses three licenses, by artifact type:

| Artifact | License |
|---|---|
| Software (`src/`, `tests/`, `tools/`, `schemas/`, CI configuration) | **Apache-2.0** |
| Original research documentation (`research/`, `platforms/`, `docs/`, `papers/`, top-level prose) | **CC BY 4.0** |
| Original publishable experimental data (`data/`, `analysis/results/`) | **CC0-1.0** |

See [`LICENSES/README.md`](LICENSES/README.md) for the exact scope and the full license texts.
Third-party references, quoted RFC text and cited figures remain under their own terms; they are
cited, not relicensed.

## Citation

Citation metadata is in [`CITATION.cff`](CITATION.cff). Until a DOI is assigned, cite the repository
and the specific commit. Please do not cite synthetic results as hardware findings.

## Independence

This is an independent personal research project by **Vadim Petrov**. It is not sponsored by,
endorsed by, affiliated with, or conducted on behalf of ESnet, Lawrence Berkeley National
Laboratory, the U.S. Department of Energy, Ubiquiti Inc., MediaTek Inc., or any other organisation.
Any errors are the author's own.

## Contributing and security

Contributions are welcome within the Phase I scope. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first.
Security-sensitive findings should follow [`SECURITY.md`](SECURITY.md); do not test them against
production infrastructure.

## Contact

- Maintainer: Vadim Petrov `<vadim@vadimpetrov.com>`
- Repository: <https://github.com/downwithbgp/forwarding-atlas>
- Issues: use the public issue tracker for non-sensitive research and engineering questions.
