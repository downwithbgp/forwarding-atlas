# MT7621 inventory index

Phase III extends this index with the following offline artifacts:

- [`architecture-acceleration.md`](architecture-acceleration.md) — Phase III acceleration-subsystem
  model (FE, PPE/FOE, PSE, QDMA, switch, exception path, ownership).
- [`driver-lineages.md`](driver-lineages.md) — upstream/vendor/OpenWrt lineage map.
- [`edgeos-offload.md`](edgeos-offload.md) — vendor/EdgeOS-compatible offload implementation inventory.
- [`silicon-applicability.yaml`](silicon-applicability.yaml) — schema-validated generation matrix.
- [`registers.yaml`](registers.yaml) — register atlas with explicit base contexts and aliases.
- [`foe.md`](foe.md) — FOE entry, lifecycle and lookup atlas.
- [`ipv6-foe.md`](ipv6-foe.md) — Phase IV-A IPv6 3T/5T/6RD layout, parser, hash and lifecycle atlas.
- [`primitives.yaml`](primitives.yaml) — hardware primitive catalog.
- [`discrepancies.md`](discrepancies.md) — source/driver/documentation discrepancy analysis.
- [`../../../research/silicon-discovery/capability-ledger.yaml`](../../../research/silicon-discovery/capability-ledger.yaml)
  — ranked candidates and false leads.
- [`../../../research/silicon-discovery/continuation.md`](../../../research/silicon-discovery/continuation.md)
  — durable handoff and next actions.

The Phase I inventory remains in [`architecture.md`](architecture.md), [`diagram.md`](diagram.md),
[`sources.md`](sources.md) and [`open-questions.md`](open-questions.md). The Phase III files cite and
extend, rather than replace, that record.

No physical experiment has been executed on the specimen. The production EdgeRouter X has not been
contacted. See the Phase I safety boundary in
[`../../../docs/safety/physical-execution-gate.md`](../../../docs/safety/physical-execution-gate.md)
and the Phase III coexistence assessment in
[`../../../research/silicon-discovery/coexistence-assessment.md`](../../../research/silicon-discovery/coexistence-assessment.md).
