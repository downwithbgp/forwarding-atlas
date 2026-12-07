# Single-ER-X roadmap: zero additional hardware

**Status:** Planning document only. **No physical experiment is authorized or has been executed.**
The production EdgeRouter X has never been contacted. No hardware has been purchased. This document
does not relax the gates in [`physical-execution-gate.md`](../safety/physical-execution-gate.md) or
the stage ordering in [`physical-experiment-plan-v2.md`](../physical-experiment-plan-v2.md).

**Premise:** the project has one production ER-X and no dedicated lab unit. The objective is to
determine what can be learned with that one unit, under a future authorized maintenance window with
temporary physical isolation, **without making the acquisition of a second ER-X a dependency**. Where a
question genuinely needs dedicated hardware, this document says so and leaves it open rather than
assuming a purchase.

## 1. What Phase II-B changes about the physical plan

The off-device work narrows the physical programme in three ways:

- **Measurement noise is now a number, not an assumption.** On the software-timestamp veth
  environment the smallest tested effect detected was 50 µs with ten trials per condition (p=0.002);
  this is one detection, not an established threshold. The prospective planning MDE from baseline
  noise was 33.3 µs under the stated design assumptions, not a bound on the true MDE. Detection power
  was not established as a function of effect size, and effects below 50 µs are untested. The null
  trial-level false-positive rate was 4.3 % in the evaluated conditions, but a packet-level test
  produced 59 % false positives when exchangeability was violated by autocorrelation, between-trial
  heterogeneity and clustering; the design does not apportion that inflation. Any physical plan must
  use trial-level replication and a calibrated noise floor. See
  [`../phase2b-detection-limits.md`](../../analysis/phase2b-detection-limits.md).
- **Offered load changes the baseline.** The veth baseline median moved from 129.7 µs at a 1 ms
  offered interval to 302.5 µs at 20 ms (2.33×). A physical comparison must hold the offered load fixed, or
  the load change can masquerade as a device effect.
- **A software surrogate is not the device.** The Linux namespace surrogate established that a
  measurement can see a controlled effect while the latent-regime learner fails to convert it into a
  verdict. That is a method result, not an ER-X result. No physical MT7621 finding exists.

These results do not authorize physical work. They define the calibration, replication and
attribution standards any future window must meet.

## 2. The six intrusion classes

The classes below are ordered by what they do to the device and its production service. They are
**not** a permission ladder: a lower class is not automatically safe on a production unit, because
even traffic-only experiments consume shared forwarding resources.

| Class | What it does | Examples | What it can establish | One-ER-X maintenance window | Dedicated hardware |
|---|---|---|---|---|---|
| **Passive observation** | Reads or watches; sends no test traffic | Owner-provided configuration/firmware inventory; off-device packet capture on an owner-provided mirror; public documentation | Model, firmware, interface topology, owner-declared configuration. No behavioural evidence. | Feasible with owner authorization. R0 inventory still contacts the device and is not authorized now. | No |
| **Nonintrusive active measurement** | Low-rate test traffic; no configuration change | Port-pair differential with matched low-rate packets; feature-boundary probes; first-packet versus subsequent-packet | Device-level behavioural contrasts. Weak attribution if production shares the forwarding resources. | Feasible only with temporary physical isolation or production offline. "Nonintrusive" is relative: traffic still uses the switch fabric, flow table, queues and CPU. | Preferred, not strictly required |
| **Shared-resource-affecting** | Creates or pressures state shared with production | Flow-table occupancy, hash-collision probes, sustained load, offload-state changes, buffer pressure | Q1–Q4 behaviour under contention; capacity and interference structure | Bounded low-rate versions are feasible only while production is offline and the device is temporarily isolated. Capacity/hashing sweeps and sustained load are not safe in a short window. | **Strongly preferred; required for capacity/hashing** |
| **Configuration-affecting** | Changes routes, neighbours, firewall, VLAN, encapsulation or offload settings | Offload toggle; route/neighbour change; firewall canary; VLAN change | Q6 state transitions; immediate and delayed effects of a change | Possible only with a full backup, tested rollback, independent console, owner present and a named rollback owner. High recovery risk on the only production unit. | **Strongly preferred; required for repeated canaries** |
| **Disruptive** | Interrupts forwarding or the control plane | Reboot, firmware change, module load, cable pull, power loss | Cold-start, recovery and boot-path behaviour | Not acceptable on the only production router. A full outage with recovery media is a production incident, not a research window. | **Required** |
| **Recovery-sensitive** | Failure mode may leave the device unusable or hard to restore | Global offload change, boot-loop risk, configuration corruption, management-path loss | Recovery behaviour; whether a change is reversible | Not feasible without independent recovery access, console, recovery media and owner acceptance of a production outage. The tested rollback is the precondition, not an afterthought. | **Required** |

Two consequences follow:

1. **A separate VLAN is not isolation.** A VLAN partitions addressing and broadcast domains; it does
   not partition the switch fabric, the forwarding engine, the flow table, the hash buckets, the DRAM
   bandwidth, the queues or the CPU. The resources the hypotheses are about are exactly the shared
   ones. An isolated VLAN protects against addressing and routing leakage, not against table
   pressure, CPU load, buffer occupancy or a misbehaving offload path. The plan therefore never offers
   a VLAN as sufficient isolation.
2. **Temporary physical isolation is the only one-unit substitute for a dedicated device.** It means
   the production unit is removed from the production path for a bounded window, production is
   offline or on a documented fallback, and the owner is present with an independent recovery path.
   It converts the production unit into a temporary lab device; it does not remove the recovery risk.

## 3. Research questions under the one-unit constraint

The mapping uses the stable question IDs in [`questions.md`](../../research/questions.md). "Window"
means a future authorized maintenance window with temporary physical isolation; it is not an
authorization.

| Question | Intrusion class | What a one-ER-X window could establish | What it cannot establish | Dedicated hardware |
|---|---|---|---|---|
| Q0 predictive model | Mixture, bounded | A model for the tested domain and window, with held-out predictions | Generalisation beyond the tested domain; production-load behaviour | No for a bounded study |
| Q1 switching vs accelerated routing vs software | Nonintrusive active + shared-resource | A device-level port-pair contrast (for example `eth1`↔`eth2` versus `eth0`↔`eth1`) and a differential under matched traffic | Production-load behaviour; internal PPE/flow-engine attribution beyond the differential | Strongly preferred for attribution |
| Q2 eligibility predicates | Nonintrusive active + bounded shared-resource | Feature-boundary predicates at low rate: frame length, protocol, extension headers, fragmentation, VLAN, encapsulation | High-load, table-dependent predicates; long-run state effects | Preferred; required for capacity-dependent predicates |
| Q3 flow establishment and expiry | Shared-resource + recovery-sensitive for long runs | First-packet versus subsequent-packet transitions; short idle sweeps inside the window | Multi-hour expiry; behaviour under sustained production load | Required for long-duration expiry |
| Q4 table contention and hashing | Shared-resource | Almost nothing attributable at production-safe rates | Capacity, associativity, eviction and collision structure | **Required** |
| Q5 protocol semantics vs implementation limits | Nonintrusive active | Valid/invalid and syntactically equivalent packet differentials at low rate | Behaviour at production rates; parser limits hidden behind offload | No for a bounded low-rate study |
| Q6 configuration change and established state | Configuration-affecting | A single canary with a full backup, tested rollback and owner present | Repeated canaries; recovery-sensitive changes; production rollback confidence | **Strongly preferred; required for repeated changes** |
| Q7 fundamental unidentifiability | Analysis | Formal ambiguity results, interval bounds and negative findings | Physical evidence of unidentifiability | No |

**What a window can address without configuration changes:** Q1 (differential), Q2 (low-rate
predicates), Q3 (short state transitions), Q5 (protocol semantics), and a bounded piece of Q0. These
are traffic-only, low-rate and can be bracketed by positive and negative controls. They still require
temporary physical isolation, a calibrated apparatus, a matched offered load, trial-level replication
and an owner present.

**What genuinely needs dedicated hardware:** Q4 capacity/hashing/table contention; long-duration Q3
expiry; repeated Q6 configuration canaries; disruptive and recovery-sensitive experiments; and any
study that needs a known-clean baseline without production interference. A second ER-X would remove
the production risk, but the roadmap does not make it a dependency: those questions remain open until
the equipment exists, and the project can publish the methods, surrogate results and negative
findings without them.

## 4. A staged future window (plan only)

This is the order in which a future authorized window would be used. Each stage has an exit criterion;
a failure at a stage stops the later ones.

1. **Read-only inventory (R0).** Record model, firmware, kernel, interfaces, routes, counters and
   configuration. R0 contacts the device; it is listed here for completeness and is not authorized
   now. Exit: identity and configuration record, with no behavioural claim.
2. **Apparatus calibration in place.** Direct-link/bypass baseline, timestamp resolution, capture-loss
   ceiling, clock/drift budget and NIC offload state, using the exact cabling that will carry the DUT.
   This is Stage 0/1 of the physical plan. Exit: a calibration record committed before any DUT data.
3. **Port-pair differential (traffic only).** Matched low-rate L2 and L3 traffic on `eth1`↔`eth2` and
   `eth0`↔`eth1`. Exit: a device-level switch-versus-SoC contrast, or an explicit "device as a whole"
   scope if the contrast cannot be established.
4. **Low-rate IPv6 feature boundaries (traffic only).** The packet-structure matrix at matched load:
   extension headers, fragmentation, VLAN, ICMPv6, frame sizes, with paired controls. Exit: at least
   one feature boundary identified, or shown unidentifiable in the tested domain. Negative results
   preserved.
5. **Bounded state transitions (traffic only).** First packet versus subsequent packet; short idle
   sweeps inside the window; re-establishment. Exit: a state model or an interval-bounded ambiguity.
   Long-duration expiry is out of scope for a short window.
6. **Configuration canary (R2), only if the owner explicitly accepts the recovery risk.** One change,
   full backup, tested rollback, independent console, named rollback owner, stop conditions. Exit:
   immediate and delayed effects recorded, or the change rolled back and the experiment abandoned.
   This stage is not recommended on the only production unit.

If the owner can offer only passive observation, the project stops at stage 1 and publishes the
off-device results. If the owner can offer only traffic-only isolation, the project runs stages 2–5
and explicitly scopes every claim to "the device as a whole" or to the measured port pair. If the
owner cannot offer a window, no physical work is done; this is a valid outcome, not a failure.

## 5. Owner-input checklist

These are questions for the owner, not assumptions. They follow the equipment inventory's questions
and add the window-specific ones.

1. **Production role.** Is the ER-X currently in the production forwarding path? What service depends
   on it, and what is the acceptable outage duration?
2. **Maintenance window.** Can a window be scheduled? How long? Who must be present? What is the
   fallback if the window overruns?
3. **Temporary physical isolation.** Is it acceptable to remove the unit from the production path for
   the window, with production offline or on a documented fallback? This is the one-unit substitute
   for a dedicated device.
4. **Independent recovery.** Is there a console or out-of-band management path that does not traverse
   the device under test? Is recovery media available? Who is the rollback owner?
5. **Backup and rollback.** Is there a current configuration backup, and has a rollback been tested on
   this device or an equivalent one?
6. **Device facts.** What model, firmware, port map and configuration does the owner declare? These
   can be answered from owner records without contacting the device.
7. **Equipment.** Is a second ER-X, a spare unit, a Raspberry Pi, a second host or a
   hardware-timestamping NIC available? These would improve the study but are **not** preconditions;
   the roadmap does not depend on them.
8. **Constraints.** Are there legal, contractual, warranty or support constraints on traffic
   generation, configuration changes or physical access?

Questions 1–5 and 8 gate any window. Questions 6–7 improve planning but do not block the off-device
work.

## 6. What does not change

- No production ER-X contact, login, scan or configuration change is authorized by this document.
- No hardware purchase, firmware modification, module loading, register access or physical
  modification is authorized.
- No separate VLAN is treated as isolating shared forwarding resources.
- No claim about the ER-X, the MT7621 or physical Ethernet is made. The only executed evidence in
  this phase is synthetic and generic-Linux namespace evidence.
- The safety gate, risk tiers, preflight checklist and evidence-handling rules remain in force.

## 7. Decision summary

| Available to the project | Work that can proceed | Claims that can be made |
|---|---|---|
| Off-device only (current) | Methods, software surrogate, detection limits, analysis, manuscript | Synthetic and software-surrogate only |
| Passive observation / R0 | Inventory and model of the declared configuration | No behavioural claim |
| Traffic-only window with temporary isolation | Stages 2–5: port-pair differential, feature boundaries, bounded state | Device-level behaviour on the tested ports and window; no capacity or architecture attribution |
| Window with R2 rollback and owner acceptance | One configuration canary | Immediate/delayed effects of that change; recovery risk remains |
| Dedicated unit (if it ever exists) | Full R1/R2 programme, repeated trials, capacity/hashing, long expiry | Attributable device evidence, still not production evidence |

The zero-additional-hardware objective is retained. A dedicated unit would be useful, but it is not a
dependency, and the absence of one is reported as a scoping decision rather than a hidden assumption.
