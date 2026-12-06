# Phase II-A independent synthetic evaluation

**Status:** Synthetic, off-device evidence only. **No physical experiment has been performed, and no
production device has been contacted.**
**Run date:** 2026-12-06
**Command:**

```bash
.venv/bin/python -m forwarding_atlas.cli independent --root .
```

Raw output: [`results/phase2a-independent.json`](results/phase2a-independent.json) and
[`results/phase2a-independent.manifest.json`](results/phase2a-independent.manifest.json).

**Learner fingerprint:** `55e20a10a781e908938237f5eac4c0c6e76a80d1938d4f3f24d08faf837ef14c`
(a SHA-256 over `core.py`, `dut.py`, `inference.py` and `mealy.py`). Every result records the
fingerprint of the learner that produced it; a changed learner changes the fingerprint and therefore
the manifest hash.

The run is reproducible: repeated invocations produce an identical `result_hash`
(`7d8b62c6b1718298…`). Only the manifest `created_at` timestamp differs.

---

## 1. Question

Phase I evaluated the learner against a synthetic DUT that was **co-designed with it**: the device
and the hypothesis class share one author, one representation and one set of assumptions. That makes
in-class recovery partly circular.

Phase II-A asks a different question. Does the learner still behave correctly against devices
implemented independently, from a separate source tree, with different data structures, and covering
behaviour the hypothesis class cannot express?

To make independence enforceable rather than asserted:

- The independent devices import **only** `forwarding_atlas.core` (the shared stimulus and
  observation types) and the standard library. A test asserts they do not import the learner's DUT,
  inference, eligibility or hypothesis-construction modules.
- Four further devices were authored in a **separate agent context** that was given only
  `core.py`, `interface.py` and `conftest.py` and was denied the learner, the hypothesis class and
  the stimulus pools (see `src/forwarding_atlas/independent/blind_duts.py`). Those four are held out
  with respect to a pool that already existed.
- The learner sees a **closure-based observer** carrying only `reset` and `execute_sequence`. It has
  no reference through which to reach the device, its parameters or `ground_truth`. A test enforces
  this.
- `observer_id` is a constant for every device and `note` is empty, so no device identity leaks
  through the observation channel. A test enforces this.
- Ground truth is read only after the episode, for scoring.

## 2. What is being measured

Four achievements are reported separately and never merged:

1. **Recovery** — the device is inside the hypothesis class and the learner returns exactly the right
   member.
2. **Refutation** (`inconsistency-detected`) — the learner produced a stimulus for which *every*
   class member is refuted. This is the only class that proves the device lies outside the class.
3. **Ambiguity** (`ambiguity-preserved`) — the learner declined to claim a unique model but has no
   proof that the class is inadequate. This is **not** detection.
4. **Behavioural equivalence** (`behaviourally-equivalent`) — the learner named one in-class model
   that reproduces every held-out observation. The device's extra structure is unobservable on the
   tested domain. This is a **negative** result for detection and must not be reported as success.

`report §3` requires that these not be conflated. An earlier version of this evaluation counted
`ambiguous` as "detected"; that inflated the detection rate from 9/13 to 10/13 and was corrected
before publication.

## 3. Results

14 rule-learner cases, 2 pool-coverage cases, 1 L\* case. 699 observations, 0 unknown.

| Case | Author | Outcome | Final hypotheses | Observations |
|---|---|---|---:|---:|
| `linear_in_class` | first pass | **recovered** | 1 | 106 |
| `unseen_predicate` | first pass | refuted | 0 | 38 |
| `payload_dependent` | first pass | refuted | 0 | 41 |
| `history_dependent` | first pass | refuted | 0 | 53 |
| `asymmetric_bidirectional` | first pass | ambiguity (false) | 8 | 19 |
| `multi_timer` | first pass | refuted | 0 | 84 |
| `non_lru_eviction` | first pass | refuted | 0 | 53 |
| `hidden_contention` | first pass | behaviourally equivalent | 1 | 106 |
| `multi_table` | first pass | refuted | 0 | 44 |
| `nondeterministic` | first pass | refuted | 0 | 41 |
| `blind_traffic_class` | blind sub-agent | refuted | 0 | 38 |
| `blind_warmup_3` | blind sub-agent | ambiguity (false) | 8 | 19 |
| `blind_absolute_decay` | blind sub-agent | refuted | 0 | 38 |
| `blind_port_parity` | blind sub-agent | ambiguity (false) | 8 | 19 |

In-class cases: 1, recovered 1. Out-of-class cases: 13, refuted 9, unrefuted 4.

- **No false architectural attribution.** No case produced an in-class model with poor held-out
  accuracy. `hidden_contention` was identified with held-out accuracy 1.0, which is the correct
  verdict for that device on that domain (see §5), not a false claim.
- **Counterexamples are produced where refutation succeeds.** 9 refutations each carry a concrete
  refuting stimulus.
- **Uncertainty is preserved where the learner cannot decide.** In the three ambiguous cases the
  learner reports 8 surviving hypotheses rather than guessing one.

## 4. Negative result: the learner stops early and misses a refutation it could have made

All three ambiguous verdicts are **false ambiguities**. The learner stops when no remaining candidate
*splits* the surviving set — a statement about its own pool, not about the device. A post-hoc audit
checks every candidate the learner did **not** query and reports whether any of them would have
refuted *all* survivors:

| Case | Refuting candidate | Survivors | Queries used / available |
|---|---:|---:|---:|
| `asymmetric_bidirectional` | index 1 (length 3) | 8 | 6 / 30 |
| `blind_warmup_3` | index 1 (length 3) | 8 | 6 / 30 |
| `blind_port_parity` | index 1 (length 3) | 8 | 6 / 30 |

In each case the learner used 6 of 30 available stimuli and stopped with 8 survivors, while a
single unqueried 3-stimulus sequence would have refuted every one of them. The `max_queries` budget
was **not** the binding constraint (6 < 12).

The mechanism is structural: a candidate that refutes *everything* cannot split the survivors into
multiple groups, so the greedy "worst-case split" selector never picks it. The learner optimises for
information about *which* survivor is right, and never asks "is the class right at all".

This is a defect in the experimental-selection strategy, not in the hypothesis class. It is reported
here as a negative result and is the motivation for the strategy comparison in the experimental
efficiency track. It is **not** fixed in this commit: changing the learner would invalidate the
fingerprint on which these results depend. Any fix must be a new fingerprinted learner version
evaluated against the same frozen cases.

## 5. Negative result: hidden contention is unobservable on this domain

`hidden_contention` has a destination table (capacity 2) and a flow table (capacity 4) that contend.
The learner identified a single-table model with `flow_table_capacity=2` and reproduced **every**
held-out observation (15/15 sequences, accuracy 1.0).

Because the destination table also holds 2 entries and a flow cannot install without a destination
entry, the second table's limit is never the binding constraint on this stimulus domain. An
externally visible capacity of 2 is the correct description of what this device does; "two
interacting tables" is not recoverable from these observations. Any architectural claim would be
attribution beyond the evidence.

This is the cleanest demonstration in the Phase II-A set that **behavioural adequacy and structural
truth are different achievements**. It is carried into the identifiability track as an
observational-equivalence result.

## 6. Controlled pool-coverage experiment

To separate "the learner cannot detect this" from "this pool cannot detect this", one device was
evaluated against two pools. `TrafficClassGateOnlyDut` is identical to the in-class linear DUT except
that packets with `traffic_class > 32` are ineligible. Everything the hypothesis class can express is
unchanged.

| Case | Pool | Outcome |
|---|---|---|
| `gate_only_designed_pool` | designed pool (never varies `traffic_class`) | **behaviourally equivalent**, accuracy 1.0 |
| `gate_only_probe_pool` | same pool + 2 sequences varying `traffic_class` | **refuted**, 0 survivors |

The verdict changes only because the pool gained one dimension. This is the intended behaviour in
both directions: the learner is correct to be satisfied on the designed pool, and correct to refute
once the dimension is exercised.

**A caution this experiment earned.** The blind-authored `blind_traffic_class` device was also gated
on `traffic_class`, and it *was* refuted — but not because of the gate. The pool's `traffic_class` is
constant at 0 throughout, so the gate is unreachable; the device was refuted by its **LRU eviction**
policy, which differs from the in-class software fallback. Verified directly: on 7 of 30 pool
sequences the gated device and the ungated linear DUT disagree, all traceable to eviction. Reporting
"the learner detected a traffic-class gate" would have been false. This is why the gate needed the
controlled pair above.

## 7. Mealy (L\*) learning on the independent device

| Metric | Value |
|---|---:|
| States | 5 |
| Transitions | 25 |
| Membership queries | 256 |
| Observations collected | 871 |
| Held-out exact matches | 100 / 100 |

The L\* model matched 100/100 held-out random sequences of length 4–6 against an independently
implemented device. This is behavioural equivalence on a bounded alphabet, **not** structural
identification: the learned 5-state machine describes what the device does on this interface, not how
it is built.

## 8. Observational equivalence pairs

Two pairs are evaluated on a *defined* suite (the experimental interface the pair is claimed
equivalent under) and on an *intervention* suite (additional stimuli):

| Pair | Equivalent on defined suite | Equivalent on intervention suite |
|---|---|---|
| `storage_pair` (linear list vs dict+order) | yes (30 sequences) | yes (2 sequences) |
| `timer_pair` (idle-only vs idle+absolute) | yes (4 sequences) | **no** (1 sequence) |

`storage_pair` is an internal-representation difference with no external consequence: the two devices
are observationally identical on every stimulus tried, under any intervention in the suite. This is
the kind of pair the identifiability track requires.

`timer_pair` is the counter-example that keeps the result honest: two devices can be equivalent on a
restricted domain and distinguishable once the experiment is extended. "Equivalent" must always be
qualified by the interface and the domain.

## 9. Threats to validity

- **Shared stimulus vocabulary.** The independent devices import `forwarding_atlas.core`. If that
  type definition encodes an assumption the learner exploits, the independence is incomplete. It is a
  shared *interface*, not shared *logic*, but it is a coupling.
- **The designed pool is informed.** `generic_pool()` was written by the learner's author and
  covers the dimensions the class can express. It is not oracle-blind. The Phase I oracle-blind
  experiment is the relevant control and remains negative.
- **Blind authoring is not clean-room authorship.** The blind context was denied the learner's files
  by instruction and the read set was reported, but the separation is procedural, not cryptographic.
- **One seed, one run.** The rule learner is deterministic given the pool, so repeat runs are
  identical rather than independent. There is no distribution over the rule-learner results.
- **`traffic_class` coverage.** The designed pool never varies it, so any gate on it is untested
  except by the controlled pair in §6.
- **Nondeterminism is seeded.** `NondeterministicDut` uses a seeded PRNG that deliberately survives
  `reset()`; this models irreproducibility, but it is one modelled mechanism, not the space of
  physical nondeterminism.
- **No physical analogue.** Every path class here is an **oracle label** emitted by the DUT. On
  hardware a path class must be inferred from egress, timing and state history. None of these results
  transfer to the MT7621 or to EdgeOS without a calibrated measurement layer, and none are claimed to.

## 10. Conclusion

Against independently implemented devices the learner:

- recovers an in-class device exactly, and models it well enough for 100/100 held-out L\* prediction;
- refutes 9 of 13 out-of-class devices with concrete counterexamples, across unseen predicates,
  payload dependence, history dependence, multiple timers, non-LRU eviction, multiple tables and
  nondeterminism;
- produces no false architectural attribution and does not claim a unique model where the evidence
  is ambiguous.

And it fails in two informative ways:

- it stops with a false ambiguity in 3 cases, leaving a refutation unqueried that its own pool
  contained;
- one device with hidden table contention is genuinely indistinguishable from a smaller single table
  on the tested domain, and the learner rightly reports the smaller table.

The second failure is a property of the world, not of the learner. The first is a property of the
learner and is carried forward as a concrete, reproducible defect.
