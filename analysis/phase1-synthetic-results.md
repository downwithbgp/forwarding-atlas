# Phase I synthetic results

**Status:** Synthetic, off-device evidence only. **No physical experiment has been performed.**
**Code commit:** `d1a57b9` (the manifests record this commit)
**Run date:** 2026-12-06
**Command:**

```bash
.venv/bin/python -m forwarding_atlas.cli demo --out analysis/results --root . --host-label redacted
```

**Environment:** Python 3.12.3, Linux 6.8.0-149-generic, x86_64 KVM guest, 20 logical CPUs,
46 GiB RAM, no hardware timestamping. Host label redacted.

The raw outputs are in [`results/`](results/); the summary is
[`results/summary.json`](results/summary.json). The learner never reads the DUT's hidden
configuration; the `oracle_ground_truth` field is for post-hoc comparison only.

**Critical scope.** The synthetic DUT emits **oracle path labels** (`forwarded_hardware` /
`forwarded_software`). Those labels are not external measurements. The physical analogue is a path
class inferred from egress, timing and state history (H-009, `synthetic-inconclusive`). The candidate
pool is **oracle-informed**, not oracle-blind. The results demonstrate in-class parameter recovery
and honest ambiguity/misspecification reporting; they do not establish physical identifiability,
architectural attribution, or prediction of physical behaviour.

---

## 1. Result summary

| Scenario | Learner | Status | Initial → final hypotheses | Unknown observations | Time |
|---|---|---|---:|---:|---:|
| Baseline | Rule elimination | **identified** | 1,024 → 1 | 0 | 1.50 s |
| Ambiguous | Rule elimination | **ambiguous** | 1,024 → 2 | 0 | 1.44 s |
| Misspecified | Rule elimination | **inconsistent** | 1,024 → 0 | 0 | 1.55 s |
| Noisy observer | Rule elimination | **ambiguous** | 1,024 → 2 | 1 | 1.54 s |
| Hash/resource | Rule elimination | **ambiguous** | 16 → 2 | 0 | 0.03 s |
| Oracle-blind random | Rule elimination | **ambiguous** | 1,024 → 1,024 | 0 | 2.25 s |
| L\* baseline | Mealy L\* | **learned** | 4 states, 20 transitions | 0 | 0.04 s |

The L\* model achieved **150/150** exact matches on held-out random sequences of length 4–8, which
are disjoint from the depth-3 exhaustive equivalence test. A rule-of-three one-sided 95% lower bound
on the success probability is 98%. The run used 240 membership queries, 801 observations, 3
equivalence queries and 2 counterexamples over 3 rounds, with seed 0; cross-seed validation is
planned.

## 2. Baseline: in-class parameter recovery, not physical inference

The baseline scenario's hidden rule is inside the 1,024-hypothesis core class. The learner returned
exactly one hypothesis:

```json
{
  "max_frame_len": 1518,
  "allowed_protocols": ["udp", "tcp"],
  "allow_fragmented": false,
  "allow_extension_headers": false,
  "allow_vlan": true,
  "allow_srv6": false,
  "allow_vxlan": false,
  "flow_table_capacity": 4,
  "hash_buckets": 2,
  "bucket_capacity": 2,
  "idle_timeout_ticks": 4,
  "warmup_packets": 1,
  "on_table_full": "software_fallback",
  "flush_on_offload_change": true
}
```

The learner used discriminating experiments, then validated the sole survivor against all unqueried
candidate sequences (8 validation checks). The result is exact on the **10 free parameters** of the
core class. Four parameters (`hash_buckets`, `bucket_capacity`, `on_table_full`,
`flush_on_offload_change`) are fixed by the class, and five DUT fields (`offload_enabled`,
`require_bidirectional`, `ineligible_action`, `payload_dependent`, `payload_block_tag`) are not
represented in the class at all. The candidate pool was designed around the hidden hash, frame-size
boundaries and a payload witness, so the recovery is conditional on an oracle-informed pool.

Four parameters — `hash_buckets`, `bucket_capacity`, `on_table_full` and
`flush_on_offload_change` — are fixed by the core hypothesis class rather than inferred in this
scenario. The resource scenario addresses hash/bucket placement; table policy remains unexercised in
the core scenario.

**What this shows:** the inference machinery can recover an in-class parameter vector when the truth
is in the hypothesis class and an oracle-informed candidate pool exercises the relevant features.

**What this does not show:** anything about the MT7621. The synthetic DUT is not a model of the
device, the learner's hypothesis class overlaps the DUT's model family, and the path labels are
oracle labels rather than measurements.

## 3. Ambiguous: honest uncertainty about an unexercised feature

The ambiguous DUT permits SRv6, but the candidate pool intentionally contains no SRv6 stimulus. The
learner reduced the version space to two hypotheses. They differ **only** in `allow_srv6`:

| `allow_srv6` | Other parameters |
|---|---|
| `false` | identical |
| `true` | identical |

The result is **ambiguous**, not a fabricated single answer. The discriminating experiment is an
SRv6 stimulus; it was deliberately excluded from the allowed pool for this scenario.

**What this shows:** the framework reports pool-limited ambiguity when the stimulus domain does not
exercise a feature. This is not a proof of unidentifiability; the project's unidentifiability
criterion requires an argument that no allowed stimulus distinguishes the models.

## 4. Misspecified: the validation phase catches a false identification

The misspecified DUT makes eligibility depend on a payload tag, a feature outside the learner's
hypothesis class. During development, the first version of the learner declared the scenario
**identified** because it stopped as soon as one in-class hypothesis survived the learning queries.
That hypothesis was still falsified by an unqueried payload-sensitive sequence.

The final learner therefore performs a **validation pass** over all unqueried candidate sequences
before returning `identified`. In this run, validation found the counterexample:

- candidate index 16: `[send A, send blocked-payload, send blocked-payload]`
- actual outcomes: software, software, software
- the surviving in-class hypothesis predicted hardware on the blocked packets
- `validation_checks = 8`, final status **inconsistent**, remaining hypotheses **0**

**What this shows:** the framework detected **this injected, witness-backed** payload-dependent
misspecification instead of overclaiming. General misspecification detection is not established:
the witness was already in the candidate pool, and validation only runs when one hypothesis remains.

## 5. Noisy observer: missing observations leave genuine ambiguity

The noisy observer hides every fourth packet observation *within a query*, so the learner sees one
`unknown` observation in this run. The unknowns are compatible with any prediction; they are not
converted into negative outcomes. The learner reduced the version space to two hypotheses that differ
only in `flow_table_capacity` (2 vs 4). The hidden value is 4; the missing observation was one that
would have discriminated the capacity.

The single unknown is the fourth observation of candidate 15 (`a,b,c,c`), the only core-pool
sequence that installs at least three flows and can separate capacity 2 from 4. This demonstrates
correct handling of a hidden observation, not general robustness to arbitrary unknown observations.

**What this shows:** the framework preserves epistemic uncertainty caused by missing observations. A
more aggressive noise model would produce more unknowns and larger ambiguity sets; that is a Phase II
calibration question.

## 6. Resource/hash scenario: a pool-limited capacity ambiguity

The resource scenario's hidden configuration is:

```text
flow_table_capacity = 2
hash_buckets = 2
bucket_capacity = 1
on_table_full = software_fallback
```

The learner returned two hypotheses that differ only in `flow_table_capacity` (2 vs 4). Both agree
on `hash_buckets = 2`, `bucket_capacity = 1`, and `on_table_full = software_fallback`.

**Why capacity is ambiguous:** with two hash buckets and one slot per bucket, at most two flows can
be installed regardless of the global table capacity. A table capacity of 4 is never exercised. The
candidate pool cannot distinguish capacity 2 from capacity 4 under this bucket configuration. This is
a **pool-limited ambiguity of the experiment**, not a proof that no allowed intervention could
distinguish the capacities.

**What this shows:** under the assumed FNV-1a hash and the chosen flow pairs, the learner recovered
the bucket count and per-bucket capacity while reporting that global capacity was unexercised. This is
not general hash-structure recovery and not a physical claim.

## 7. L\*: behavioural learning without the rule class

The L\* scenario uses a bounded alphabet:

```text
send A, send B, set_offload(false), set_offload(true), flush_flows
```

Time is intentionally absent; timer learning is a Phase II extension. The DUT has a one-entry flow
table and flush-on-offload-change.

The learner recovered a **4-state, 20-transition Mealy machine** using 240 membership queries, 3
equivalence queries and 2 counterexamples. The learned machine matched the DUT on **150/150**
held-out random sequences of length 4–8, disjoint from the depth-3 exhaustive equivalence test. The
one-sided 95% lower bound on success probability is 98% (rule of three). Seed 0 was used; cross-seed
validation is planned.

**What this shows:** a general active learner can recover stateful input/output behaviour without
being told the rule structure, on a bounded synthetic domain.

**What this does not show:** that the physical device is a 4-state machine, that the abstraction
scales to timers/resource counters, or that L\* will work on a noisy physical oracle.

## 7.1 Oracle-blind random-pool qualification

The oracle-blind tool generates 20 random stimulus sequences (seed 0) over a broad packet-feature
space without using the hidden configuration or the hand-designed flow pairs. Most stimuli are
packets, but each random packet is a distinct flow, so the pool lacks repeated-flow/steady-state
contrasts. The learner found **no candidate that split the 1,024 core hypotheses** and returned
**ambiguous** with 1,024 hypotheses remaining, 0 unknown observations, in 2.25 s.

This is a negative/qualification result, and it is important: exact recovery on the baseline is
conditional on a **designed discriminator pool**. Random independent-packet stimuli are not a
substitute for controlled flow repetition, matched-length controls or targeted collision pairs. The
random pool does not challenge the baseline result; it scopes it. See
[`results/oracle-blind.json`](results/oracle-blind.json) and
[`../tools/oracle_blind_eval.py`](../tools/oracle_blind_eval.py).

## 8. Cross-cutting findings

1. **In-class parameter recovery is possible** when the truth is in the class and a designed,
   oracle-informed candidate pool exercises it. This is achievement (1), not physical identification.
   The random-pool result shows that an unstructured pool can leave the entire version space intact.
2. **Ambiguity is a first-class result**; the framework reports pool-limited ambiguity instead of
   fabricating a single model. It does not prove unidentifiability.
3. **This injected misspecification was detected** by validating the sole survivor against unqueried
   stimuli. General misspecification detection is not established.
4. **Missing observations reduce identifiability** but do not become false negatives.
5. **Resource structure is partly identifiable under the assumed hash and chosen pairs**; global
   capacity was unexercised. This is not general hash-structure recovery.
6. **Synthetic success is not physical evidence.** The DUT, the hypothesis class, the oracle path
   labels and the candidate pool are all synthetic artifacts.
7. **The four achievements are distinct**: class-member identification, observationally equivalent
   behavioural learning, prediction of unseen behaviour, and identification of the actual physical
   implementation. Phase I demonstrates only the first two on a bounded synthetic domain and a
   partial third on synthetic held-out sequences.

## 9. Limitations

- The synthetic DUT is not an MT7621 and does not model its switch, PPE, timers, hash function or
  firmware.
- The learner's hypothesis class overlaps the DUT's model family; this is a circularity risk.
- The synthetic DUT emits oracle path labels; the physical path class must be inferred from measured
  egress, timing and state history.
- The candidate pool is finite and oracle-informed. Ambiguity may be an artifact of pool design, and
  exact recovery is conditional on that design. The oracle-blind random pool left all 1,024 core
  hypotheses intact; an oracle-blind pool with repeated-flow controls remains future work.
- The rule learner is deterministic and seed-independent; the committed run uses seed 0. L* uses seed
  0; cross-seed validation is planned.
- The noisy observer is a simple deterministic wrapper, not a calibrated measurement-noise model.
- L\* uses a small alphabet without real time; timer/resource learning is a Phase II extension.
- No timing calibration or physical measurement is involved.
- The manifests record the code commit; some show `dirty: true` because previously generated result
  files were untracked or modified when the manifest was created. The baseline manifest, created
  before any result file existed, shows `dirty: false`.

## 10. Reproduction and provenance

- Code commit: `d1a57b9`
- Raw results: [`results/`](results/)
- Summary: [`results/summary.json`](results/summary.json)
- Run manifests: `results/*.manifest.json`
- Fixture generator: [`../tools/export_fixtures.py`](../tools/export_fixtures.py)
- Scenario definitions: [`../data/synthetic/scenarios/`](../data/synthetic/scenarios/)
- Candidate pools: [`../data/synthetic/candidate-pools.json`](../data/synthetic/candidate-pools.json)
- L\* scenario: [`../data/synthetic/lstar.json`](../data/synthetic/lstar.json)
- Oracle-blind result: [`results/oracle-blind.json`](results/oracle-blind.json)
- Oracle-blind tool: [`../tools/oracle_blind_eval.py`](../tools/oracle_blind_eval.py)

To reproduce, install the package and run the command at the top of this page. The result JSON
includes the oracle ground truth for post-hoc comparison; the learner never reads it.

`result_hash` is computed over the result object before the `manifest` key is added and includes
volatile fields such as `elapsed_seconds`; it is a record-integrity hash, not a bit-for-bit
reproduction check. The observations, status and hypothesis sets are the reproducibility targets.
The baseline manifest has `dirty: false`; later manifests have `dirty: true` because earlier result
files were modified or untracked when those manifests were created.

## 11. Hypothesis impact

The synthetic evidence updates the hypothesis registry as follows; the mapping is in
[`../research/hypotheses/synthetic-evidence.md`](../research/hypotheses/synthetic-evidence.md):

- `synthetic-class-member-recovered`: H-001, H-002, H-003, H-004, H-005, H-006, H-007, H-008,
  H-013, H-015, H-019.
- `synthetic-supported` (methodological caution): H-017.
- `synthetic-inconclusive`: H-009, H-010, H-012, H-014, H-016, H-018.
- `documented`/unchanged: H-011, H-020.

No hypothesis is `experimentally-supported`; no physical evidence exists.
