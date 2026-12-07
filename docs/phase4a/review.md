# Phase IV-A independent review — findings and disposition

**Date:** 2026-12-07
**Scope:** Phase IV-A commits after Phase III `664cc39`: planning/closure, evidence, IPv6 FOE
atlas/applicability, campaign analyses/ledger, offline codec/intent prototype, R1/R3 and coexistence.
**Reviewer:** independent review subagent (isolated; read the branch diff and artifacts). The reviewer
did not execute the test suite; the maintainer ran it separately.

## 1. Verdict

The review found **three blocking self-contradictions** and several should-fix issues. All were fixed
before qualification. The reviewer also confirmed the core byte maps, offsets, endianness, no-write
backend and R3 safety constraints.

## 2. Blocking findings and disposition

| Finding | Disposition |
|---|---|
| `evidence.md` and closure CC-02b said `mt7621_data` selects `offload_version 1`, contradicting the IPv6 atlas/applicability (`2` in v5.19/v6.1, `1` in v6.12+). | **Fixed.** Both now say the V1 80-byte entry path is selected and `offload_version` varies by release and is not the entry size. |
| `ppe-ipv6-3t-5t` was tagged `claim_scope: silicon` with source-only evidence, violating S1=UNKNOWN. | **Fixed.** Scope is `upstream-generic`; evidence label `SOURCE-DERIVED`; unresolved list states S1 remains UNKNOWN. |
| The authoritative deliverable map pointed at a non-existent `research/ipv6-native/applicability.yaml`. | **Fixed.** Design and traceability now point at `platforms/mediatek/mt7621/silicon-applicability.yaml`. `review.md`/`audit.md` are created by this qualification. |

## 3. Should-fix findings and disposition

| Finding | Disposition |
|---|---|
| `test_v1_ipv6_ib2_fields_are_kept` used the IPv4 `mtk-v1-80` format for an IPv6 packet type, contradicting the new atlas. | **Fixed.** Retargeted to `mtk-v1-80-ipv6-3t` with `body_supported=True`. |
| R-18 reserved-field misuse was unimplemented. | **Fixed.** `Field.reserved` marks `_rsv0.._rsv2`, vendor/V1 reserved words and 6RD padding; `encode()` rejects changing them; test added. |
| No independent IPv6 address-word fixture. | **Fixed.** The 5T test now pins bytes 4–7, 16–19, 20–23 and 32–35. |
| `ipv6_intent.py` accepted IPv4-mapped/compatible addresses and booleans as integers. | **Fixed.** IPv4-mapped/compatible forms are rejected; integer fields use `type(value) is int`; tests added. |
| R1 called itself "traffic only" but required physical cabling/port assignment. | **Fixed.** Tier now says traffic + physical cabling/port assignment; no router configuration change. |
| R1 lacked an offload-enabled baseline precondition. | **Fixed.** Added; an offload-off/unavailable result is inconclusive, not falsifying. |
| Design promised a static-entry invalidation owner the tool did not emit. | **Fixed.** Design now requires mandatory invalidation events, matching the report. |
| Claim-scope test only checked the enum. | **Fixed.** Any IPv6 feature claiming `silicon` must now carry experimental/live evidence. |
| Duplicate `## 7. Experiment design` heading. | **Fixed.** |
| MAC endianness wording differed between design and atlas. | **Fixed.** Both describe the big-endian field value inserted into the little-endian field. |
| The atlas did not say the `<<= 1` hash is MT7621's `hash_offset = 2`. | **Fixed.** Added the v5.19/later-release note. |
| The intent tool validated but dropped `claim_scope`; timestamp emitted as 0 without a note. | **Fixed.** Scope is echoed in `evidence_scope`; `timestamp_refresh_required` is explicit. |

## 4. What the review confirmed

- IPv6 address words are MS-word-first, stored as little-endian u32 fields; the byte map closes at
  80 bytes with IB2 at 56 and L2 at 60.
- IB1/IB2 bit positions and `FLOW_CFG` bits 8/9/10/20 match the register atlas.
- 3T protocol@36 and 5T dest@36/src@38 are consistent across atlas, codec and tests.
- Neither tool has a write path; the intent tool only reads JSON and prints a report.
- R3 refuses the shared production ER-X, `/dev/mem`, ad-hoc `devmem`, global flush and module loads,
  and requires entry-layout/table-ownership identity first.

## 5. Residual unknowns

The review cannot change the evidence limits: MT7621 silicon execution (S1), EdgeOS 3.0.1 exposure
(S5) and owner-device behavior (S6) remain UNKNOWN. No firmware artifact was obtained, no live
contact was made, and no R1/R3 step was executed.

## 6. Verification after disposition

- Targeted gate: 64 tests passed; Ruff and format clean.
- Full regression: 321 tests collected, 5 skipped, exit 0.
- Data validation: 36 artifacts; manuscript build successful; publication grep clean.
