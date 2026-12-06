# Synthetic evidence for the hypothesis registry

This page maps the Phase I synthetic results to the hypothesis registry. It is the audit trail for
the status changes.

**Scope:** synthetic DUT and off-device learning only. Nothing here is physical evidence about the
MT7621, EdgeOS or any production device. The physical hypotheses remain untested. See
[`../../analysis/phase1-synthetic-results.md`](../../analysis/phase1-synthetic-results.md).

## What the synthetic results can and cannot establish

| Achievement | Phase I status |
|---|---|
| **1. Identify a member of a predefined hypothesis class** | Demonstrated on a co-designed synthetic DUT with an oracle-informed candidate pool. This is the strongest claim the rule learner supports. |
| **2. Learn an observationally equivalent behavioural model** | Demonstrated for a bounded L* alphabet on a small synthetic DUT. It is behavioural equivalence on that domain, not physical equivalence. |
| **3. Predict previously unseen behaviour** | Partially demonstrated on held-out synthetic sequences; no physical held-out prediction exists. |
| **4. Identify the actual physical implementation** | **Not attempted.** No physical experiment has been executed; no silicon attribution is claimed. |

The synthetic DUT emits **oracle path labels**. The learner reads those labels; the physical analogue
must infer a path class from measured egress, timing and state history. The synthetic success
therefore does not transfer to the physical inference problem without a calibrated measurement layer.

The candidate pool is **oracle-informed**: it was designed around the synthetic hash, frame-size
boundaries and a payload witness. Exact recovery is conditional on that pool. It is not an
oracle-blind evaluation.

## Status table

| Hypothesis | Synthetic status | Evidence | Caveat |
|---|---|---|---|
| H-001 Header-and-state determinism | `synthetic-class-member-recovered` | The co-designed DUT is deterministic and the learner recovered its header/state parameters. | Determinism is a design choice, not a property of the physical device. |
| H-002 First packet is slow | `synthetic-class-member-recovered` | The co-designed DUT forwards the first packet on the software path and later packets on the accelerated path; the learner identified `warmup_packets=1`. | The physical first-packet behaviour is unknown. |
| H-003 Finite flow table with observable capacity | `synthetic-class-member-recovered` | The learner identified `flow_table_capacity=4` on the baseline DUT. | Capacity can be unobservable under some bucket configurations; the hash scenario reports that ambiguity. |
| H-004 Hash-bucket contention | `synthetic-class-member-recovered` | The resource learner recovered `hash_buckets=2` and `bucket_capacity=1` in both surviving hypotheses for the assumed hash and chosen flow pairs. | This is the synthetic FNV-1a hash, not the MT7621 hash; global capacity remained ambiguous. |
| H-005 Bounded idle expiry | `synthetic-class-member-recovered` | The learner identified `idle_timeout_ticks=4`; the DUT expires flow state after the configured ticks. | Tick units are synthetic; no real-time claim. |
| H-006 Extension headers/fragmentation modify eligibility | `synthetic-class-member-recovered` | The learner identified `allow_extension_headers=false` and `allow_fragmented=false` from matched probes. | The probe set is finite; not every header combination was exercised. |
| H-007 VLAN/encapsulation changes eligibility | `synthetic-class-member-recovered` | The learner identified `allow_vlan=true`, `allow_srv6=false`, `allow_vxlan=false`; the ambiguous scenario leaves `allow_srv6` ambiguous when no SRv6 stimulus is allowed. | The SRv6 ambiguity is pool-limited; the physical device may differ. |
| H-008 Configuration changes affect established state | `synthetic-class-member-recovered` | The L* machine learned offload/flush/first-packet state transitions; the DUT implements flush-on-offload-change. | The core rule class fixes `flush_on_offload_change=true`, so the parameter was not independently identified by the rule learner. |
| H-009 Calibrated latency separates paths | `synthetic-inconclusive` | The DUT emits oracle latency buckets, but no calibrated timing experiment was run. | Phase II measurement calibration is required. |
| H-010 Some properties are unidentifiable | `synthetic-inconclusive` | Two ambiguity results: SRv6 eligibility when SRv6 is excluded from the pool, and table capacity when bucket capacity limits installation to two flows. | These are pool-limited ambiguity demonstrations, **not** a proof of unidentifiability. The project's unidentifiability criterion is not met. |
| H-011 Upstream source is not EdgeOS behaviour | `documented` | Unchanged from the source-derived platform analysis. | No synthetic test can establish vendor-firmware equivalence. |
| H-012 Observer effects are measurable and bounded | `synthetic-inconclusive` | The noisy observer models missing observations, not instrumented observer effects. | Requires Track B instrumentation on a physical device. |
| H-013 Resource contention produces observable transitions | `synthetic-class-member-recovered` | The resource scenario shows table/bucket limits affecting which flows install; the learner recovers bucket count under the assumed hash and reports capacity ambiguity. | The transition is synthetic and deterministic; physical queueing/CPU contention is not modelled. |
| H-014 Protocol semantics vs implementation limits are separable | `synthetic-inconclusive` | The synthetic DUT has only an allowlist; the learner recovered `allowed_protocols` and header flags. | The synthetic model has no protocol-semantics layer, so it cannot separate semantic drops from implementation limits. |
| H-015 Finite Mealy abstraction is adequate for a bounded domain | `synthetic-class-member-recovered` | L* learned a 4-state, 20-transition machine; held-out lengths 4-8 produced 150/150 exact matches, with a rule-of-three one-sided 95% lower bound of 98%. | The alphabet excludes timers and real time; the physical device may not be finite-state. Lengths 1-3 were exhaustively covered by the equivalence test. |
| H-016 Controls distinguish absence of behaviour from absence of observation | `synthetic-inconclusive` | Controls are specified and the learner has a validation pass, but no physical capture/control experiment was run. | Requires Phase II execution. |
| H-017 Synthetic success is necessary but not sufficient | `synthetic-supported` | The injected payload-dependent scenario produced an inconsistency; the ambiguous scenarios produced ambiguity sets. | Misspecification detection was witness-dependent: the payload witness was in the pool. The synthetic DUT still shares a model family with the learner. |
| H-018 Low-load paths may be indistinguishable | `synthetic-inconclusive` | No load-dependent timing experiment was run. | Requires calibrated physical load experiments. |
| H-019 IPv6-first methodology is feasible | `synthetic-class-member-recovered` | All synthetic stimuli are IPv6-only; the rule and L* learners operate without IPv4. | This is methodology feasibility in the synthetic domain only; physical IPv6 support is unknown. |
| H-020 Device behaviour is not silicon behaviour | `documented` | Unchanged; the synthetic DUT is not a silicon model. | The project must continue to separate device-level observations from silicon attribution. |

## Status discipline

- `synthetic-class-member-recovered` means the learner recovered a design parameter or in-class
  behaviour of a **co-designed synthetic article**. It is not evidence that the physical hypothesis
  is true.
- `synthetic-supported` is used only for a methodological claim that the synthetic experiments can
  actually address (H-017).
- `synthetic-inconclusive` means the synthetic programme did not test the hypothesis, or the test
  could not distinguish it.
- `documented` means a primary public source states the claim; it is not a synthetic result.

The registry's `notes` fields retain their original platform cautions. This page is the additional
synthetic-evidence record and the audit trail for the status changes.
