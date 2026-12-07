# Phase V-B — V-A closure and physical campaign admission

## Purpose

This directory records the closure of Phase V-A, the corrected field-ownership
interpretation, the exact physical-verification protocol, the current observation-window
blocker, the R0 admission record, and the P1/P2/P3 campaign designs.

It is **not** a new physical authorization. No live router contact, traffic, register/FOE/
ACL write, parser-mode change, kernel replacement or module load is authorized here.

## Deliverables

| Deliverable | Document |
|---|---|
| Focused PR #6 closure review and merge record | [`closure-review.md`](closure-review.md) |
| Corrected exact physical-verification protocol | [`../phase5a/physical-verification.md`](../phase5a/physical-verification.md) |
| Observation-window mechanism, request and current blocker | [`observation-window.md`](observation-window.md) |
| R0 admitted manifest and blocked execution record | [`r0-record.md`](r0-record.md), [`../phase5a/r0-manifest.md`](../phase5a/r0-manifest.md) |
| P1 native IPv6 hardware-lifecycle execution package | [`p1-native-ipv6-lifecycle.md`](p1-native-ipv6-lifecycle.md) |
| P2 IPv6 three-tuple specification | [`p2-ipv6-three-tuple.md`](p2-ipv6-three-tuple.md) |
| P3 flow-label discrimination specification | [`p3-flow-label-discrimination.md`](p3-flow-label-discrimination.md) |
| Hardware and recovery readiness | [`readiness.md`](readiness.md) |

## Current decision

| Item | State |
|---|---|
| PR #6 | closure review and merge after full qualification; merge commit only |
| Corrected field ownership | hardware-owned keys inferred; exact values unobserved; the zero-value inference is withdrawn |
| Observation window | **blocked: no owner grant and no sibling confirmations** |
| R0 | **not executed**; the manifest is ready and does not need a dedicated specimen, second host or recovery console |
| P1 | design only; requires G2/G3/G4, R1 traffic authorization, R2 if temporary addressing changes the configuration, and an isolated topology |
| P2 | design only; deferred until P1 baseline |
| P3 | design only; deferred until P1 baseline; lab-only mode change required |
| New R1–R5 authorization | **none** |

## Safety boundary

Only the conditionally authorized R0 (per the owner's current instruction) may execute, and
only after the owner records the bounded interval, the four admitted commands and the sibling
confirmations. A free lock or an absent marker is not that grant. Do not clear locks, modify
another project's state or treat a historical release as clearance. Do not interfere with
EVPN, VXLAN, SRv6, SADR or Legacyless.

## Traceability

[`../../spec/phase5b/traceability.md`](../../spec/phase5b/traceability.md) maps requirements
R-01–R-10 to these documents.
