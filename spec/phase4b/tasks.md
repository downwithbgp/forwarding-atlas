# Phase IV-B tasks

## P4B-T01 — Frame and ledger schema

- Create the Phase IV-B branch from Phase IV-A `de5d3bf`.
- Write the reclamation ledger schema, ledger and tests.
- Verification: schema/reference tests; signed commit.

## P4B-T02 — MT7530 ACL investigation

- Search the RFC/patchwork/lore/downstream sources for the July 2021 RFC.
- Record the exact register evidence (`MT7530_VAWD1`, ACL IRQ) and the unknown comparator/offset/
  action model.
- Verification: no TCAM claim; explicit unknowns.

## P4B-T03 — FOE capacity reclamation

- Quantify shared table/hash/cache resources and entry/table-size options.
- Distinguish external DMA memory from PSE SRAM.
- Verification: arithmetic/source pins; no measured-capacity claim.

## P4B-T04 — PSE SRAM

- Pin U-Boot v2024.01 `sram_init.S`, `mt7621.h`, `spl/launch.c`; search OpenOCD.
- Record size/ownership/addressability unknowns.
- Verification: no SRAM access or remapping.

## P4B-T05 — Hardware-aware IPv6 addressing

- Define a word-aligned address/service grammar and classifier mapping.
- Verification: offline examples; no hardware claim.

## P4B-T06 — Qualification and PR

- Full regression, lint/format, data validation, manuscript, publication audit.
- Signed commit, push, stacked PR, verify checks, no merge.
