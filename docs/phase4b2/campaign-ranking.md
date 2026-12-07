# Ranked first physical campaigns

**Status:** Ranking only. No campaign is authorized or executed.

## 1. Summary

| Rank | Campaign | Tier | Question | Information | Intervention | Main blockers |
|---:|---|---|---|---|---|---|
| 1 | A — supported read-only status inspection | R0 | What firmware/driver/offload/observability does the actual device expose? | Actual driver lineage, offload state, supported counters, table-access possibilities | None (read-only supported commands) | D2 closure, owner observation interval |
| 2 | B — native IPv6 traffic-only offload characterization | R1 | Which IPv6 paths/classes traverse hardware acceleration? | First-packet/steady-state differential, switch-only vs routed control, parser classes | Isolated IPv6 traffic; no configuration change | D2/H7-P, isolation, second host/capture, window |
| 3 | C — supported IPv6 offload configuration comparison | R2 | Does a supported offload toggle causally change the IPv6 path? | Causal offload evidence | Configuration toggle; maintenance window | R2 gate, backup/rollback, dedicated/recoverable device |
| 4 | D — single-rule IPv6 ACL classification | R3 | Can one ACL rule classify an IPv6 word without changing forwarding? | ACL presence/encoding/mask/offset/action; the primary ACL question | Register/table writes via a target-specific mechanism | Actual driver/access, no VTCR lock, counter readout, recovery, D2/H7-P, R3 authorization |
| 5 | E — proactive IPv6 FOE state installation | R4/R5 | Can software install a proactive IPv6 FOE entry that is used? | FOE ownership/format/forwarding | FOE table write/DMA; highest risk | Dedicated/recoverable device, recovery media, R4/R5 authorization |

## 2. Candidate detail

### A — supported read-only hardware status inspection

- **Scientific question:** What is the actual EdgeOS kernel/driver/offload/observability baseline?
- **Information gained:** vendor vs DSA driver, module identity, supported counters, IPv6 offload
  state, interface/route/FDB baseline, whether a safe table-access path exists.
- **Intervention:** read-only supported commands only; no registers, FOE, debugfs module or config.
- **Shared-state footprint:** negligible; management access only.
- **Recovery:** none expected; abort on command side effects or management loss.
- **Existing blockers:** D2 closure, owner observation interval, command manifest.
- **Additional IPv6 capability:** no direct forwarding capability; resolves the target/observability
  blocker and informs B/D.
- **Authorization:** R0 owner authorization + coexistence interval.

### B — native IPv6 traffic-only offload characterization

- **Scientific question:** Which native IPv6 forwarding classes traverse the hardware acceleration
  path on the actual device?
- **Information gained:** first-packet vs steady-state discontinuity, switch-only vs routed control,
  parser-class eligibility, CPU/exception behavior, counter convergence.
- **Intervention:** isolated IPv6 traffic on test ports; no configuration change.
- **Shared-state footprint:** switch/PPE/DRAM/queues, counters; production perturbation if not
  physically isolated.
- **Recovery:** stop traffic, verify baseline; no configuration state to roll back.
- **Existing blockers:** D2/H7-P, owner R1 window, isolated topology, independent capture, second
  host/NIC.
- **Additional IPv6 capability:** native IPv6 offload/parser behavior; not ACL.
- **Authorization:** R1 (traffic-only) after R0 and isolation attestation.

### C — supported IPv6 offload configuration comparison

- **Scientific question:** Does a supported offload configuration toggle causally change the IPv6
  packet path?
- **Information gained:** causal offload evidence and configuration sensitivity.
- **Intervention:** configuration toggle; maintenance window.
- **Shared-state footprint:** configuration, offload state, PPE/FOE, production.
- **Recovery:** full backup, tested rollback, named rollback owner, maintenance window.
- **Existing blockers:** R2 gate, dedicated/recoverable device, D2/H7-P.
- **Additional IPv6 capability:** confirms offload configuration effect; not ACL.
- **Authorization:** R2 + owner authorization.

### D — single-rule IPv6 ACL classification

- **Scientific question:** Can one ACL rule classify an IPv6 fixed-header word and be observed
  without changing forwarding/FDB/default state?
- **Information gained:** ACL block existence, encoding, offset/mask polarity, action semantics,
  counter readout; the primary ACL capability question.
- **Intervention:** target-specific register/table writes; potentially a new module/ioctl.
- **Shared-state footprint:** pattern/mask/action tables, VTCR/VAWD, per-port ACL enable, FDB/IRQ.
- **Recovery:** bounded read/proven-unused indices, exact footprint restore, console/recovery image,
  reboot fallback.
- **Existing blockers:** actual vendor driver/no VTCR lock, no ACL API, no counter readout, no
  recoverable specimen, D2/H7-P, R3 authorization.
- **Additional IPv6 capability:** direct ACL classification; high value but not ready.
- **Authorization:** R3 + explicit owner + dedicated/recoverable device.

### E — proactive IPv6 FOE state installation

- **Scientific question:** Can software install a proactive IPv6 FOE entry that the PPE uses?
- **Information gained:** FOE ownership/format/forwarding behavior.
- **Intervention:** FOE table write/DMA; highest risk.
- **Shared-state footprint:** FOE table, hash, cache, forwarding, memory.
- **Recovery:** table restore/flush, reboot, recovery media; no current tested procedure.
- **Existing blockers:** R4/R5, dedicated device, recovery, D2/H7-P.
- **Additional IPv6 capability:** proactive IPv6 state; highest risk.
- **Authorization:** R4/R5 separate qualification.

## 3. Recommendation

**No campaign is authorized now.** The smallest campaign that resolves a real blocker is **A (R0)**;
it is not an ACL test but it establishes the actual driver/observability and whether a safe table
access path exists. The smallest **behavioral** campaign that materially advances native IPv6
hardware discovery is **B (R1)**. **D** is the first ACL-specific campaign, but it is not ready and
must not be attempted until the target driver/access, counter readout, recovery and D2/H7-P gates are
closed. Do not substitute a throughput benchmark; it does not distinguish the switch, PPE, CPU and
measurement apparatus.
