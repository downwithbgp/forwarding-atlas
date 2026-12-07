# Phase IV-B requirements — hardware resource reclamation

**Status:** Supplementary offline campaign. No live register write, SRAM access, remapping, table
reallocation or configuration change.
**Branch:** `phase4b/hardware-reclamation`, stacked on Phase IV-A `de5d3bf`.

## 1. Objective

Determine whether hardware resources conventionally associated with legacy IPv4 networking can be
repurposed for native IPv6 classification, state and service steering, without compromising ordinary
forwarding. Produce a resource reclamation ledger that separates architectural hypotheses from
verified silicon capabilities.

## 2. Functional requirements

| ID | Requirement |
|---|---|
| R-01 | Investigate whether the MT7530 ACL block (lead: DENG Qingfang's July 2021 RFC on trapping standalone ports) has 16-bit pattern/mask comparators, configurable word offsets, IPv6-relative offsets, rule-combination semantics and action tables. The RFC was recovered in Phase IV-B.1 (`spec/phase4b1/`); the hardware-verification blocker remains. Do not assume a physical TCAM. |
| R-02 | Determine whether IPv4 and IPv6 FOE entries share lookup, table and cache resources; distinguish external DMA-accessible memory from on-chip SRAM. |
| R-03 | Investigate PSE SRAM: size, ownership, addressability, access mechanisms and allocation modes referenced by MT7621 U-Boot/OpenOCD/BootROM code. |
| R-04 | Assess reclamation strategies (IPv6-only table/state budgets, entry-size/table-size configuration, boundary-aware allocation, proactive-state budgets) without compromising forwarding. |
| R-05 | Investigate hardware-aware IPv6 addressing: using structured address fields to express complex service classifications with fixed-width comparators. |
| R-06 | Produce a resource reclamation ledger with original function, physical implementation, current allocation, configurability, potential IPv6 reuse, evidence, verification requirements and risk. |
| R-07 | Preserve unknowns; do not promote RFC claims, U-Boot register names or vendor downstream headers to MT7621 silicon facts. |
| R-08 | No live register writes, SRAM accesses, memory remapping, table reallocation or configuration changes; all work offline. |

## 3. Acceptance evidence

- MT7530 ACL memo with explicit RFC/register evidence and unknowns.
- FOE capacity memo with source-derived table/cache sharing and allocation arithmetic.
- PSE SRAM memo with U-Boot/OpenOCD/BootROM evidence and unknowns.
- Hardware-aware IPv6 addressing memo with a concrete field layout and verification plan.
- Schema-validated reclamation ledger and tests.
- Full regression, lint/format, data validation, manuscript and publication audit.
- Stacked PR, unmerged.

## 4. Non-goals

- Claiming an ACL/TCAM capability from an unretrieved RFC or a register name.
- Writing a live classifier, SRAM mapping or table reallocation.
- Replacing EdgeOS, the kernel/driver or firmware.
- Treating IPv4 entry removal as a safe production optimisation.
