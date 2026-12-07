# Phase IV-B.1 review — findings and disposition

**Date:** 2026-12-07
**Scope:** `spec/phase4b1/`, ACL source recovery, utility lineage, architecture/atlas, IPv6 grammar,
offline codec/policy model, FOE boundary arithmetic, experiment package, ledger/source
reconciliation.

## 1. Review method and limitation

The independent review capability was invoked twice. Both attempts failed at the host boundary with
`Post "https://api.deepseek.com/chat/completions": net/http: TLS handshake timeout`; no subagent
transcript or findings were produced. A direct planning/implementation review was performed against
the mission and the pinned sources. **This is not an independent subagent review**, and the residual
limitation is recorded rather than hidden.

## 2. Blocking findings and disposition

| Finding | Disposition |
|---|---|
| The spec stated a /64 "costs four patterns" without qualifying the working model. | **Fixed.** Requirements R-06 and design §5 state the one-16-bit-word-per-pattern assumption and the unresolved comparator width/`CMP_SEL`; the policy memo labels the cost a model, not a hardware fact. |
| The spec omitted the full ACL/PPE question set and the FOE investigation bullets. | **Fixed.** R-07/R-08 and design §7/§8 now cover the CPU/SoC paths, metadata, parser input, egress, mirroring, exception handling, stride/alignment/DMA/errata and the maintainer question. |
| The spec omitted the PSE SRAM disposition, restricted-material, hardware-purchase and recovery-marker constraints. | **Fixed.** R-11/R-13 and the non-goals now preserve them; PSE SRAM remains exploratory. |
| The MT7621 applicability claim needed an exact binding, not a generic "mainline binds it". | **Fixed.** Design §4 cites `drivers/net/dsa/mt7530-mdio.c` (`mediatek,mt7621` → `ID_MT7621`); the architecture memo keeps it source-scoped. |
| The VTCR decoder could raise on a VLAN/unknown function instead of preserving it. | **Fixed.** `AclVtcrCommand.function` accepts 0-15; `acl_function` returns `None` for unknown functions; the round-trip test covers function 6. |
| The action decoder could raise on reserved `ACL_PORT_FW` values 1-3. | **Fixed.** `AclPortForward` names the reserved values; decode is total. |
| The 64-bit pattern-selection limit was implicit and could make a "fits" result misleading. | **Fixed.** `CompiledPolicy.encodable` and `fits` report it; tests cover 13 independent tenants and the MT7531 16-tenant case. |
| Utility licensing was not pinned. | **Fixed.** MediaTek `switch_fun.c` is SPDX `GPL-2.0-only`; the Ralink file has no SPDX header but its repository is GPL-2.0; both are recorded in the source corpus and cited, not copied. |
| The FOE discrepancy could be read as a bug assertion. | **Fixed.** The memo states the arithmetic, the no-fixed-offset result and a maintainer question; it does not assert a bug and does not propose a patch. |

## 3. Should-fix findings and disposition

| Finding | Disposition |
|---|---|
| The RFC's demonstrated unconditional CPU trap could be confused with arbitrary IPv6 classification. | **Fixed.** Requirements non-goals, RFC memo §3.4 and ledger HR-001 say it explicitly. |
| The architecture memo could imply a physical TCAM. | **Fixed.** Every entry says "UNKNOWN; not assumed TCAM"; the capability matrix has no TCAM yes/no. |
| The source list could be mistaken for a verified MT7621 capacity. | **Fixed.** The capacity table labels 64/32/32 as a provisional MT7530-class utility figure and 256/128/128 as MT7531-class; MT7621 is UNKNOWN. |
| The next-header guard could be mistaken for extension-header traversal. | **Fixed.** IPv6 grammar §3 says it matches the immediate field; extension-header traversal is unresolved. |
| The experiment package could be read as authorised. | **Fixed.** The header says "Proposal only. Not authorised, not scheduled, not executed." and the gate repeats it. |
| The README/Phase IV-B docs still said the RFC was unretrieved. | **Fixed.** README, `spec/phase4b/requirements.md`, `spec/phase4b/design.md`, `docs/phase4b/continuation.md` and `research/hardware-reclamation/mt7530-acl.md` now point to the Phase IV-B.1 recovery; historical text is explicitly marked. |

## 4. Residual unknowns

- MT7621 ACL pattern/mask/action capacities and physical implementation.
- Comparator width, `CMP_SEL`, offset base, byte order and VLAN/extension-header normalization.
- Rule precedence, simultaneous matching, action combination and default behavior.
- Counter/meter ownership and readout.
- ACL/PPE metadata preservation and accelerated-traffic observation.
- Whether the FOE skip list's omission of entry 115 is intentional.

## 5. Verification

- 42 new unit/property tests for the codec, policy model and FOE arithmetic; plus the Phase IV-B.1
  data/artifact tests.
- Full regression, Ruff, format, data validation, documentation links, manuscript and publication
  checks are recorded in `audit.md`.
- No live action.
