# Synthetic experiments

The synthetic experiments test the **inference methodology**, not the MT7621. They are off-device,
deterministic and safe to run on the development host.

**Critical scope.** The DUT emits oracle path labels and the candidate pool is oracle-informed.
These scenarios demonstrate in-class parameter recovery, ambiguity reporting and witness-backed
misspecification detection. They do not establish physical identifiability, architectural
attribution or general misspecification detection. The L\* held-out set uses lengths 4-8, disjoint
from its depth-3 exhaustive equivalence test.

## Scenarios

| Scenario | Hidden ground truth | What it tests | Expected outcome |
|---|---|---|---|
| `baseline` | A rule inside the learner's hypothesis class | In-class parameter recovery and stateful learning | Exact on free parameters; held-out lengths 4-8 |
| `ambiguous` | Two rules that differ only on a feature not exercised by the allowed stimuli | Ambiguity reporting | Non-singleton ambiguity set, not a fabricated single answer |
| `misspecified` | A rule outside the hypothesis class (for example, payload-dependent) | Injected, witness-backed misspecification | Inconsistency when the witness is in the pool; not general detection |
| `noisy` | Baseline rule with a deterministic observer that returns `unknown` | Missing-observation handling | Unknowns preserved; confidence reduced; no silent negative conversion |
| `hash` | A finite table with two hash buckets and one slot per bucket; capacity and policy are varied | Resource placement and identifiability | Hash/bucket structure recovered; capacity reported as ambiguous when unexercised |

## What the synthetic DUT models

- A finite flow table with capacity and set-associative hash buckets.
- First-packet software processing and subsequent accelerated processing.
- Idle expiry in discrete ticks.
- Configuration transitions (offload enable/disable, flush-on-change).
- A hidden eligibility predicate over packet features (size, protocol, extension headers,
  fragmentation, VLAN, VXLAN, SRv6).
- A deterministic observer wrapper that can hide observations.

## What it does not model

- The MT7621's actual PPE, switch, timers, hash or firmware.
- Real-time clock drift, host scheduling jitter, capture loss or NIC offload.
- A physical device's full packet space or nondeterminism.
- EdgeOS configuration-engine semantics.

## Reproducibility

Every run records:

- the scenario file and its hash;
- the hidden ground truth (for analysis only, never shown to the learner);
- the learner configuration and seed;
- the query budget and held-out sequence generator;
- the code commit and environment manifest;
- the exact observations and the learner's status.

The learner must not read the hidden ground truth. The analysis may compare the learner's output with
it after the run.

## Relationship to physical experiments

The synthetic baseline tests the machinery. The ambiguous and misspecified scenarios test whether the
machinery would overclaim on a **co-designed synthetic article**, not on a physical device. A
synthetic pass does **not** establish that the same method will work on the ER-X (H-017).

See [`../../analysis/phase1-synthetic-results.md`](../../analysis/phase1-synthetic-results.md) for
the actual results once the software phase has run.
