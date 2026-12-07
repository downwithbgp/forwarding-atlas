# Phase IV-B.2 requirements — experimental admission and hardware readiness

**Status:** Offline readiness increment. No physical experiment, register/table access, module load,
configuration change or FOE write.
**Branch:** `phase4b/hardware-reclamation`, stacked on Phase IV-B.1 `1402dd2`.

## 1. Objective

Stop broad offline modelling and resolve the concrete blockers to physical IPv6 hardware discovery:
close the independent review, complete the FOE maintainer inquiry, correct the ACL experiment,
establish the actual execution target, assess single-device recovery, prepare the minimum equipment
list, rank the first physical campaigns and prepare the PR integration plan.

## 2. Requirements

| ID | Requirement |
|---|---|
| R-01 | Retry independent technical review in a fresh agent context. Review ACL encoding/byte order, mask polarity, pattern-selection semantics, silicon applicability, register/table ownership, sharing assumptions, counter-only action semantics, FOE arithmetic and experiment safety. Record findings and dispositions; distinguish offline model validation from hardware validation. |
| R-02 | Complete the FOE entry-115 inquiry: verify the introducing commit, current behavior, stride, alignment, applicability, reachability and subsequent changes; use MAINTAINERS and `scripts/get_maintainer.pl`; prepare a plain-text draft with recipients and explicit no-hardware-experiment disclosure. Do not send it or submit a patch. |
| R-03 | Correct the ACL experiment: separate upstream DSA reference from the actual EdgeOS vendor driver; establish target-specific synchronization/indirect access; do not treat counter-only as harmless; account for every guard/pattern; restate the null-result hypothesis; define scoped recovery; add interrupt/FDB/default-disposition hazards. |
| R-04 | Establish actual physical execution blockers, D2/H7-P/EVPN state, single-device isolation and recovery feasibility. Do not modify coordination records or acquire locks. |
| R-05 | Prepare an owner-facing minimum equipment checklist containing only genuinely unresolved items, using authorized local evidence only. |
| R-06 | Rank physical campaigns A–E by scientific question, information, intervention, footprint, recovery, blockers, additional IPv6 capability and authorization. Choose the smallest campaign that materially advances discovery; do not recommend throughput benchmarking. |
| R-07 | Assess PRs #2–#5 and prepare an orderly integration plan preserving signed history, negative findings and provenance. No merge without owner authorization. |
| R-08 | No physical action: no router contact, register/table/SRAM access, module load, configuration change, ACL install or FOE write. Preserve existing safety/coexistence restrictions. |

## 3. Acceptance evidence

- Independent review disposition with blocking/should-fix findings.
- FOE inquiry draft and recipient table; no send.
- Corrected ACL experiment with an explicit blocked readiness state.
- Execution blockers, D2/H7-P assessment, single-device feasibility and equipment checklist.
- Ranked campaigns and recommended owner decisions.
- PR integration plan.
- Fresh regression, data, documentation and publication checks; signed commit; PR #5 updated, not merged.

## 4. Non-goals

- Another generic research programme, compiler framework or statistical study.
- Treating the upstream DSA driver as the EdgeOS execution target.
- Treating no counter movement as proof the ACL block is absent.
- Claiming a hardware capability from the offline model.
- Sending the maintainer email or submitting a patch.
