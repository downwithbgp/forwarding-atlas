# Proposed experiment — native IPv6 ACL classification

**Status:** Proposal only. **Not authorised, not scheduled, not executed.** No register, table,
module, SRAM or router access is granted by this document.
**Phase:** IV-B.1.
**Scope:** The first narrow verification of whether the recovered MT7530-class ACL model can
classify IPv6 fixed-header words on the owner's platform. It is a capability test, not a production
classifier rollout.

## 1. Objective

Distinguish, with independent observations:

1. no matching rule;
2. a matching single-word IPv6 rule;
3. a matching multi-word IPv6 rule;
4. a partially matching rule;
5. an irrelevant header-field variation;
6. an ingress-port mismatch;
7. an expected counter action versus unexpected forwarding.

The preferred action is a dedicated hardware counter. A port override or drop action is a separate,
explicitly authorised experiment and is out of scope here.

## 2. Hypotheses

| ID | Hypothesis | Falsified if |
|---|---|---|
| H0 | The ACL block is absent or unreachable on the test platform | No counter movement under any positive control |
| H1 | A pattern entry compares the selected 16-bit word at offset type 6 | A matching word does not count, or a non-matching word counts |
| H2 | The mask entry ANDs the selected pattern entries | A multi-word rule counts when only one word matches |
| H3 | The ingress-port bitmap constrains the match | A packet on a port outside the bitmap counts |
| H4 | The counter action increments without changing forwarding | The counter moves but forwarding changes, or vice versa |

## 3. Non-goals

- No drop, port redirect, mirror or priority action in the first experiment.
- No ACL/PPE composition test.
- No production router, production VLAN or production FDB manipulation.
- No table-wide clear, no indirect ACL read without authorisation, no firmware/module replacement.
- No claim about comparator width, TCAM structure or MT7621 capacity beyond the tested entries.

## 4. Preconditions and authorisation gate

The experiment may run only when all of the following hold:

- D2 recovery is cleared and H7-P is free according to the local coordination records.
- The owner has authorised the specific test, platform and time window.
- The platform is recoverable (serial console, known-good firmware, rollback image) and is **not**
  the production ER-X.
- A fresh baseline has been captured: forwarding, VLAN, FDB, PPE/FOE and interface counters.
- The test topology is isolated; no production traffic depends on the test ports.
- The exact driver version and table ownership are recorded.
- The experiment is classified at the required risk tier (R3/R4 as applicable) and the coexistence
  requirements are satisfied.

## 5. Driver ownership and locking

- The MT7621 integrated switch is driven by the `mt7530` DSA driver. The relevant state is
  `priv->reg_mutex`, the `regmap` and the shared `MT7530_VTCR`/`VAWD1`/`VAWD2` registers.
- `mt7530_vlan_cmd()` writes `VTCR_BUSY | function | index` and polls the busy bit. The VTCR is also
  used for VLAN table accesses. Any ACL table operation must be serialised with VLAN operations
  under the same lock, or the test must run with VLAN/FDB configuration quiesced.
- There is no mainline ACL rule engine. A test harness must be a controlled, removable module or a
  debugfs interface, not a replacement of the production driver.
- Reserve **one** pattern index, **one** mask index and **one** action index, plus **one** counter
  index. Verify the indices are unused before writing. Do not clear the table.
- Any read of an ACL entry is a write-risk operation because it uses the shared command/selector
  register. Do not describe an indirect read as passive.

## 6. State footprint

| Object | Footprint |
|---|---|
| Pattern table | one enabled pattern entry per tested word; at most four for a /64 |
| Mask table | one mask entry selecting the tested patterns |
| Action table | one action entry, counter-only, interrupt disabled if the field semantics allow |
| Counter | one dedicated index; record the readout path |
| Per-port enable | only the test ingress port(s); restore the original PCR bit afterwards |
| VLAN/FDB/PPE | unchanged; no FOE entry, no VLAN table rewrite, no FDB flush |

## 7. Controls and observations

### 7.1 Test matrix

| Test | Rule | Expected counter | Expected forwarding |
|---|---|---|---|
| T0 | no rule | unchanged | baseline |
| T1 | one IPv6 source-word pattern + EtherType guard | increments for matching source word | unchanged |
| T2 | four-word /64 source prefix + guard | increments only when all four words match | unchanged |
| T3 | /56 prefix with a partial boundary mask | increments for the prefix; boundary host bits ignored as masked | unchanged |
| T4 | T1 rule, change a non-matched header field | increments | unchanged |
| T5 | T1 rule with ingress bitmap excluding the test port | unchanged | unchanged |
| T6 | T1 rule, send non-IPv6 EtherType | unchanged | unchanged |
| T7 | T1 rule, matching packet | increments | unchanged; if forwarding changes, stop |

### 7.2 Independent observations

- ACL counter readback (the primary observation).
- Switch MIB counters for the ingress/egress ports.
- CPU trap/exception counters and kernel log.
- Packet capture on a monitor port or the CPU path.
- Forwarding/VLAN/FDB state before and after.
- No single observation is sufficient; a counter-only result must agree with an independent
  forwarding/MIB observation.

## 8. Falsification criteria

- No counter movement for T1/T2/T3/T4 -> H1/H2 or the action/counter path is wrong; stop and record.
- Counter movement for T0/T5/T6 -> the match or ingress mask is wrong; stop.
- T2 counts when only one of four words matches -> H2 is false (not an AND).
- T3 counts on the wrong side of the partial mask -> mask polarity/bit order is wrong.
- T7 changes forwarding or generates a drop/redirect -> the action semantics are unsafe; stop and
  recover.
- Table busy timeout, kernel warning, VLAN/FDB/PPE anomaly -> stop immediately.

## 9. Recovery procedure

1. Disable the per-port ACL enable bit for every test port.
2. Clear the action entry, then the mask entry, then the pattern entries used by the test.
3. Restore the VTCR/VAWD snapshot captured before the test.
4. Restore the original PCR bits.
5. Verify baseline forwarding, VLAN and FDB state; verify the ACL counter is no longer moving.
6. If the switch is unresponsive or forwarding is abnormal, reboot from the known-good image and
   keep the serial console attached.
7. Record the exact recovery sequence and any deviation.

## 10. Interactions and stop conditions

| Interaction | Risk |
|---|---|
| VLAN table | Shares VTCR/VAWD; a concurrent VLAN operation can corrupt the table access |
| FDB | ACL acts before FDB lookup; a wrong action could bypass learning/forwarding |
| EVPN/PPE | No direct interaction is established; any PPE/FOE anomaly is a stop condition |
| Mirroring/QoS | ACL action bits overlap mirror/priority; keep them disabled in the first test |
| CPU port | A wrong action could trap all traffic; keep the action counter-only |
| Table busy | A timeout or stuck busy bit can leave the shared table inaccessible |

## 11. Exit criteria

The experiment succeeds only if T1–T6 match the model and T7 shows no forwarding change. A partial
success (for example, single-word works but multi-word does not) is a useful result but must be
recorded as a **negative/partial** capability, not promoted to a general IPv6 classifier claim. The
experiment does not authorise a production rule, a drop action or an ACL/PPE composition test.
