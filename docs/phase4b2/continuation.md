# Phase IV-B.2 continuation record

**Purpose:** Durable handoff for experimental admission and hardware readiness.

## 1. Position

- Branch: `phase4b/hardware-reclamation`
- Base: Phase IV-B.1 `1402dd2`
- Qualification commit: recorded in PR #5 after push; handoff record follows
- PR #5: open, unmerged, updated with Phase IV-B.2
- No physical action

## 2. Completed workstreams

| Workstream | Artifact |
|---|---|
| Independent review | `docs/phase4b2/review.md` |
| FOE maintainer inquiry | `docs/phase4b2/foe-inquiry.md` |
| Corrected ACL experiment | `experiments/hardware/proposed/acl-ipv6-classification.md` |
| Blockers / D2 / single device / equipment | `docs/phase4b2/readiness.md` |
| Campaign ranking | `docs/phase4b2/campaign-ranking.md` |
| PR integration | `docs/phase4b2/pr-integration.md` |
| Spec/audit/tests | `spec/phase4b2/`, `docs/phase4b2/audit.md`, `tests/test_phase4b2_data.py` |

## 3. Principal findings

1. **The actual target is the vendor 4.14.54 swconfig `mt7530` driver**, probed via
   `mt7530_probe(dev, NULL, priv->mii_bus, 1)` and MDIO-indirect VTCR/VAWD access. It has **no VTCR
   lock** and no ACL/rate/trTCM programming. Upstream DSA is a reference only.
2. **Counter-only is not harmless.** No ACL counter readout path is established; zero `VAWD2`
   semantics are unknown; a null result is inconclusive, not proof of absence.
3. **The FOE fallback is vendor-specific.** Current upstream writes the exact hash entry; the vendor
   two-way hash uses the odd second slot. Entry 115 is reachable there, absent from the upstream
   skip list, and no fixed base offset reproduces the list.
4. **D2 remains an external blocker.** Last observed `RECOVERY_REQUIRED` on 2026-12-04; no owner
   closure record found; H7-P fails closed; EVPN is active; no observation interval.
5. **Single-device high-risk work is blocked.** Temporary isolation needs a maintenance window,
   independent console, known-good image, config backup, tested rollback and restoration verification;
   none is confirmed. VLAN isolation alone is insufficient.
6. **Equipment is incomplete.** No confirmed Raspberry Pi/second host, capture tap or console/recovery
   path. The dev host has one virtio NIC and software timestamps only.
7. **Recommended order:** A (R0 status) first to resolve the actual driver/observability; B (R1
   traffic-only IPv6 offload) as the first behavioral campaign; D (R3 ACL) only after target access,
   counter readout and recovery readiness; E last.
8. **PR stack:** #2 → #3 → #4 → #5 with merge commits only; no squash/rebase/force-push; owner
   authorization required; no merge performed.

## 4. Next actions

1. Owner decides R0 authorization/observation interval and whether to pursue target-specific ACL
   access; if no safe access path exists, stop the ACL campaign.
2. D2 owner (`edgeos-vxlan`) must clear recovery and issue closure; H7-P must report free.
3. Confirm equipment/recovery items and, if authorized, run A then B.
4. Decide whether to send the FOE inquiry; do not send automatically.
5. Decide PR merge order; no merge without explicit owner authorization.

## 5. Checkpoint

- Full suite: 381 collected, 5 skipped, exit 0.
- Phase IV-B.2 targeted gate: 42 passed.
- Ruff/format/data/docs/manuscript checks clean.
- Signed commits; PR #5 updated, unmerged; no physical action.
