# Phase IV-B.1 requirements — ACL evidence recovery and IPv6 hardware classification

**Status:** Supplementary offline increment to Phase IV-B. No live register/table access, no
classifier installation, no utility execution, no SRAM access and no router contact.
**Branch:** `phase4b/hardware-reclamation`, stacked on Phase IV-B `8bdbfec`.

## 1. Objective

The missing MT7530 ACL RFC has been recovered. Convert it, together with the historical switch
utility lineage, into a source-scoped ACL architecture, an IPv6 hardware-classification grammar, a
minimal offline entry model and a resource-expression analysis. Preserve the distinction between
source-defined fields, source-implemented behaviour, MT7621 applicability and physical verification.

The primary question is whether underutilised switch classification hardware can be reclaimed as a
useful native IPv6 processing substrate. A document that merely restates the RFC is not sufficient.

## 2. Functional requirements

| ID | Requirement |
|---|---|
| R-01 | Recover and pin DENG Qingfang's 2021-07-28 RFC, the follow-up discussion and the superseding v2 series. Record source identity, dates, archive URLs, SHA-256 hashes, patch blob indexes and provenance. Establish why the ACL approach was superseded. |
| R-02 | Recover the historical switch-utility lineage from the Ralink `switch_gsw.c` and the MediaTek `switch_fun.c`/`switch_753x.c` implementations. Trace ancestry, licensing, hardware identification and silicon-specific conditions. Test the evidence for multiple comparisons per rule, shared patterns, field masking, IPv6-relative offsets, range comparisons, ingress-port constraints, destination-port overrides, rate limiting, trTCM, priority, mirroring, counter groups and VLAN transformations. Do not assume every command works on every supported switch. Do not execute any utility. |
| R-03 | Reconstruct the candidate integrated-switch ACL architecture relating external MT7530, the MT7621 integrated switch, MT7531 and earlier Ralink blocks. Produce a register/table atlas and distinguish source-defined, source-implemented, device-tested-elsewhere, MT7621-specific, physically-verified and unknown capabilities. |
| R-04 | Establish the candidate IPv6 hardware grammar: source/destination prefix, next header, traffic class, flow label, word-aligned service/tenant identifiers and SRv6 SID-function classification. Produce a capability matrix across untagged, VLAN-tagged, double-tagged, extension-header, fragmented and encapsulated frames. |
| R-05 | Build a minimal offline ACL entry model and encoder/decoder for sufficiently established fields: pattern, mask, offset type, word offset, ingress-port bitmap, comparison mode, rule-to-pattern references, action and resource consumption. Unknown/reserved fields must remain explicit. No live register backend. |
| R-06 | Build a small, transparent resource-expression model for IPv6 policies under configurable pattern/rule/action capacities. Compare independent prefix comparisons, shared common-prefix patterns, word-aligned service identifiers and conditional hierarchical factoring. Include EtherType/protocol guard costs. Do not assume a /64 prefix necessarily costs exactly four patterns in the actual hardware; state the working model and its unresolved comparator-width/CMP_SEL assumption. Label every compiled policy source-supported, hypothetical, unsupported or unresolved. |
| R-07 | Produce an ACL/PPE composition matrix covering ACL-before-FDB, CPU-facing and SoC-facing paths, steering, VLAN/priority metadata, packet tags, PPE parser input, egress switch processing, mirroring of accelerated traffic and exception handling. Determine whether classification can select PPE-eligible packets, preserve service classes through PPE, differentiate PPE-forwarded packets, observe hardware-forwarded traffic, or steer IPv6 policy without per-packet CPU execution. Distinguish a physical packet path from a logical hardware destination; do not assume arbitrary internal recirculation. |
| R-08 | Investigate the MT7621 FOE boundary-reservation discrepancy: introducing commit, mailing-list submission, author discussion, subsequent modifications, exact entry stride, table-base alignment, DMA fetch granularity, physical layout, silicon errata, whether index 115 is genuinely unsafe and whether the list is incomplete. Enumerate crossing entries with a purely offline arithmetic test and prepare a concise maintainer question rather than asserting a bug. Do not access the suspected entry or submit an upstream patch. |
| R-09 | Prepare a narrow future physical IPv6 ACL experiment package covering driver ownership, shared-table locking, rule preservation, controls, independent observations, falsification criteria, recovery and interactions. Do not execute it. |
| R-10 | Reconcile the Phase IV-B ledger and source corpus with the recovered evidence. Preserve negative results and unresolved uncertainties; do not promote an RFC or utility field to a verified MT7621 capability. |
| R-11 | No register writes, table writes, module loads, SRAM accesses, firmware changes or indirect ACL table reads. No R1–R5 physical experiment is authorised. Do not contact the production router unless the established read-only authorisation and coexistence requirements are satisfied. Do not clear another project's recovery marker. No hardware purchases. Do not obtain or redistribute restricted manufacturer materials. |
| R-12 | Use signed commits and publication-safe artifacts. Update PR #5; do not merge any PR. |
| R-13 | Retain PSE SRAM as an exploratory lead only where new applicable source evidence exists. Do not spend disproportionate effort on packet-buffer SRAM before establishing its normal ownership and allocation; prioritise the ACL and FOE resources. |

## 3. Acceptance evidence

- Pinned RFC, discussion, supersession and utility sources with hashes and provenance.
- ACL register/table atlas and architecture assessment with claim-scoped evidence.
- IPv6 hardware grammar and frame-form capability matrix.
- Offline ACL model/codec with independent fixtures and reserved-bit preservation.
- Resource-constrained policy examples with quantified pattern sharing.
- ACL/PPE composition matrix.
- Offline FOE boundary arithmetic test and maintainer question.
- Narrow experiment package, ledger reconciliation, independent review, audit and regression.
- Full `pytest`, Ruff, data validation, manuscript and publication checks; no live action.

## 4. Non-goals

- Describing the RFC as merged upstream functionality or as proof of physical TCAM. The RFC
  demonstrates a proposed unconditional CPU-redirection rule; it does not demonstrate arbitrary
  IPv6 classification.
- Claiming arbitrary IPv6 classification, a verified comparator/table capacity or a verified MT7621
  ACL implementation from source evidence alone.
- Beginning another generic inference or benchmarking research programme.
- Executing the historical utility or any register/table access on the production router.
- Implementing a full P4 compiler or a hardware-programming backend.
- Submitting an upstream FOE patch without establishing the original hardware constraint and review.
