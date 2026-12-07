# Proposed experiment — native IPv6 ACL classification

**Status:** Blocked readiness draft. **Proposal only. Not authorised, not scheduled, not executed.**
No register, table, module, SRAM, configuration or router access is granted by this document.
**Phase:** IV-B.2.
**Scope:** The first narrow verification of whether the recovered MT7530-class ACL model can
classify IPv6 fixed-header words on the actual EdgeOS-generation platform. It is a capability test,
not a production classifier rollout.

## 1. Objective

Distinguish, with independent observations:

1. no matching rule;
2. a matching single-word IPv6 rule;
3. a matching multi-word IPv6 rule;
4. a partially matching rule;
5. an irrelevant header-field variation;
6. an ingress-port mismatch;
7. an expected action versus unexpected forwarding, default disposition or FDB learning.

The first experiment must not change forwarding, default disposition, FDB learning, VLAN state or
PPE/FOE state. A drop, port override, mirror or priority action is a separate experiment.

## 2. Reference architecture versus actual execution target

These are different drivers and must not be conflated.

### 2.1 Upstream reference architecture

- The current upstream DSA driver binds `mediatek,mt7621` to `mt753x_table[ID_MT7621]`
  (`drivers/net/dsa/mt7530-mdio.c`).
- It uses `regmap`, `priv->reg_mutex` and `mt7530_vlan_cmd()`, which writes
  `VTCR_BUSY | function | index` and polls the busy bit.
- The mainline driver has **no ACL rule engine**. The RFC is not merged.
- This reference is useful for the table model, not for the actual EdgeOS target.

### 2.2 Actual EdgeOS-generation target

- The pinned vendor 4.14.54 tree binds the integrated switch through the vendor
  `drivers/net/ethernet/mediatek/mt7530.c` swconfig driver:
  `soc_mt7621.c` calls `mt7530_probe(dev, NULL, priv->mii_bus, 1)`.
- `mt7530_w32()` uses MDIO-indirect access when `priv->bus` is set: writes to PHY `0x1f` registers
  select the switch register and its 32-bit value.
- `mt7530_vtcr()` writes the VTCR command and polls the busy bit, but takes **no lock** in the
  inspected vendor code. The upstream `reg_mutex` premise does not apply.
- The vendor driver programs VLAN functions 0/1 on the same `0x90/0x94/0x98` block; no ACL, rate or
  trTCM programming was found in the inspected vendor `mt7530.c`.
- A raw switch-register write ioctl (`RAETH_MII_WRITE`) exists in the vendor Ethernet driver behind
  `CONFIG_NET_REALTEK_RTL8367_PLUGIN`; it writes an arbitrary switch register and special-cases
  register `0x90` with an `"ACL table busy - timeout"` poll. Its presence is corroboration that the
  table block is known to the vendor lineage, but the shipping EdgeOS build's config gating, user-space
  ABI and safety are **unverified**. It is not an authorized access mechanism.
- The actual EdgeOS driver version, module identity, config gating and table-access path must be
  recorded at the gate. If the target has no safe table-access path, the experiment is blocked.

## 3. Hypotheses

| ID | Hypothesis | Falsified if |
|---|---|---|
| H-classifier | A pattern entry compares the selected 16-bit word at offset type 6, with the mask/selection model recovered from the sources | A positive control that is independently known to exercise the table does not behave as expected, or a wrong offset/polarity explains the observation |
| H-multiword | The mask entry ANDs the selected pattern entries | A multi-word rule matches when only one selected word matches |
| H-ingress | The ingress-port bitmap constrains the match | A packet on a port outside the bitmap matches |
| H-counter | The action counter increments and has an established readout path | No readout path can be established, or the counter moves independently of the rule |
| H-forwarding | The action does not change forwarding, default disposition or FDB learning | Forwarding/FDB/default state changes |

**Do not use “no counter movement” as proof that the ACL block is absent.** Competing explanations
include wrong encoding, wrong offset, wrong mask polarity, disabled per-port classification, an
unsafe/unknown action word, inaccessible counter storage, wrong counter index, and a silicon
definition that does not apply. The absence hypothesis is not falsifiable by a single null result.

## 4. Non-goals

- No drop, port redirect, mirror or priority action in the first experiment.
- No ACL/PPE composition test.
- No production router, production VLAN or production FDB manipulation.
- No table-wide clear, no indirect ACL read without separate authorisation, no firmware/module
  replacement.
- No claim about comparator width, TCAM structure, MT7621 capacity or counter semantics beyond the
  tested entries.

## 5. Preconditions and authorisation gate

The experiment may run only when all of the following hold:

- The D2 owner (`edgeos-vxlan`) has cleared recovery and issued a valid closure record; the H7-P
  wrapper reports free and the canonical host lock can be acquired for the whole session.
- The owner has authorised the exact test, platform, risk tier and time window.
- The target is a recoverable specimen with independent console/power recovery, known-good firmware
  and a tested recovery image. The production ER-X is not the default target.
- A fresh baseline has been captured: forwarding, VLAN, FDB, PPE/FOE, interface counters and
  `/config/config.boot` hash.
- The actual EdgeOS kernel, driver, module identity and table-access mechanism are recorded and
  reviewed. Upstream DSA assumptions are not transferred.
- The test topology is isolated; no production traffic depends on the test ports.
- A positive control independent of the ACL table proves the observation path works.
- The experiment is classified at the required risk tier (R3/R4 as applicable).

## 6. Driver ownership and table access

- The upstream reference uses `reg_mutex`; the vendor target has **no VTCR lock**. Any target access
  must either quiesce VLAN/FDB configuration for the whole session or use a controlled wrapper that
  serialises against the vendor driver. A new module or ioctl path is itself an R3/R4 intervention
  and needs separate review.
- Do not call `priv->reg_mutex` or assume a `regmap` on the vendor target.
- The vendor raw ioctl path is config-gated and unverified. Do not use it until the shipping build,
  ABI and concurrency behaviour are established.
- Reserve **one** pattern index, **one** mask index, **one** action index and, if used, **one**
  counter index. Verify the indices are unused before writing. The vendor VLAN path uses functions
  0/1; the inspected vendor driver has no ACL owner. This is not a blanket proof that the indices are
  free.
- Any read of an ACL entry is a write-risk operation because it uses the shared command/selector
  register. Do not describe an indirect read as passive.

## 7. Counter readout and action semantics

- No ACL counter readout path is established by the inspected sources. Ledger HR-012 records that
  counter readout, ownership and saturation are unverified.
- The counter-only action is **undemonstrated**. Every inspected utility example pairs a counter with
  a forward/drop action or interrupt; a zero `VAWD2` is not established as “disabled” and could mean
  a meter/drop-precedence setting.
- Therefore the primary observations are supported MIB counters and an independent monitor-port or
  endpoint capture. The ACL counter is a secondary observation and is blocked until a readout path is
  established.
- Candidate model encoding (not authorized): `VAWD1 = ACL_CNT_EN | ACL_CNT_IDX(0)`,
  `VAWD2 = 0`. This is a hypothesis, not a safe action word. If `VAWD2=0` changes forwarding or
  default disposition, stop and recover.
- If the counter cannot be read and no non-disruptive independent observation exists, the experiment
  is blocked; do not substitute a drop or redirect action.

## 8. Resource footprint

The footprint includes every pattern, including guards. Each pattern has its own ingress-port map
and offset type; patterns cannot be shared across different port maps.

| Test | Rule | Pattern entries | Mask entries | Action entries |
|---|---|---|---:|---:|---:|
| T0 | no rule | 0 | 0 | 0 |
| T1 | EtherType guard + one IPv6 source word | 2 | 1 | 1 |
| T2 | EtherType guard + four-word /64 source prefix | 5 | 1 | 1 |
| T3 | EtherType guard + /56 prefix (three full words + partial) | 5 | 1 | 1 |
| T4 | T1, irrelevant field varied | 2 | 1 | 1 |
| T5 | T1, ingress bitmap excludes the test port | 2 | 1 | 1 |
| T6 | T1, non-IPv6 EtherType | 2 | 1 | 1 |
| T7 | T1, forwarding/FDB/default observation | 2 | 1 | 1 |

Candidate pattern words (model, not authorized):

| Element | VAWD1 | VAWD2 |
|---|---:|---:|
| EtherType `0x86dd`, MAC word 6, port map `0xff` | `0xffff86dd` | `0x0008ff0c` |
| IPv6 source word `0x2001`, offset type 6, word 4, port map `0xff` | `0xffff2001` | `0x000eff08` |
| Mask selecting patterns 0–4 | `0x0000001f` | `0x00000000` |

The full footprint must be reserved and restored, not just the address-comparison entries. Do not
clear the table.

## 9. Controls and observations

| Test | Rule | Primary observation | Expected |
|---|---|---|---|
| T0 | no rule | MIB/capture baseline | unchanged |
| T1 | guard + one word | MIB/capture plus counter if available | matching packet observed; forwarding unchanged |
| T2 | guard + four words | MIB/capture plus counter if available | only when all four words match |
| T3 | guard + /56 | MIB/capture plus counter if available | prefix match; boundary bits masked |
| T4 | T1, irrelevant field | MIB/capture plus counter if available | still observed |
| T5 | T1, wrong ingress bitmap | MIB/capture plus counter if available | not observed |
| T6 | T1, non-IPv6 | MIB/capture plus counter if available | not observed |
| T7 | T1, matched | FDB/default/forwarding | no change; source MAC still learned; default disposition unchanged |

Independent observations:

- supported MIB counters before/after;
- monitor-port or independent endpoint capture;
- CPU trap/exception counters and kernel log;
- forwarding, VLAN and FDB state;
- ACL counter readback only after a readout path is established.

A positive control must prove the observation path works independently of the ACL table. A negative
control must prove it can discriminate.

## 10. Interrupt and status hazard

The switch exposes an ACL interrupt: current upstream maps IRQ line 31 to
`MT7530_SYS_INT_STS`; the vendor `gsw_interrupt_mt7621()` reads `0x700c`, handles bits 0–4 and 17,
and does not handle bit 31. A latched ACL status with the line unmasked could be acknowledged as
`IRQ_HANDLED` without clearing the ACL bit. Record `SYS_INT_STS` (`0x700c`) and the interrupt mask
before/after the test; stop on a new bit 31, a spurious IRQ, or an unexplained interrupt storm.

## 11. Falsification and interpretation

- No movement under T1/T2/T3/T4 is **inconclusive**, not proof of absence. Check encoding, offset,
  mask/selection polarity, port enable, action word, counter readout and target-driver applicability.
- Counter movement for T0/T5/T6 means the match or ingress mask is wrong; stop.
- T2 movement when only one word matches means H-multiword is false.
- T3 movement on the wrong side of the partial mask means mask polarity/bit order is wrong.
- Any forwarding, default-disposition, FDB, VLAN or PPE/FOE change is a stop condition.
- A counter movement without an independent forwarding/MIB observation is not sufficient.

## 12. Recovery

- Do not write an index whose prior contents are unknown. Without an authorized bounded read, require
  source-proven-unused indices and record the residual risk; otherwise the experiment is blocked.
- If a bounded read is separately authorized, snapshot the exact pattern, mask and action words plus
  VTCR/VAWD, then restore them. A VTCR/VAWD snapshot alone is not a table-entry backup.
- Disable the per-port ACL enable bit for every test port.
- Clear the action entry, then the mask entry, then the exact pattern entries used by the test.
- Restore the original PCR bits and any counter/mask configuration.
- Verify baseline forwarding, VLAN, FDB, PPE/FOE and interrupt state.
- Do not use a global table clear as a substitute for scoped restoration.
- If the switch is unresponsive, forwarding is abnormal, or management is lost, reboot from the
  known-good image with the independent console attached. Do not improvise around a failed recovery.

## 13. Interactions and stop conditions

| Interaction | Risk |
|---|---|
| VLAN table | Shares VTCR/VAWD; the vendor path has no VTCR lock |
| FDB | ACL can act before FDB lookup; a wrong action could bypass or alter learning |
| EVPN/PPE | No direct ACL→PPE metadata path is established; any anomaly is a stop |
| Mirroring/QoS | Action bits overlap mirror/priority; keep them zero and observe |
| CPU port | A wrong action could trap or drop traffic; keep the action non-disruptive |
| ACL IRQ | Bit 31 may latch without a vendor ack path |
| Table busy | A timeout or stuck busy bit can leave the shared table inaccessible |

Stop immediately on: unexpected forwarding, FDB/default change, VLAN drift, ACL IRQ bit, table-busy
timeout, kernel warning, management loss, or any PPE/FOE anomaly.

## 14. Exit criteria and non-claims

The experiment succeeds only if the positive/negative controls behave as expected and T1–T7 show no
forwarding/FDB/default change. A partial result (for example, one-word classification works but
multi-word does not) is a **partial/negative** capability, not a general IPv6 classifier claim. The
experiment does not authorise a production rule, a drop/redirect action, an ACL/PPE composition test
or an FOE write.

**Current readiness:** blocked at target-driver/table-access ownership, counter readout, explicit D2
closure and H7-P clearance. No physical action is authorized.
