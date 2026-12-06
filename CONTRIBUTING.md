# Contributing to Forwarding Atlas

Forwarding Atlas is a research repository. Contributions are judged first on **scientific honesty
and reproducibility**, then on code quality. A result that is carefully bounded and clearly labelled
is more valuable than a confident claim that outruns its evidence.

## Phase I scope

Phase I is an off-device research foundation. Acceptable contributions include:

- corrections or additional primary sources for the literature review and platform inventory;
- improvements to the experiment schemas, synthetic DUT, inference algorithms and tests;
- measurement-calibration plans and instrumentation-feasibility analysis;
- documentation, reproducibility fixes and accessibility improvements;
- negative results, failed hypotheses and ambiguity reports.

Out of scope for Phase I:

- any experiment against the production ER-X or any network the contributor does not own;
- packet generation, port/VLAN changes, firmware installation, register access, offload changes or
  traffic capture on production infrastructure;
- claims of MT7621 or EdgeOS behaviour derived only from upstream Linux, OpenWrt or a synthetic DUT;
- vendor SDKs, proprietary development tools or confidential material;
- Kubernetes, distributed orchestration or other infrastructure that the research question does not
  require.

Physical experimentation has a separate authorization gate. Do not open a pull request that assumes
it has been passed.

## Ground rules

1. **Label evidence.** Use the labels in the README: Documented, Source-derived, Experimentally
   supported, Synthetic, Hypothesised, Contradicted, Unknown, owner-reported. Do not silently
   promote one category to another.
2. **Preserve uncertainty.** An inference result must report ambiguity, missing observations and
   model-misspecification failures. Do not add a heuristic that forces a single answer when the
   evidence does not identify one.
3. **Do not invent references.** Every citation must resolve to a real, verifiable source. Prefer a
   DOI, RFC number, stable vendor URL or pinned commit. If a source cannot be verified, label it as
   unverified or remove it.
4. **Do not publish production data.** No credentials, private keys, personal information,
   production addresses, topology, packet captures or employer-confidential material. Use
   documentation prefixes and synthetic identifiers.
5. **Keep the safety boundary.** The production ER-X is not a test target. The namespace test must
   use uniquely named, disposable namespaces and must clean up after itself.
6. **Prefer the smallest adequate model.** A simpler model that is explicit about its limits is
   preferred to a more capable model whose assumptions are hidden.
7. **Preserve negative results.** If a hypothesis is falsified or a method fails, record it. Do not
   delete inconvenient evidence.

## Development setup

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e '.[dev]'
make test
make lint
```

The optional namespace integration test requires Linux and `CAP_NET_ADMIN`:

```bash
make netns-test
```

It creates two disposable network namespaces with a unique `fa-` prefix and a veth pair. It must not
touch existing namespaces or host interfaces. If the capability is unavailable, the test is skipped
unless `FORWARDING_ATLAS_REQUIRE_NETNS=1` is set.

## Tests and evidence

- New behaviour needs a regression test.
- New inference logic needs an invariant or property test where practical.
- New data formats need a JSON Schema and a validation test.
- New documentation should keep relative links valid; `tests/test_docs.py` checks this.
- Results committed under `analysis/results/` must be reproducible from a documented command and
  must include the run manifest or a reference to it.

Run `make check` before opening a pull request. It runs lint, formatting, unit/property tests,
schema validation and document checks.

## Commit messages

Use Conventional Commits, for example:

```text
feat(inference): report ambiguity when hypotheses are observationally equivalent
fix(dut): apply idle expiry before the next packet observation
docs(literature): add verified NetKAT automata-learning reference
test(schema): reject experiments with an empty stimulus list
```

Keep commits focused. A commit that changes a claim should include the evidence or the reasoning for
the change.

## Licensing and sign-off

By contributing, you agree that your contribution is licensed under the license that applies to the
artifact you are changing:

- software: Apache-2.0;
- documentation: CC BY 4.0;
- original experimental data: CC0-1.0.

Add a `Signed-off-by: Your Name <you@example.com>` line to each commit to certify the Developer
Certificate of Origin (DCO) 1.1. Do not contribute third-party code or text unless you have the
right to do so and the source is clearly attributed.

## Review

The maintainer reviews for:

- correctness and reproducibility;
- evidence-label discipline;
- safety-boundary compliance;
- privacy and licensing;
- unnecessary complexity or dependencies.

A review comment may ask for a claim to be weakened, a result to be labelled synthetic, or an
experiment to be deferred. That is part of the method, not a personal objection.
