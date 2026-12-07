# Phase V-B — V-A closure and physical campaign admission

## Purpose

This directory records the closure of Phase V-A, the corrected field-ownership
interpretation, the exact physical-verification protocol, the observation-window request and
execution record, the R0 result, the FOE diagnostic qualification, and the P1/P2/P3 campaign
designs.

It is **not** a new physical authorization. The single owner-authorized R0 execution is
recorded in [`r0-record.md`](r0-record.md); no further live router contact, traffic,
register/FOE/ACL write, parser-mode change, kernel replacement or module load is authorized
here.

## Deliverables

| Deliverable | Document |
|---|---|
| Focused PR #6 closure review and merge record | [`closure-review.md`](closure-review.md) |
| Corrected exact physical-verification protocol | [`../phase5a/physical-verification.md`](../phase5a/physical-verification.md) |
| Observation-window mechanism, request and execution record | [`observation-window.md`](observation-window.md) |
| Qualified FOE diagnostic and first hardware-state observation plan | [`foe-diagnostic.md`](foe-diagnostic.md) |
| R0 admitted manifest and executed record | [`r0-record.md`](r0-record.md), [`../phase5a/r0-manifest.md`](../phase5a/r0-manifest.md) |
| P1 native IPv6 hardware-lifecycle execution package | [`p1-native-ipv6-lifecycle.md`](p1-native-ipv6-lifecycle.md) |
| P2 IPv6 three-tuple specification | [`p2-ipv6-three-tuple.md`](p2-ipv6-three-tuple.md) |
| P3 flow-label discrimination specification | [`p3-flow-label-discrimination.md`](p3-flow-label-discrimination.md) |
| Hardware and recovery readiness | [`readiness.md`](readiness.md) |

## Current decision

| Item | State |
|---|---|
| PR #6 | merged as `3fbd416`; no further PR action |
| Corrected field ownership | hardware-owned keys inferred; exact values unobserved; the zero-value inference is withdrawn |
| Observation window | **granted and used:** `2026-12-07T21:55:00Z–22:25:00Z`; execution `21:56:58Z–21:57:06Z` |
| R0 | **executed**; admission `free`, all four commands `rc=0`; results in [`r0-record.md`](r0-record.md) |
| FOE diagnostic | **qualified offline:** no shipped device node or userspace caller; reconstructed tuples, no bounds check, no lock; R3 aggregate helper/node required |
| P1 | design only; first execution two flows; blocked on R3 helper/node, an isolated native IPv6 path, R1 traffic authorization, R2 if addressing changes, and the H7-P lock |
| P2 | design only; no P1 findings; not admitted |
| P3 | design only; deferred until P1 baseline; lab-only mode change required |
| New R1–R5 authorization | **none** |

## Safety boundary

R0 has been executed once within the owner-granted window. No new physical authorization is
granted; P1–P3 remain design-only. Do not rerun R0 or acquire the router-native lock without
a fresh owner grant. Do not clear locks, modify another project's state or treat a historical
release as clearance. Do not interfere with EVPN, VXLAN, SRv6, SADR or Legacyless.

## Traceability

[`../../spec/phase5b/traceability.md`](../../spec/phase5b/traceability.md) maps requirements
R-01–R-10 to these documents.
