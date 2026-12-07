# Forwarding Atlas Phase IV-B — hardware resource reclamation charter

**Status:** Offline supplementary campaign. No live register write, SRAM access, remapping, table
reallocation or configuration change.

## 1. Mission

Determine whether hardware resources conventionally associated with legacy IPv4 networking can be
repurposed for native IPv6 classification, state and service steering. Prioritise functionality
executed entirely in networking hardware; preserve ordinary forwarding and safety.

## 2. Leads

1. **MT7530 ACL engine** — whether the block has pattern/mask comparators, configurable word
   offsets, IPv6-relative offsets, rule-combination semantics and action tables. Lead: DENG
   Qingfang's July 2021 RFC on trapping standalone ports; the RFC text was not retrieved, so these
   are unknowns, not asserted features. Do not assume a physical TCAM.
2. **FOE capacity** — whether IPv4 and IPv6 entries share lookup/table/cache resources; entry/table
   size configurability; IPv6-only or alternative allocation modes; external DMA memory vs on-chip
   storage.
3. **PSE SRAM** — MT7621 U-Boot/OpenOCD/BootROM references; size, ownership, addressability, access
   mechanisms and allocation modes; reclaimability without compromising forwarding.
4. **Hardware-aware IPv6 addressing** — using structured address fields to express service
   classifications with fixed-width comparators.

## 3. Evidence rules

- RFC titles, U-Boot macros and downstream headers are not silicon capabilities.
- Every resource records original function, physical implementation, current allocation,
  configurability, potential IPv6 reuse, evidence, verification requirements and risk.
- Unknowns are preserved; a hypothesis is labelled HYPOTHESIZED.
- No TCAM assumption, no undocumented register access and no memory remapping.

## 4. Safety

All Phase III/IV-A restrictions remain. No live action, no router contact, no SRAM access, no table
reallocation. Any future experiment needs the D2/H7-P gate, owner authorization, an isolated topology
and a recoverable platform where applicable.

## 5. Deliverable

`research/hardware-reclamation/ledger.yaml` plus the four research memos and the qualification
records. Success is measured by additional hardware-executed IPv6 functionality, not by a larger
document.
