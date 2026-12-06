# ADR 0003 — Implementation language and tooling

- **Status:** Accepted for Phase I
- **Date:** 2026-12-06
- **Deciders:** Vadim Petrov
- **Related:** [`../../pyproject.toml`](../../pyproject.toml), [`../../Makefile`](../../Makefile)

## Context

Phase I needs foundational off-device software for:

- versioned experiment definitions, stimuli, observations and run manifests;
- a synthetic DUT;
- inference algorithms and analysis;
- schema validation and regression tests;
- reproducible execution on the development host.

The implementation language and tooling should minimise unnecessary infrastructure, be reviewable by
a research audience, and remain portable to a future physical phase. The project explicitly avoids
premature Kubernetes, distributed orchestration or a database.

## Decision

**Use Python 3.11+ for the Phase I research software, with the standard library plus
`jsonschema` as the only runtime dependency. Use `pytest` for tests and `ruff` for lint/format.
Use JSON for machine-readable runtime data and JSON Schema for validation. Use YAML for
human-authored research registries, validated in tests with `PyYAML` as a development dependency.**

Package layout:

```text
src/forwarding_atlas/   core package
tests/                  unit, property, schema, integration and documentation tests
schemas/                JSON Schemas
data/                   small synthetic inputs and example manifests
analysis/               reproducible results and analysis notes
```

The CLI entry point is `forwarding-atlas`. The synthetic demo is reproducible from a documented
command and a seed.

## Why Python

1. **Readability for review.** The inference algorithms and synthetic DUT are research artifacts;
   reviewers should be able to inspect the logic without a systems-language reading burden.
2. **Fast iteration.** Phase I is exploratory methodology work. Python shortens the loop between
   hypothesis, implementation and test.
3. **Scientific ecosystem.** The broader research community can read, run and extend the code. This
   matters for replication and for a public research package.
4. **Adequate performance.** The synthetic DUT and finite hypothesis space are small. Performance
   bottlenecks can be measured and optimised, or moved to a compiled extension later.
5. **Low dependency surface.** `jsonschema` is the only runtime dependency. There is no database,
   message queue, container orchestrator or web service.

## Why not other languages

### Rust

Rust would give performance and strong typing, but Phase I does not need them yet. The extra
implementation and review effort would slow the methodology work. A Rust core is a reasonable Phase
II option if the learner's state space grows or if the physical harness needs a high-performance
packet path.

### Go

Go is a good systems language, but its ecosystem for automata learning and scientific reporting is
less convenient for this phase. It would not materially improve the methodology.

### C / C++

Rejected for Phase I: memory-safety and build complexity without a demonstrated performance need.
The measurement path may use C-based tools (pktgen, libpcap, AF_XDP) as external components.

### Shell / notebooks only

Rejected as the primary implementation: hard to test, hard to review, and prone to environment
drift. Shell is used for the namespace integration test and Make targets; notebooks are not a
reproducibility strategy.

## Dependencies and constraints

- **Runtime:** `jsonschema>=4.10`.
- **Development:** `pytest>=8`, `ruff>=0.6`, `PyYAML>=6` (for YAML registry validation).
- **No proprietary tools.** No vendor SDK, no closed-source analyser.
- **No infrastructure.** No Kubernetes, no cloud service, no database.
- **Deterministic seeds.** Every stochastic experiment records its seed.
- **Run manifests.** Every run records the code commit, environment, dependency versions, experiment
  hash and result hash.

## Consequences

### Positive

- Low barrier to review and replication.
- Fast iteration on the inference methodology.
- Small dependency and operational surface.
- Easy integration with Linux namespaces and packet-crafting tools.

### Negative / risks

- Python performance may limit the size of the hypothesis space or L\* alphabet.
- Dynamic typing requires discipline; type hints and tests mitigate but do not eliminate errors.
- The Python environment itself is a reproducibility dependency; run manifests and pinned versions
  are mandatory.
- A future physical harness may need a compiled packet path; the architecture keeps the inference
  layer separate so this is an adapter change, not a rewrite.
- Phase I is documented and tested as an editable/source-tree install (`pip install -e .`). The
  top-level JSON Schemas are not packaged into a wheel; a non-editable wheel install would not find
  them. Packaging the schemas (or moving them under `src/forwarding_atlas/`) is a Phase II task.

## Validation

- `make test` runs unit, property, schema and document tests.
- `make lint` runs `ruff check` and `ruff format --check`.
- `make demo` regenerates the synthetic results.
- `make netns-test` runs the isolated Linux namespace probe when the capability is available.
- CI runs lint and tests on Python 3.12.

## Revision history

| Date | Change |
|---|---|
| 2026-12-06 | Initial decision for Phase I. |
