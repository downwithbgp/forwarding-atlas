# Phase I synthetic results

**Status:** Synthetic, off-device evidence only. **No physical experiment has been performed.**
**Code commit:** `0a1c711` (the manifests record this commit)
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

---

## 1. Result summary

| Scenario | Learner | Status | Initial → final hypotheses | Unknown observations | Time |
|---|---|---|---:|---:|---:|
| Baseline | Rule elimination | **identified** | 1,024 → 1 | 0 | 1.99 s |
| Ambiguous | Rule elimination | **ambiguous** | 1,024 → 2 | 0 | 2.03 s |
| Misspecified | Rule elimination | **inconsistent** | 1,024 → 0 | 0 | 1.77 s |
| Noisy observer | Rule elimination | **ambiguous** | 1,024 → 2 | 1 | 1.59 s |
| Hash/resource | Rule elimination | **ambiguous** | 16 → 2 | 0 | 0.03 s |
| L\* baseline | Mealy L\* | **learned** | 4 states, 20 transitions | 0 | 0.02 s |

The L\* model achieved **150/150** exact matches on held-out random sequences (length ≤ 8) and used
240 membership queries, 3 equivalence queries and 2 counterexamples over 3 rounds.

## 2. Baseline: exact recovery inside the hypothesis class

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
candidate sequences (8 validation checks). The result is an exact match to the hidden configuration.

Four parameters — `hash_buckets`, `bucket_capacity`, `on_table_full` and
`flush_on_offload_change` — are fixed by the core hypothesis class rather than inferred in this
scenario. The resource scenario addresses hash/bucket placement; table policy remains unexercised in
the core scenario.

**What this shows:** the inference machinery can recover a rule from black-box observations when the
true rule is in the hypothesis class and the candidate pool exercises the relevant features.

**What this does not show:** anything about the MT7621. The synthetic DUT is not a model of the
device, and the learner's hypothesis class overlaps the DUT's model family.

## 3. Ambiguous: honest uncertainty about an unexercised feature

The ambiguous DUT permits SRv6, but the candidate pool intentionally contains no SRv6 stimulus. The
learner reduced the version space to two hypotheses. They differ **only** in `allow_srv6`:

| `allow_srv6` | Other parameters |
|---|---|
| `false` | identical |
| `true` | identical |

The result is **ambiguous**, not a fabricated single answer. The discriminating experiment is an
SRv6 stimulus; it was deliberately excluded from the allowed pool for this scenario.

**What this shows:** the framework reports observational ambiguity when the stimulus domain does not
exercise a feature. This is the desired behaviour for a scientific instrument.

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

**What this shows:** the framework can detect model misspecification instead of overclaiming. The
validation phase is a direct response to a real failure mode found during Phase I development.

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

## 6. Resource/hash scenario: a genuine identifiability limit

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
an **identifiability limit of the experiment**, not a learner failure.

**What this shows:** the framework can identify hash-bucket structure while reporting that a global
capacity is unobservable. This is exactly the kind of limit the project must report rather than
guess.

## 7. L\*: behavioural learning without the rule class

The L\* scenario uses a bounded alphabet:

```text
send A, send B, set_offload(false), set_offload(true), flush_flows
```

Time is intentionally absent; timer learning is a Phase II extension. The DUT has a one-entry flow
table and flush-on-offload-change.

The learner recovered a **4-state, 20-transition Mealy machine** using 240 membership queries, 3
equivalence queries and 2 counterexamples. The learned machine matched the DUT on **150/150**
held-out random sequences (length ≤ 8).

**What this shows:** a general active learner can recover stateful input/output behaviour without
being told the rule structure, on a bounded synthetic domain.

**What this does not show:** that the physical device is a 4-state machine, that the abstraction
scales to timers/resource counters, or that L\* will work on a noisy physical oracle.

## 8. Cross-cutting findings

1. **Exact recovery is possible** when the truth is in the class and the candidate pool exercises it.
2. **Ambiguity is a first-class result**; the framework reports it instead of fabricating a single
   model.
3. **Model misspecification is detectable** by validating the sole survivor against unqueried
   stimuli. The validation pass fixed a real false-identification bug found in development.
4. **Missing observations reduce identifiability** but do not become false negatives.
5. **Resource structure can be partly identifiable**: hash/bucket structure was identified while
   global capacity was not, because the experiment could not exercise capacity beyond the bucket
   limit.
6. **Synthetic success is not physical evidence.** The DUT, the hypothesis class and the candidate
   pool are all synthetic artifacts.

## 9. Limitations

- The synthetic DUT is not an MT7621 and does not model its switch, PPE, timers, hash function or
  firmware.
- The learner's hypothesis class overlaps the DUT's model family; this is a circularity risk.
- The candidate pool is finite. Ambiguity may be an artifact of pool design, although reporting it is
  still the correct epistemic result.
- The noisy observer is a simple deterministic wrapper, not a calibrated measurement-noise model.
- L\* uses a small alphabet without real time; timer/resource learning is a Phase II extension.
- No timing calibration or physical measurement is involved.
- The manifests record the code commit; some show `dirty: true` because previously generated result
  files were untracked or modified when the manifest was created. The baseline manifest, created
  before any result file existed, shows `dirty: false`.

## 10. Reproduction and provenance

- Code commit: `0a1c711`
- Raw results: [`results/`](results/)
- Summary: [`results/summary.json`](results/summary.json)
- Run manifests: `results/*.manifest.json`
- Fixture generator: [`../tools/export_fixtures.py`](../tools/export_fixtures.py)
- Scenario definitions: [`../data/synthetic/scenarios/`](../data/synthetic/scenarios/)
- Candidate pools: [`../data/synthetic/candidate-pools.json`](../data/synthetic/candidate-pools.json)
- L\* scenario: [`../data/synthetic/lstar.json`](../data/synthetic/lstar.json)

To reproduce, install the package and run the command at the top of this page. The result JSON
includes the oracle ground truth for post-hoc comparison; the learner never reads it.

`result_hash` is computed over the full result object including `elapsed_seconds`; it is a
record-integrity hash, not a bit-for-bit reproduction check. The observations, status and hypothesis
sets are the reproducibility targets. The baseline manifest has `dirty: false`; later manifests have
`dirty: true` because earlier result files were modified or untracked when those manifests were
created.

## 11. Hypothesis impact

The synthetic evidence updates the hypothesis registry as follows; the mapping is in
[`../research/hypotheses/synthetic-evidence.md`](../research/hypotheses/synthetic-evidence.md):

- `synthetic-supported`: H-001, H-002, H-003, H-004, H-005, H-006, H-007, H-008, H-010, H-013,
  H-014, H-015, H-017, H-019.
- `synthetic-inconclusive`: H-009, H-012, H-016, H-018.
- `documented`/unchanged: H-011, H-020.

No hypothesis is `experimentally-supported`; no physical evidence exists.
