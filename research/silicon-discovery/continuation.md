# Phase III continuation record

**Purpose:** Durable handoff for the MT7621 silicon-discovery programme. Update after every verified
checkpoint.

## 1. Position

- Repository: `forwarding-atlas`
- Branch: `phase3/mt7621-silicon-discovery`
- Base: accepted `main` `e137f25e14f0a322b32652960ba72b89420f58e9`
- Phase III checkpoint: the commit that adds this record (final Phase III qualification)
- Phase II-C: branch `phase2c/real-data-inference`, head `69386b431fe444bc7bb065b722eda7869962bb55`;
  PR #2 open and unmerged; closure review in `docs/phase2c/closure-review.md`
- Working tree: Phase III checkpoints committed; this continuation record is committed with the
  publication checkpoint
- No production ER-X contact, physical experiment, register/FOE write, module load, purchase or
  release is authorized or performed.

## 2. Completed workstreams

| Workstream | Artifact | Commit |
|---|---|---|
| Phase II-C closure | `docs/phase2c/closure-review.md` | `69386b4` (PR #2 branch) |
| Branch relationship | `docs/phase3/relationship.md` | `f5bf128` |
| Charter/taxonomy/coexistence/spec | `research/silicon-discovery/`, `spec/phase3/` | `94323d6` |
| Source corpus | `research/silicon-discovery/source-corpus.{md,yaml}` | `f55c034` |
| Driver lineage/applicability | `platforms/mediatek/mt7621/driver-lineages.md`, `silicon-applicability.yaml` | `72dabc7` |
| Architecture model | `platforms/mediatek/mt7621/architecture-acceleration.md` | `6798cbd` |
| Register atlas | `platforms/mediatek/mt7621/registers.yaml` | `0b57ba4` |
| FOE atlas | `platforms/mediatek/mt7621/foe.md` | `70b3960` |
| FOE codec | `tools/foe_codec.py`, tests | `94263b3` |
| Primitive catalog | `platforms/mediatek/mt7621/primitives.yaml` | `9371e9a` |
| Discrepancies/ledger | `platforms/mediatek/mt7621/discrepancies.md`, `capability-ledger.yaml` | `9010753` |
| Campaign assessments | `qos-feasibility.md`, `ipv6-proactive-feasibility.md`, `campaigns.md`, `integration-opportunities.md` | `145db2f` |
| Apparatus/safety/verification/campaign | `experiments/hardware/`, `hardware-execution-verification.md` | `5c74c8b` |

## 3. Principal findings

1. **The 2018 OpenWrt hardware-NAT commit targets MT7621 for IPv4 offload** (`NET_MEDIATEK_OFFLOAD`
   depends on `NET_MEDIATEK_MT7621`) **but gates hardware QoS on MT7623** (`NET_MEDIATEK_HW_QOS`
   depends on `NET_MEDIATEK_MT7623`). The vendor 4.14.54 Kconfig keeps the same QoS gate.
2. **The vendor 4.14.54 header is the 2018 header plus UBNT accounting additions with no removed
   lines.** The core FOE structures and register offsets are the same lineage. The vendor code adds
   `AC_BASE` accounting, `ag_map` and QTX/QDMA helpers.
3. **Upstream `mtk_ppe` is a separate 2021 implementation**, not the 2018 vendor code. Upstream
   MT7621/MT7623 use `offload_version 1`, V1 80-byte entries, a 16,384 driver constant and no
   `.has_accounting`.
4. **The local vendor path is IPv4-only**; it rejects `AF_INET6` and has no IPv6 entry layout, while
   its debugfs names and upstream V1 include IPv6 3T/5T/6RD and DS-Lite types. MT7621 IPv6 hardware
   support is unproven.
5. **Entry/table sizes conflict:** vendor 64 B/4K; upstream V1 80 B/16K constant; SDK lineage 8K
   default. The actual MT7621/EdgeOS values are `UNKNOWN`.
6. **The QoS helper has a source-level write defect:** `mtk_ppe_scheduler` computes a masked `reg`
   but writes `val`, potentially clobbering the other scheduler half.
7. **Boundary reservation:** upstream reserves entries 12/25/38/51/76/89/102 per 128-entry block on
   MT7621; the vendor source does not show the same list.
8. **No EdgeOS 3.0.1 firmware/binary was available locally.** EdgeOS exposure is unknown; no
   binary-derived claim is made.

## 4. Candidate capabilities

| ID | Candidate | Rank | Status |
|---|---|---|---|
| C-001 | Proactive IPv6 3T/5T FOE state | 1 | applicability assessed; unproven |
| C-002 | Per-flow hardware queue selection/QoS | 2 | applicability assessed; MT7623-gated |
| C-003 | Per-flow/group hardware accounting | 3 | evidence collected; AC_BASE ownership unclear |
| C-004 | Static/prebind persistent state | 4 | applicability assessed; lifecycle unknown |
| C-005 | FOE destination/policy steering | 5 | mechanism hypothesized |
| C-006 | Exception/sampling observability | 6 | evidence collected |
| C-007 | Per-flow DSCP remarking | 7 | evidence collected |
| C-008 | Boundary-aware allocator | 8 | mechanism hypothesized |
| C-009 | Cache-aware allocation | 9 | evidence collected |
| C-010 | Tunnel transformation reuse | 10 | applicability assessed; narrow |
| C-011 | Switch/PPE composition | 11 | lead discovered |
| C-012 | Exact-match policy ACL | 12 | evidence collected |

The ledger is [`capability-ledger.yaml`](capability-ledger.yaml). Rejected leads F-001–F-008 are
preserved there.

## 5. Live observations and coexistence

- **Live observations: none.** No SSH connection, command, packet or register read was sent to the
  ER-X.
- The local H7 record shows an external D2 `RECOVERY_REQUIRED` state and a fail-closed
  physical-mutation lock. The state was last observed 2026-12-04; it is not assumed current, but it
  cannot be cleared by this project.
- No competing lock was created and no other project's files were modified.
- Live reconnaissance is **deferred**; see [`coexistence-assessment.md`](coexistence-assessment.md).

## 6. Outstanding questions

1. Does MT7621 implement IPv6 3T/5T/6RD and DS-Lite/6RD, or is upstream V1 IPv6 for another SoC?
2. Is the MT7623 QoS gate a silicon limit, a missing port, a different queueing architecture, a
   defect, or policy?
3. What is the actual MT7621/EdgeOS FOE table size and entry size?
4. What are the real hash function, associativity and collision behavior?
5. What is `AC_BASE` — PPE MIB, board/CPLD agent, or something else?
6. Which boundary entries are reserved by the hardware, and why?
7. Can a valid unidirectional/persistent entry be installed before traffic, and how is it invalidated?
8. What EdgeOS 3.0.1 offload path is enabled, and through which interface?
9. Which counters/exception reasons are available without unsupported instrumentation?
10. Can queue selection coexist with IPv6 offload on MT7621?

## 7. Next executable actions

Offline (no live gate):

1. Pin the MT7623 QoS source and compare QDMA/QTX registers with MT7621.
2. Trace the SDK/`mt7623-hnat` lineage and the `AC_BASE` register context.
3. Extend the FOE codec with IPv6 V1 layouts and the boundary-slot model.
4. Extend the capability-validator vocabulary and add a policy round-trip.
5. Record the independent review and publication audit (this checkpoint).

Live (only after the coexistence resume gate):

1. R0 identity/firmware/offload inventory under a <1 minute command manifest.
2. R1 path-discrimination campaign in [`../../experiments/hardware/proposed/next-campaign.md`](../../experiments/hardware/proposed/next-campaign.md).
3. R2/R3 only with separate authorization and a recoverable device.

## 8. Checkpoint

- All Phase III commits are signed (`G`).
- Source corpus, atlas, codec, primitive, ledger and design tests pass.
- Phase II-C remains open and unmerged.
- No merge, tag or release is created.
