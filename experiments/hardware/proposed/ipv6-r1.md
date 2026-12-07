# IPv6-native R1 path-discrimination experiment

**Status:** Proposal only. No experiment is authorized or executed. The external D2
`RECOVERY_REQUIRED` state and the fail-closed H7-P physical-mutation lock remain active as recorded;
their currency must be re-verified at any future gate.

**Supersedes:** the IPv4/IPv6 comparison in `next-campaign.md`. This is an IPv6-native design, not an
IPv4 control experiment.

## 1. Principal question

**Which native IPv6 forwarding classes actually traverse the MT7621 hardware acceleration path on the
owner's device?**

The experiment is not a throughput benchmark. It asks whether an IPv6 flow's packet path changes in a
way consistent with PPE binding, and whether that change is distinguishable from the embedded switch,
the software path and the measurement apparatus.

## 2. Hypotheses

| ID | Hypothesis | Falsification |
|---|---|---|
| H-R1-01 | An eligible IPv6 TCP or UDP flow on the SoC-traversing path shows a first-packet versus steady-state discontinuity consistent with hardware binding; a switch-only control does not. | No discontinuity; the switch-only control shows the same discontinuity; capture/timestamp/generator explains it. |
| H-R1-02 | IPv6 packet classes differ by parser eligibility: no extension header vs Hop-by-Hop, Destination Options, Routing/SRH, Fragment, AH/ESP or unknown next-header. | All classes behave identically under matched conditions, or the difference is explained by the driver rather than the parser. |
| H-R1-03 | Fresh versus established flows differ in CPU/exception behavior in a way consistent with first-packet binding. | No difference, or the difference is present on the switch-only control. |

H-R1-01 is the primary hypothesis. H-R1-02 and H-R1-03 are secondary and must not be promoted to
silicon claims without converging evidence.

## 3. Controls

1. **Direct Ethernet calibration** — endpoints connected without the router; establishes generator,
   capture and timestamp behavior.
2. **Switch-only forwarding** — a port pair that traverses only the embedded switch; establishes the
   L2 baseline.
3. **Routed IPv6 path** — the path that should traverse the SoC/FE/PPE; the actual topology and port
   roles must be established, not presumed.
4. **Fresh versus established flows** — first packet(s) versus a steady-state window.
5. **Matched IPv6 TCP and UDP flows** — same offered load, packet size, duration and measurement
   conditions.
6. **Parser-hypothesis packet classes** — no extension header, Hop-by-Hop, Destination Options,
   Routing/SRH, Fragment, AH/ESP, unknown next-header. Use well-formed, bounded packets only.
7. **Negative control** — a flow that must not use the candidate entry (wrong tuple/port/VLAN) and
   must follow the software/exception path.
8. **Supported counters/exception observations** — only interfaces supported by the current
   firmware/driver; no unsupported register reads, no debugfs that requires module loading.

## 4. Topology and instrumentation

- Isolated IPv6-only topology with independent management and independent ingress/egress capture.
- The ER-X port pair must be established from the actual device/topology; do not assume a particular
  physical pair uniquely identifies PPE execution.
- Capture at both endpoints (and, if supported, at an independent observation point).
- Record generator calibration, capture loss, timestamp resolution and any observer effect.
- Record boot identity, firmware identity, configuration hash, offload status and concurrent
  campaigns before and after.

## 5. Envelope

| Item | Proposed value |
|---|---|
| Tier | R1 (traffic + physical cabling/port assignment; no router configuration change) |
| Flows | One IPv6 TCP and one IPv6 UDP flow per class; ≤ 2 concurrent |
| Rate | ≤ 10 Mbps per flow |
| Duration | First packet(s) + 30 s steady state; ≤ 120 s per repetition |
| Repetitions | 3 per condition, randomized order |
| Packet sizes | At least one small and one 1400-byte class; matched across conditions |
| Packet classes | No-EH baseline; one extension-header class at a time; bounded well-formed packets |
| Configuration | No change; record baseline hash and offload status |
| Abort | unexpected port, loop, duplicate, loss > 1 %, router unresponsive, resource alarm, config drift |
| Recovery | Stop traffic; verify baseline; no state to roll back |

Malformed-packet exploration is **out of scope** for R1 and requires a separately authorized
isolation/recovery envelope.

## 6. Measurements and evidence

- Exact packet semantics: source/destination, next-header, extension headers, ports, hop limit,
  payload, egress port.
- Timing: first-packet versus steady-state latency; inter-packet behavior; not latency alone.
- CPU and exception observations where supported; not CPU load alone.
- Supported counters: before/after deltas, with read-side effects noted; not throughput alone.
- Flow state: fresh vs established; any supported offload/exception indicator.
- Evidence must converge. If traffic-only observation cannot distinguish hardware from software,
  state that limitation and identify the smallest additional intervention (R2 offload toggle or R3
  state observation).

## 7. Interpretation

| Observation | Interpretation |
|---|---|
| IPv6 TCP/UDP shows a first-packet/steady-state discontinuity on the SoC path, not on the switch-only control, with converging counter/exception evidence | Consistent with IPv6 hardware binding; still not a mechanism proof |
| No discontinuity, or the switch-only control shows the same | If the offload-enabled baseline was verified, IPv6 hardware acceleration is not established; otherwise the result is inconclusive |
| Extension-header classes exception while no-EH flows do not | Parser limitation candidate; requires a parser-specific follow-up |
| Results explained by capture loss, timestamp resolution or generator limits | Inconclusive; fix the apparatus before drawing a path conclusion |

The experiment cannot prove the PPE mechanism by itself. It can falsify an IPv6-offload claim and
narrow the candidate set.

## 8. Prerequisites

1. The D2 owner clears recovery and independently verifies a clean state.
2. The H7-P wrapper reports free; the canonical lock can be acquired for the session.
3. A fresh read-only baseline is captured against the then-current configuration (redacted).
4. The owner authorizes the exact R1 window, topology, command/experiment manifest and abort rules.
5. The isolated topology, independent capture and positive/negative controls pass first.
6. No concurrent timing-sensitive campaign is active.
7. The device is not treated as a clean idle baseline if another project's state is present.
8. An offload-enabled baseline is recorded and verified. If IPv6 offload is off or unavailable, R1 is
   **inconclusive**, not a falsification of the IPv6-offload candidate.

An authorization for another project does not transfer.

## 9. Why not a throughput benchmark

A throughput benchmark can show that the device is fast without showing which path executed the
packets. It does not distinguish the switch, the PPE, the CPU and the measurement apparatus. The R1
differential design produces a falsifiable path claim at lower risk.

## 10. Follow-up

If R1 shows a credible IPv6 hardware-path difference:

- **R2:** compare offload enabled vs disabled with a tested rollback.
- **R3:** observe/program a narrowly scoped IPv6 entry on a recoverable platform only.

If R1 shows no difference, the IPv6-offload candidate is weakened; the next campaign should target
parser limits, QoS/queue or accounting candidates instead.

## 11. Non-claims

No packet is sent in Phase IV-A. No IPv6 hardware acceleration is claimed. No production ER-X
contact, configuration change or register/FOE access is performed.
