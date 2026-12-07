# Phase IV-B design — hardware resource reclamation

**Status:** Offline design only.
**Base:** Phase IV-A `de5d3bf`.

## 1. Evidence model

Every resource claim carries:

- evidence label (DOCUMENTED, SOURCE-DERIVED, BINARY-DERIVED, LIVE-OBSERVED, EXPERIMENTALLY-VERIFIED,
  INFERRED, HYPOTHESIZED, CONTRADICTED, UNKNOWN);
- confidence (low, medium-low, medium, medium-high, high);
- status (unknown, hypothesis, source_derived, applicability_assessed, experiment_designed, verified,
  rejected);
- source pins and explicit non-claims.

An RFC title, a U-Boot register macro or a downstream header is not a silicon capability.

## 2. Artifacts

| Artifact | Purpose |
|---|---|
| `research/hardware-reclamation/charter.md` | Campaign mission/scope/evidence rules |
| `research/hardware-reclamation/mt7530-acl.md` | ACL RFC/register/architecture analysis |
| `research/hardware-reclamation/foe-capacity.md` | Shared table/cache capacity and reclamation |
| `research/hardware-reclamation/pse-sram.md` | PSE SRAM/BootROM/U-Boot evidence |
| `research/hardware-reclamation/hardware-aware-ipv6-addressing.md` | Structured address/classifier method |
| `research/hardware-reclamation/ledger.yaml` | Resource reclamation ledger |
| `schemas/hardware-reclamation.schema.json` | Ledger schema |
| `tests/test_phase4b_data.py` | Ledger validation/reference tests |
| `docs/phase4b/review.md`, `audit.md`, `continuation.md` | Review, audit and handoff |

## 3. Reclamation model

```
resource
  → original function
  → physical implementation (confirmed / unknown)
  → current allocation/owner
  → configurability
  → potential IPv6-native reuse
  → evidence / non-claims
  → verification requirement
  → risk / fail-closed condition
```

A resource is only "reclaimable" if there is evidence that its current use can be reduced or
reassigned without breaking forwarding, and if the change can be verified on a recoverable platform.

## 4. MT7530 ACL model

**Phase IV-B.1 update:** the RFC and the utility lineage were recovered; see `spec/phase4b1/` and
`research/hardware-reclamation/acl-architecture.md`. The pre-recovery summary below is retained as
history; it is no longer the current evidence position.

The inspected mainline/downstream sources expose only `MT7530_VAWD1` ("vlan and acl write data") and
an ACL IRQ line. The unmerged RFC's 16-bit pattern/mask comparators, word offsets, IPv6-relative
offsets, rule combination and action tables are **not established** here. The design treats them as a
hypothesis and records the exact verification needed.

## 5. FOE capacity model

- One shared `ppe->foe_table`, one shared hash and one shared PPE cache.
- V1 entry size 80 B; vendor IPv4 body 64 B; table-size/entry-size selectors exist.
- 16K × 80 B = 1,310,720 B driver allocation; 4K × 64 B = 262,144 B vendor configuration.
- Upstream MT7621 boundary reservation: 7 entries per 128 (896 of 16K).
- No per-family quota or IPv6-only table mode in the inspected driver.
- The table is DMA-coherent external DRAM; PSE SRAM is a separate resource.

## 6. PSE SRAM model

U-Boot v2024.01 `mips_sram_init()` resets PSE RAM and enables PSE memory through
`FE_RST_GLO_REG` at `FE_BASE + 0x4`; `mt7621.h` defines `FE_SRAM_BASE1/2` and a boot SRAM base
register. The exact PSE SRAM size, ownership, addressability and reclamation safety are **UNKNOWN**.

## 7. Hardware-aware IPv6 addressing

A structured address plan uses fixed-width, word-aligned fields (function, tenant, instance,
service) so a comparator can classify without arbitrary prefix matching. The method is a hypothesis
until a classifier and its rule combination are verified.

## 8. Safety

No live action. Any future test requires the Phase III/IV-A gate: D2 recovery cleared, H7-P free,
fresh baseline, owner authorization, isolated topology, recoverable platform for R3, exact rollback.
