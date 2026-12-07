# Phase IV-A traceability — owner charter to artifacts

**Purpose:** Map the 25 sections of the owner charter of 2026-12-07 to requirements, tasks and the
artifacts that discharge them. Paths are relative to the repository root.

| Charter § | Subject | Requirements | Tasks | Artifact(s) |
|---:|---|---|---|---|
| 1 | Owner scope: native IPv6 only; IPv4 out of scope | R-01, R-21 | T01, T13 | `research/ipv6-native/charter.md` |
| 2 | Existing state, branch/PR verification, closure corrections | R-02, R-03 | T01, T02 | `docs/phase4a/closure-and-dependencies.md` |
| 3 | Authorization, concurrent research, D2/H7-P blockers | N-09, N-10 | T19 | `research/ipv6-native/coexistence.md` |
| 4 | Correct the IPv6 evidence assessment | R-04 | T02, T03 | `research/ipv6-native/evidence.md` |
| 5 | Native IPv6 hardware architecture | R-05, R-06 | T04 | `platforms/mediatek/mt7621/ipv6-foe.md` |
| 6 | Campaign A — reconstruct implementation | R-07 | T05 | `research/ipv6-native/implementation-map.md` |
| 7 | Campaign B — 3-tuple vs 5-tuple | R-08 | T06 | `research/ipv6-native/three-tuple-vs-five-tuple.md` |
| 8 | Campaign C — proactive state | R-09 | T08 | `research/ipv6-native/proactive-state.md` |
| 9 | Campaign D — extension headers | R-10, R-23 | T07 | `research/ipv6-native/extension-headers.md` |
| 10 | Campaign E — hardware-assisted SRv6 | R-11 | T09 | `research/ipv6-native/srv6.md` |
| 11 | Campaign F — IPv6 EVPN/VXLAN | R-12 | T10 | `research/ipv6-native/evpn-vxlan.md` |
| 12 | Campaign G — policy/service steering | R-13 | T11 | `research/ipv6-native/sadr.md` |
| 13 | Campaign H — native IPv6 observability | R-14 | T12 | `research/ipv6-native/observability-multicast-qos.md` |
| 14 | Campaign I — IPv6 multicast | R-15 | T12 | `research/ipv6-native/observability-multicast-qos.md` |
| 15 | Campaign J — IPv6 service differentiation | R-16 | T12 | `research/ipv6-native/observability-multicast-qos.md` |
| 16 | Hardware capability composition | R-17 | T13 | `research/ipv6-native/composition.md` |
| 17 | Offline implementation deliverable | R-18, R-19, N-03, N-04, N-05 | T14, T15 | `tools/foe_codec.py`, `tools/ipv6_intent.py` |
| 18 | Reconcile FOE entry-layout uncertainty | R-06 | T04 | `platforms/mediatek/mt7621/ipv6-foe.md` |
| 19 | EdgeOS 3.0.1 firmware identification | R-04 | T03 | `research/ipv6-native/evidence.md` |
| 20 | Revised first physical experiment (R1) | R-20 | T17 | `experiments/hardware/proposed/ipv6-r1.md` |
| 21 | R3 proactive IPv6 proposal | R-20 | T18 | `experiments/hardware/proposed/ipv6-r3.md` |
| 22 | Research success criteria | R-04, R-21 | T16, T20 | `research/ipv6-native/ledger.yaml` |
| 23 | Execution priorities | R-21 | all tasks, in order | `spec/phase4a/tasks.md` |
| 24 | Deliverables 1–20 | R-01..R-22 | all tasks | this table and `docs/phase4a/audit.md` |
| 25 | Completion report questions | R-21, R-22 | T20 | final PR report and `docs/phase4a/audit.md` |

## Deliverable cross-check

| Owner deliverable | Artifact |
|---:|---|
| 1 Revised charter | `research/ipv6-native/charter.md` |
| 2 Closure and PR dependency | `docs/phase4a/closure-and-dependencies.md` |
| 3 Reconciled evidence | `research/ipv6-native/evidence.md` |
| 4 Silicon applicability | `platforms/mediatek/mt7621/silicon-applicability.yaml` |
| 5 Source-pinned implementation map | `research/ipv6-native/implementation-map.md` |
| 6 IPv6 FOE format/lifecycle | `platforms/mediatek/mt7621/ipv6-foe.md` |
| 7 3T vs 5T | `research/ipv6-native/three-tuple-vs-five-tuple.md` |
| 8 Parser/extension-header matrix | `research/ipv6-native/extension-headers.md` |
| 9 Proactive feasibility | `research/ipv6-native/proactive-state.md` |
| 10 Offline prototype | `tools/foe_codec.py`, `tools/ipv6_intent.py` |
| 11 Modern protocol matrix | `research/ipv6-native/composition.md` |
| 12 Integration memos | `research/ipv6-native/srv6.md`, `evpn-vxlan.md`, `sadr.md` |
| 13 Accounting/multicast/QoS | `research/ipv6-native/observability-multicast-qos.md` |
| 14 Ranked ledger | `research/ipv6-native/ledger.yaml` |
| 15 R1 proposal | `experiments/hardware/proposed/ipv6-r1.md` |
| 16 R3 proposal | `experiments/hardware/proposed/ipv6-r3.md` |
| 17 Coexistence/recovery | `research/ipv6-native/coexistence.md` |
| 18 Independent review | `docs/phase4a/review.md` |
| 19 Regression/provenance audit | `docs/phase4a/audit.md` |
| 20 Public PR | GitHub PR, unmerged |
