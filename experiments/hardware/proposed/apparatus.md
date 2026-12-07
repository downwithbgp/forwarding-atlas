# Future silicon exploration apparatus

**Status:** Design only. No R1–R5 experiment is executed or authorized by this document. R0 remains
deferred under [`../../../research/silicon-discovery/coexistence-assessment.md`](../../../research/silicon-discovery/coexistence-assessment.md).

## 1. Purpose

Define the apparatus needed to discover capabilities beyond the inspected driver behavior without
turning the production ER-X into an expendable test unit. The apparatus reuses existing equipment;
no purchase is authorized.

## 2. Existing equipment

| Resource | Status | Role |
|---|---|---|
| Ubiquiti ER-X, EdgeOS 3.0.1 | Production specimen | Target; not expendable |
| Controller Linux host | Available | Controller, capture, offline analysis |
| Raspberry Pi systems | Subject to owner confirmation | Independent capture/console candidate |
| Storage/analysis host | Available | Offline storage/analysis |
| Existing Ethernet infrastructure | Available | Isolated links; no production probing |
| USB/serial console | Not confirmed | Recovery path candidate |

No additional hardware is purchased. A missing resource limits the experiment rather than being
silently assumed.

## 3. R0–R5 categories

The labels follow the owner assignment. The existing risk tiers in
[`../../../docs/safety/physical-execution-gate.md`](../../../docs/safety/physical-execution-gate.md)
remain authoritative; the mapping is in [`../../../spec/phase3/requirements.md`](../../../spec/phase3/requirements.md)
section 7.

| Tier | Purpose | Mutation | Examples | Gate |
|---|---|---|---|---|
| **R0** | Read-only reconnaissance | None | identity, firmware, interfaces, counters, supported status | Owner authorization, coexistence, command manifest |
| **R1** | Physically isolated traffic-only | Traffic only | controlled packet stimuli on isolated ports, no config change | R0 + isolation + controls + bounded envelope |
| **R2** | Supported configuration intervention | Configuration | offload toggle, route/neighbour/firewall/VLAN change with tested rollback | R1 + maintenance window + backup + named rollback owner |
| **R3** | Experimental hardware-state programming | Register/FOE state | narrowly scoped, validated entry/register change | R2 + separate authorization + recoverable device + independent recovery |
| **R4** | Unknown-field exploration | Undocumented field | single-variable field-class probe | R3 + high-risk gate + expendable/recoverable platform + field-class envelope |
| **R5** | Firmware/driver replacement | Installation | alternative kernel/driver | separate installation/recovery qualification |

**A VLAN is not sufficient isolation** for experiments that use globally shared acceleration
resources. Physical port isolation, independent management and a recovery path are required.

## 4. Reference topologies

### T1 — Single ER-X, isolated port pairs

- `eth0` (direct gmac1) ↔ `eth1` (switch port 1) for the SoC-traversing path.
- `eth2` ↔ `eth3` (both switch ports) for the switch-only control.
- Independent management on a separate port/host.
- Capture at both ends; no production traffic.
- Recovery via serial console or a tested local rollback.

This is the minimum topology for path discrimination. It cannot prove PPE execution alone; it can
falsify a claim if the expected control difference is absent.

### T2 — ER-X plus independent capture host

- Add a Raspberry Pi or the storage/analysis host as an independent capture/control point.
- Hardware/software timestamping must be qualified before timing claims.
- The capture host is not on the production LAN.

### T3 — Dedicated/recoverable ER-X

- A second ER-X or a device that can be treated as expendable.
- Required for R3/R4 experiments that program registers/FOE state.
- No purchase is authorized; if unavailable, the experiment is blocked.

## 5. Instrumentation

- Packet capture at ingress and egress, with known clock relationship.
- Positive control: a packet that must be observed at the expected egress.
- Negative control: a packet that must not appear at a wrong egress.
- CPU/exception observation through supported interfaces only; no unsupported register reads.
- Serial/console recovery independent of the data path.
- Power control only if the owner authorizes it and the recovery plan covers it.

## 6. Experiment envelope template

Every proposed experiment records:

- hypothesis ID and statement;
- tier (R0–R5) and authorization record;
- exact topology and isolation attestation;
- stimuli: packet types, rates, flow counts, durations, byte caps;
- controls: positive/negative, offload/queue/table on/off;
- expected observations under each competing explanation;
- falsification criterion;
- resource budget and abort conditions;
- rollback and recovery steps;
- evidence retention and sanitisation;
- concurrent-campaign status.

An experiment without a falsification criterion is not an experiment.

## 7. Recovery

- Record the baseline configuration hash, boot identity, firmware identity and interface state.
- Keep a tested rollback path and a named rollback owner.
- Do not restore an obsolete configuration over a legitimate external change.
- If recovery state is uncertain, stop and preserve evidence; do not improvise.
- For R3/R4, require a device that can be recovered or treated as expendable.

## 8. What this apparatus does not do

- It does not authorize R1–R5.
- It does not make the production ER-X expendable.
- It does not bypass the coexistence lock or the external D2 recovery gate.
- It does not turn a VLAN into sufficient isolation for shared acceleration resources.
