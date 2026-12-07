# Phase IV-B independent review — findings and disposition

**Date:** 2026-12-07
**Scope:** Hardware Resource Reclamation campaign (spec/phase4b, research/hardware-reclamation, schema,
ledger, tests, U-Boot corpus addition).

## 1. Verdict

The review found four blocking issues and several should-fix issues. All were fixed before
qualification. The review confirmed the MT7530 memo's evidentiary discipline, the PSE SRAM
non-claims, the shared-FOE-resource argument and the ledger schema shape.

## 2. Blocking findings and disposition

| Finding | Disposition |
|---|---|
| The boundary-reservation arithmetic used 7/128 (896) while 80-byte entries suggest entry 115 also crosses 9,216 (8/128 = 1,024). | **Fixed.** Memo, ledger and design now state 896–1,024 reserved and 15,360–15,488 usable, explicitly unresolved; the source list is quoted and the arithmetic discrepancy is preserved. |
| The charter/requirements attributed a comparator/offset/action model to an unretrieved RFC. | **Fixed.** The RFC is now a lead on trapping standalone ports; comparator width/offsets/actions are UNKNOWN, not asserted. |
| The hardware-aware IPv6 field table, example and rule values disagreed. | **Fixed.** The example is now `/64 prefix: 2001:0db8:1000:0100`, service 0x0200, tenant 0x0300, instance 0x0400, reserved 0x0500; rules match 0x0200/0x0300. |
| Future steps were assigned to R0/R1 even though R0 forbids register/FOE reads and R1 is traffic-only. | **Fixed.** Read-only inventory/mapping is a separately authorized gate; classifier/action installation is R3/R4, not R1. |

## 3. Should-fix findings and disposition

| Finding | Disposition |
|---|---|
| HR-005 called PSE SRAM "on-chip SRAM" despite unknown physical implementation. | **Fixed.** Now "UNKNOWN; U-Boot resets/enables a PSE RAM block; on-chip SRAM is an inference." |
| HR-003 stated upstream defaults as the device's current allocation. | **Fixed.** Marked source-derived upstream; actual EdgeOS config UNKNOWN. |
| HR-007 cited Linux sources for an addressing hypothesis. | **Fixed.** Sources reduced to the MT7530 context; evidence explicitly says the grammar is a hypothesis and no source establishes classifier support. |
| Schema lacked an experiment-risk tier. | **Fixed.** `experiment_risk` R0–R5 is required; all resources populated. |
| HR-001/HR-002 duplicated the Phase III `switch-qos-acl-mirror`/P-11 record without links. | **Fixed.** Evidence now cross-references the Phase III record and open question. |
| Traceability/design omitted `docs/phase4b/`. | **Fixed.** Artifact tables now include review/audit/continuation. |
| README had no Phase IV-B entry. | **Fixed.** Phase IV-B status bullet added. |
| PSE SRAM DMA route was asserted from a macro name. | **Fixed.** Now "a DMA route register exists; who configures it, and whether it concerns PSE SRAM, is unknown." |

## 4. Residual unknowns

- MT7530 ACL RFC/comparator/offset/action model: not retrieved/established.
- MT7530 physical implementation: unknown; no TCAM assumption.
- PSE SRAM size/ownership/addressability/reclaimability: unknown.
- Actual EdgeOS table/entry configuration: unknown.
- No live register/SRAM/classifier/table experiment was performed.

## 5. Verification

- Phase IV-B targeted gate: 49 tests passed; Ruff/format clean.
- Full regression and publication checks recorded in `audit.md`.
