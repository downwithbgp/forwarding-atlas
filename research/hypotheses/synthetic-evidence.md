# Synthetic evidence for the hypothesis registry

This page maps the Phase I synthetic results to the hypothesis registry. It is the audit trail for
the status changes from `proposed`/`documented` to `synthetic-supported` or
`synthetic-inconclusive`.

**Scope:** synthetic DUT and off-device learning only. Nothing here is physical evidence about the
MT7621, EdgeOS or any production device. See
[`../../analysis/phase1-synthetic-results.md`](../../analysis/phase1-synthetic-results.md).

| Hypothesis | Synthetic status | Evidence | Caveat |
|---|---|---|---|
| H-001 Header-and-state determinism | `synthetic-supported` | Baseline rule learner recovered the hidden header/state rule exactly; the DUT is deterministic by construction. | Determinism is a design choice, not a property of the physical device. |
| H-002 First packet is slow | `synthetic-supported` | The synthetic DUT forwards the first packet on the software path and later packets via the accelerated path; the baseline learner identified `warmup_packets=1`. | The physical first-packet behaviour is unknown. |
| H-003 Finite flow table with observable capacity | `synthetic-supported` | Baseline identified `flow_table_capacity=4`; the DUT enforces a finite table and exposes fallback/eviction behaviour. | The hash scenario shows capacity can be unobservable under some bucket configurations. |
| H-004 Hash-bucket contention | `synthetic-supported` | The resource learner recovered `hash_buckets=2` and `bucket_capacity=1` in both surviving hypotheses; candidate flows B/C collide under the synthetic hash. | This is the synthetic hash, not the MT7621 hash. Capacity was ambiguous. |
| H-005 Bounded idle expiry | `synthetic-supported` | Baseline identified `idle_timeout_ticks=4`; the DUT expires flow state after the configured idle ticks. | Tick units are synthetic; no real-time claim. |
| H-006 Extension headers/fragmentation modify eligibility | `synthetic-supported` | Baseline identified `allow_extension_headers=false` and `allow_fragmented=false` from matched probes. | The probe set is finite; not every header combination was exercised. |
| H-007 VLAN/encapsulation changes eligibility | `synthetic-supported` | Baseline identified `allow_vlan=true`, `allow_srv6=false`, `allow_vxlan=false`; the ambiguous scenario leaves `allow_srv6` ambiguous when no SRv6 stimulus is allowed. | SRv6 ambiguity is deliberate; the physical device may differ. |
| H-008 Configuration changes affect established state | `synthetic-supported` | The L* machine learned offload/flush/first-packet state transitions; the DUT implements flush-on-offload-change. | The core rule class fixes `flush_on_offload_change=true`, so the parameter was not independently identified by the rule learner. |
| H-009 Calibrated latency separates paths | `synthetic-inconclusive` | The DUT emits latency buckets, but no calibrated timing experiment was run. | Phase II measurement calibration is required. |
| H-010 Some properties are unidentifiable | `synthetic-supported` | Two ambiguity results: SRv6 eligibility when SRv6 is excluded from the pool, and table capacity when bucket capacity limits installation to two flows. | These are synthetic-domain identifiability limits, not a proof about the device. |
| H-011 Upstream source is not EdgeOS behaviour | `documented` | Unchanged from the source-derived platform analysis. | No synthetic test can establish vendor-firmware equivalence. |
| H-012 Observer effects are measurable and bounded | `synthetic-inconclusive` | The noisy observer models missing observations, not instrumented observer effects. | Requires Track B instrumentation on a physical device. |
| H-013 Resource contention produces observable transitions | `synthetic-supported` | The resource scenario shows table/bucket limits affecting which flows install; the learner recovers hash/bucket structure and reports capacity ambiguity. | The transition is synthetic and deterministic; physical queueing/CPU contention is not modelled. |
| H-014 Protocol semantics vs implementation limits are separable | `synthetic-supported` | The baseline learner distinguished UDP/TCP from ICMPv6 and recovered extension-header/fragmentation flags. | The synthetic model does not implement full RFC semantics; physical semantic validation is future work. |
| H-015 Finite Mealy abstraction is adequate for a bounded domain | `synthetic-supported` | L* learned a 4-state, 20-transition machine with 150/150 held-out exact matches on a bounded alphabet. | The alphabet excludes timers and real time; the physical device may not be finite-state. |
| H-016 Controls distinguish absence of behaviour from absence of observation | `synthetic-inconclusive` | Controls are specified and the learner has a validation pass, but no physical capture/control experiment was run. | Requires Phase II execution. |
| H-017 Synthetic success is necessary but not sufficient | `synthetic-supported` | The misspecified scenario produced an inconsistency rather than false confidence; the ambiguous scenarios produced ambiguity sets. | The synthetic DUT still shares a model family with the learner; physical misspecification may be harder to detect. |
| H-018 Low-load paths may be indistinguishable | `synthetic-inconclusive` | No load-dependent timing experiment was run. | Requires calibrated physical load experiments. |
| H-019 IPv6-first methodology is feasible | `synthetic-supported` | All synthetic stimuli are IPv6-only; the rule and L* learners operate without IPv4. | IPv4 controls remain future work; physical IPv6 extension-header support is unknown. |
| H-020 Device behaviour is not silicon behaviour | `documented` | Unchanged; the synthetic DUT is not a silicon model. | The project must continue to separate device-level observations from silicon attribution. |

## Status discipline

- `synthetic-supported` means the synthetic experiment is consistent with the hypothesis. It does
  **not** mean the physical device behaves that way.
- `synthetic-inconclusive` means the synthetic programme did not test the hypothesis, or the test
  could not distinguish it.
- `documented` means a primary public source states the claim; it is not a synthetic result.

The registry's `notes` fields retain their original platform cautions. This page is the additional
synthetic-evidence record.
