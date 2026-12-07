# Phase IV-B.2 design — experimental admission and hardware readiness

**Status:** Offline design only.
**Base:** Phase IV-B.1 `1402dd2`.

## 1. Review model

The independent review is a fresh read-only subagent with no access to this conversation. It reads
the committed Phase IV-B.1 diff, the local pinned kernel trees and the tests. It returns findings by
severity. Findings are dispositions, not automatic fixes: blocking pre-authorisation errors are
corrected; model-only nits may be deferred with an explicit rationale.

The review is distinct from the earlier provider failure. It does not convert any offline model
result into a hardware claim.

## 2. Execution-target model

Two drivers must be kept separate:

- **Upstream DSA reference:** `mediatek,mt7621` → `mt753x_table[ID_MT7621]`, `regmap`,
  `priv->reg_mutex`, no ACL engine.
- **Actual EdgeOS-generation target:** vendor 4.14.54 swconfig `mt7530` probed through
  `mt7530_probe(dev, NULL, priv->mii_bus, 1)`, MDIO-indirect VTCR/VAWD access, **no VTCR lock**, no
  ACL/rate/trTCM programming. A config-gated raw switch-register ioctl exists but its shipping
  applicability and safety are unverified.

The experiment is blocked until the actual driver/version/key, table-access mechanism and
synchronization are established.

## 3. Counter and null-result discipline

The ACL counter has no established readout path. Counter-only action semantics are undemonstrated,
and zero `VAWD2` is not known to mean “disabled”. The primary observations are supported MIB counters
and independent capture; the ACL counter is secondary and blocked. A null result is inconclusive:
wrong encoding, offset, polarity, port enable, action, counter index or silicon inapplicability are
competing explanations.

## 4. Physical admission model

The production ER-X can become a specimen only under an owner maintenance window with physical
disconnection, independent console/power recovery, known-good firmware/recovery image, config
backup/hash, tested rollback, restoration verification and no concurrent EVPN/timing campaign. VLAN
isolation alone is insufficient. D2/H7-P remain external gates; this project does not clear them.

## 5. Campaign ranking

The ranking is risk-ascending and information-aware: R0 status inspection first, then R1 traffic-only
IPv6 offload characterization, then R2 offload configuration comparison, then R3 single-rule ACL,
then R4/R5 proactive FOE installation. The first executable campaign is the smallest one that
resolves a real blocker, not the easiest throughput measurement.

## 6. PR integration

The stack is #2 → #3 → #4 → #5 with merge commits only. Squash/rebase/force-push are excluded because
they would break signed history and provenance. Each merge is a separate owner-authorized step with a
fresh mergeability/CI check; a conflict stops the plan.

## 7. Safety

No physical action. No coordination-file modification. No lock acquisition. No email send. No
upstream patch. The FOE inquiry is an owner-reviewed draft only.
