# Physical experiment plan v2

**Status:** Planning document only. **No physical experiment is authorized or has been executed.**
Nothing in this plan was performed. The production EdgeRouter X has never been contacted.

**Supersedes:** the stage ordering in [`phase2-roadmap.md`](phase2-roadmap.md) §3 is refined here; the
roadmap's gates and risk tiers remain in force and are not relaxed by this document.

This revision changes the order of work in two ways. It puts **measurement-host calibration before
any DUT measurement**, because a number produced by an uncalibrated apparatus is not evidence. And it
treats **switch-versus-route differentiation as a prerequisite**, because a "fast path" result that
cannot be attributed to the right block is not a finding.

---

## 1. What changed from v1, and why

| Change | Reason |
|---|---|
| Calibration is stage 0, not stage 1 | Every later claim inherits its uncertainty. The off-device harness qualification showed how much a measurement artefact can distort a result: a neighbour-discovery artefact first appeared as an 865 ms delay when the true figure was 175 µs. On hardware, the equivalent mistake would be indistinguishable from a real effect. |
| Direct-link controls are mandatory before any DUT run | Without a bypass baseline, a difference between two DUT configurations cannot be separated from a difference in the apparatus between the two runs. |
| Port-pair differentiation is promoted from a sub-step to a gate | The ER-X is not a symmetric five-port switch. `eth1`↔`eth2` can be switched in the embedded switch; `eth0`↔`eth1` must traverse the SoC MACs. Until that contrast is measured, any latency or throughput number is unattributable. |
| First-packet behaviour is separated from established-flow behaviour | They are different mechanisms and different hypotheses (H-002 vs H-003/H-005). Measuring them together confounds them. |
| Low-rate IPv6 characterisation is the first DUT experiment, not an afterthought | It is the lowest-risk experiment that can still falsify a hypothesis, and it produces the baseline that later, riskier experiments are compared against. |

## 2. Stage ordering

### Stage 0 — Measurement-host calibration (no DUT involved)

Everything here happens with the router **unplugged from the measurement path**.

1. **Direct-link baseline.** Connect the two measurement endpoints directly, with no device between
   them. Record one-way delay distribution, loss, reordering and offered-load accuracy. This is the
   apparatus's own noise floor and it is subtracted from nothing — it is reported alongside every later
   result.
2. **Timestamp resolution and clock behaviour.** Establish what the timestamps can resolve, whether both
   endpoints share a clock, and if not, the offset and drift. On the current host this is software
   timestamping only (see [`equipment-inventory.md`](equipment-inventory.md)); the drift budget must be
   stated as a number, not assumed small.
3. **Capture loss characterisation.** Compare received packets against sequence numbers at increasing
   offered rates until loss appears. The rate at which the *capture* starts losing is the ceiling for
   any later loss measurement.
4. **Scheduler jitter.** Record inter-arrival distributions at idle and under load. The off-device
   qualification found that maximum inter-arrival is dominated by scheduler jitter and is a poor
   statistic for effect detection; medians and full distributions are used instead.
5. **NIC offload state.** Record and, where the hypothesis requires it, disable GRO and other
   coalescing. GRO can merge packets and destroy per-packet timing and count observations.

**Exit criterion:** a calibration record stating the noise floor, the timestamp resolution, the capture
loss ceiling and the drift budget, committed before any DUT data is taken.

### Stage 1 — Direct-link and bypass controls (no DUT)

1. Repeat the Stage 0 measurements through the exact cabling that will later carry the DUT, with the
   DUT physically absent or powered off and bypassed.
2. Positive control: a known-good forwarder (a plain Linux host) in place of the DUT. The apparatus
   must measure it as "forwarding" before it can be trusted to measure the ER-X as anything.
3. Negative control: a deliberately broken path (wrong address, disabled port). The apparatus must
   observe no delivery.

**Exit criterion:** the apparatus distinguishes a working path from a broken one, and the bypass
baseline is recorded.

### Stage 2 — Port-pair differentiation (first DUT contact; traffic only)

The ER-X's documented topology gives a natural differential:

| Pair | Candidate path |
|---|---|
| `eth1` ↔ `eth2` | embedded switch, possibly without traversing the SoC Ethernet MACs |
| `eth0` ↔ `eth1` | `gmac1`, SoC interconnect, `gmac0` — a routed path |

1. Send matched L2 traffic on `eth1`↔`eth2` and on `eth0`↔`eth1`.
2. Send matched routed L3 traffic on both pairs.
3. Compare distributions, not means.

**Exit criterion:** the switch-versus-SoC contrast is characterised well enough that a later "fast
path" result cannot be attributed to the wrong block. If it cannot be characterised, every later
timing claim is scoped to "the device as a whole" and no silicon attribution is made.

### Stage 3 — First packet versus established flow

1. Isolate the first packet of a flow: one probe per flow, with flow state cleared between probes.
2. Measure the transition: packet *n* for increasing *n*, to locate warm-up.
3. Idle sweeps: interval-censored measurement of when state expires and must be re-established.
4. Controls: repeated first packets with no state, and steady-state packets with state guaranteed.

**Exit criterion:** a state model, or an explicit ambiguity result with the interval stated.

### Stage 4 — Low-rate IPv6 forwarding characterisation

1. Low-rate IPv6 UDP and TCP, matched lengths, over the Stage 3 state model.
2. The packet-structure matrix from
   [`experiments/specifications/registry.yaml`](../experiments/specifications/registry.yaml):
   extension headers, fragmentation, VLAN, ICMPv6, frame sizes.
3. Every cell paired with a matched control of equal length and opposite expectation.

**Exit criterion:** at least one feature boundary identified, or shown unidentifiable within the tested
domain. Negative results preserved.

### Stage 5 — Only if separately authorized

Configuration canaries, offload toggles, capacity sweeps at load, and any R2 work. Each requires its own
authorization under
[`safety/physical-execution-gate.md`](safety/physical-execution-gate.md). Stage 5 is **not** planned in
detail here, because planning it in detail would imply it is expected to run.

## 3. The single-ER-X question

The owner has one production EdgeRouter X. Can physical experiments be performed with it while keeping
production safe? The honest answer has three parts.

**A separate VLAN is not sufficient isolation, and this plan does not treat it as such.** A VLAN is a
logical partition. Traffic on an isolated VLAN still traverses the same switch fabric, the same
forwarding engine, the same SoC, the same DRAM bandwidth and the same queues as production traffic. The
shared resources that the hypotheses are *about* — table capacity, hashing, offload state, buffer
occupancy — are exactly the resources that are shared. An isolated VLAN protects against *addressing*
mistakes and *routing* leakage; it does not protect production service from table pressure, CPU load or
a misbehaving offload path.

**Partial and staged answers, in increasing order of risk:**

| Approach | What it buys | What it does not buy | Requires |
|---|---|---|---|
| Off-device work only (current state) | Method, calibration, negative controls | Any device evidence | Nothing beyond this host |
| Read-only inventory of the production unit (R0) | Model, firmware, configuration, interface topology | Any behavioural evidence | Owner authorization, read-only commands only |
| A **second, dedicated** ER-X | Full R1/R2 freedom with no production risk | Nothing — this is the clean answer | A purchase, which is not authorized |
| Temporary physical isolation of the production unit | Near-dedicated behaviour during a bounded window | Protection from a botched rollback; any use of the device by others during the window | Maintenance window, tested rollback, independent recovery access, owner present |
| Shared-device traffic-only experiments on isolated ports/VLANs | Weak differential evidence | Attribution, because production load perturbs the shared resources | Owner authorization and a very conservative traffic envelope |

**Recommendation, stated plainly:** the only approach that yields attributable evidence without
production risk is a second dedicated unit, and hardware purchases are not authorized. Therefore the
physical programme is **blocked at Stage 0/1 for anything requiring a DUT**, and the honest position is
to say so rather than to design a low-confidence experiment on production hardware.

## 4. Requirements matrix

Which stages need what. "Independent recovery access" means a management path that does not traverse the
device under test.

| Stage | Dedicated hardware | Temporary physical isolation | Maintenance window | Configuration change | Independent recovery access | Traffic generation |
|---|---|---|---|---|---|---|
| 0 Calibration | no | no | no | no | no | yes (between host ports) |
| 1 Direct-link controls | no | no | no | no | no | yes |
| 2 Port-pair differentiation | **strongly preferred**; production unit only under explicit authorization | yes if the production unit is used | yes if the production unit is used | no (traffic only) | preferred | yes, low rate |
| 3 First-packet / state | **yes** | yes | yes | no | yes | yes, low rate |
| 4 Low-rate IPv6 characterisation | **yes** | yes | yes | no | yes | yes, low rate |
| 5 Configuration canaries | **yes, required** | yes | yes | **yes** | **required** | yes |

A cell marked "yes" is a precondition, not a recommendation. Stage 2 on the production unit additionally
requires the isolation attestation in the physical gate.

## 5. Attribution discipline

Every physical claim must name the block it is attributed to, or explicitly decline to attribute it.
The permitted attributions are:

- **link/PHY level** — established only by calibration and direct-link controls;
- **embedded switch** — established only by the `eth1`↔`eth2` versus `eth0`↔`eth1` differential;
- **SoC forwarding path (routing/offload)** — established only after the switch path has been ruled out;
- **device as a whole** — the default when attribution is not established, and the only honest label
  when Stage 2 fails.

A result labelled "the ER-X is fast" without one of these is not a result.

## 6. What would falsify this plan

The plan is written to be wrong in identifiable ways:

- If Stage 0 shows the apparatus cannot resolve an effect of the size the hypotheses predict, then the
  hypothesis is not testable with this equipment and the plan should say so rather than proceed.
- If Stage 2 cannot separate the switch path from the SoC path, then no offload claim is attributable
  and the study should stop at "device as a whole" behaviour.
- If Stage 1's positive control is not measured as forwarding, the apparatus is wrong and no DUT
  measurement is meaningful.

## 7. Explicit non-goals

- No exploit development, firmware modification, register access or module loading.
- No production optimisation or deployment.
- No third-party network testing.
- No claim that a separate VLAN provides hardware isolation.
- No physical experiment is authorized by this document.

## 8. Status

| Item | State |
|---|---|
| Owner authorization for physical work | **Not granted** |
| Dedicated device | **Not available; purchase not authorized** |
| Calibration record | Not produced (host-side namespace qualification exists; it is not physical calibration) |
| Port-pair differential | Not performed |
| Any physical measurement | **Never performed** |

The next permissible action is owner review of this plan and of the equipment questions in
[`equipment-inventory.md`](equipment-inventory.md), not the execution of any stage.
