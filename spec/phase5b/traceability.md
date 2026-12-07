# Phase V-B traceability

| Requirement | Design workstream | Tasks | Deliverable |
|---|---|---|---|
| R-01 closure and corrected record | A | T01, T10 | `docs/phase5b/closure-review.md`, PR #6 |
| R-02 exact physical protocol | B | T02 | `docs/phase5a/physical-verification.md` |
| R-03 observation window | C | T03 | `docs/phase5b/observation-window.md` |
| R-04 R0 reconnaissance | D | T04 | `docs/phase5a/r0-manifest.md`, `docs/phase5b/r0-record.md` |
| R-05 P1 design | E | T05 | `docs/phase5b/p1-native-ipv6-lifecycle.md` |
| R-06 P2 design | E | T06 | `docs/phase5b/p2-ipv6-three-tuple.md` |
| R-07 P3 design | E | T07 | `docs/phase5b/p3-flow-label-discrimination.md` |
| R-08 readiness | F | T08 | `docs/phase5b/readiness.md` |
| R-09 safety boundary | all | T01–T10 | `docs/phase5b/README.md` and each deliverable |
| R-10 stop/report | all | T10 | final report; `docs/phase5b/README.md` |

## Status

All requirements are addressed. R0 executed once on 2026-12-07 inside the owner-granted
window; P1–P3 remain design-only and unauthorized.

## Post-R0 extension (2026-12-07)

| Item | Evidence | Status |
|---|---|---|
| FOE get-all diagnostic qualification | `docs/phase5b/foe-diagnostic.md` | complete offline; no shipped device node or userspace caller |
| First hardware-state observation | `docs/phase5b/foe-diagnostic.md` | design only; requires R3 aggregate helper/node |
| P1 first execution (two flows) | `docs/phase5b/p1-native-ipv6-lifecycle.md` | design only; blocked on R3 helper/node and isolated topology |
| P2 preparation | `docs/phase5b/p2-ipv6-three-tuple.md` | no P1 findings; not admitted |
