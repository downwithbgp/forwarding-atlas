# ACL and PPE composition assessment

**Status:** Phase IV-B.1 candidate composition matrix. Offline only; no packet, register or PPE
access.
**Scope:** Whether the switch ACL block can usefully interact with the MT7621 PPE/FOE path. This is
a source-scoped composition map, not a claim of arbitrary internal recirculation.

## 1. Packet-path model

The inspected Phase III/IV-A sources support this logical model:

```text
switch ingress port
    -> switch ACL / VLAN / FDB processing
    -> switch forwarding decision
         -> another switch port (L2 forwarding, no PPE)
         -> CPU/conduit port -> gmac0 -> Frame Engine -> PPE/FOE
              -> PPE-forwarded or exception path
```

- The MT7621 integrated switch can forward L2 frames among its ports without the PPE.
- The CPU/conduit port feeds `gmac0` and the Frame Engine; the PPE consumes frames that reach the
  SoC and uses its own FOE table.
- The switch ACL is per-port-enabled and its action happens **before the FDB lookup**. The RFC text
  states: “the ACL action happens before the FDB lookup.” That is a source claim, not a hardware
  measurement.
- ACL and PPE are separate blocks with separate tables. ACL does not program the FOE table, and the
  PPE does not read the ACL table.

## 2. Composition matrix

| ACL behaviour | Effect on the switch path | Candidate PPE interaction | Evidence |
|---|---|---|---|
| Drop (`ACL_PORT_FW=7`) | Frame is discarded before normal forwarding | Never reaches the PPE | source-defined; no hardware verification |
| CPU trap (`ACL_PORT_FW=6` or `ACL_PORT_EN` to the CPU port) | Frame is sent to the CPU/conduit path | The CPU may receive it; whether it is subsequently PPE-processed depends on software reinjection, not on the ACL | source-defined (RFC); the CPU reason/metadata path is source-derived |
| Destination-port redirect (`ACL_PORT`/`ACL_PORT_EN`) | Frame is switched to the selected port bitmap | Bypasses the PPE for that forwarding decision | source-defined; no hardware verification |
| Priority (`PRI_USER`) | Frame continues with a user priority | Whether the priority survives into the PPE parser/egress queue is unknown | source-defined; utility partially exercises |
| Mirror (`ACL_MIR_EN`) | A copy is sent to the mirror target | Whether PPE-forwarded or exception traffic is mirrored is unknown | source-defined; no execution evidence |
| Counter (`ACL_CNT_EN`/`ACL_CNT_IDX`) | Hit count at the ACL point | Can observe ingress classification before the PPE; readout/ownership unknown | source-defined; utility uses group 2 |
| VLAN/egress-tag action | Frame metadata/tag may change before FDB/egress | If the frame reaches the SoC, the PPE parser may see the changed tag; unknown | source-defined; utility uses egress-tag and MAC/PPPoE actions |
| Rate/trTCM | Metering/policing at the ACL point | Whether it composes with PPE/QoS metering is unknown | utility-implemented; no hardware verification |

## 3. Specific questions

### 3.1 Can switch classification select packets eligible for PPE processing?

Only **indirectly**. An ACL CPU-trap or port-redirect action can change whether a frame reaches the
CPU/conduit path or a particular switch port. The ACL cannot mark a frame as "PPE-eligible" in the
FOE table, and no inspected source shows an ACL→PPE metadata channel. The answer is therefore
**unresolved**, not "yes".

### 3.2 Can service classifications be preserved through PPE processing?

No evidence. The ACL action can set priority or VLAN/tag metadata, but the inspected sources do not
show those fields entering the PPE parser or the FOE entry. A PPE-forwarded frame may be rewritten
from the FOE entry, which could discard switch-side classification. **Unresolved.**

### 3.3 Can hardware service differentiation be applied to PPE-forwarded packets?

Potentially at the switch egress if the packet returns through the switch and the egress QoS/queue
mapping uses the ACL-set priority. That composition is not established. The PPE's own queue/
destination fields are separate. **Unresolved.**

### 3.4 Can ACL observe hardware-forwarded traffic?

An ingress ACL counter can count frames at the ACL point, including frames that later go to the
PPE, if the ACL is evaluated for that path. Whether every PPE-bound frame traverses the ACL block,
and whether the counter is readable without a write-risk table operation, is unknown. Egress
mirroring of PPE-forwarded traffic is also unknown. **Partially plausible, unresolved.**

### 3.5 Can ACL support IPv6 policy steering without per-packet CPU execution?

Within the switch's L2 domain, a masked IPv6 match plus a port/priority/counter action could steer
traffic without CPU execution, **if** the IPv6 offset and rule semantics are as modelled. For L3/
PPE forwarding, there is no evidence that ACL can steer the PPE decision. The honest answer is:
**L2 steering is a hypothesis; L3/PPE steering is unsupported by the inspected sources.**

## 4. Physical path versus logical destination

- `CPU port`, `gmac0`, `PPE`, `FOE` and `switch port` are distinct logical/physical entities in the
  source model.
- A CPU trap is a switch-port destination, not a direct PPE enqueue.
- A PPE-forwarded packet is not proven to recirculate through the switch ACL block.
- No arbitrary internal recirculation, metadata injection or ACL→FOE programming is assumed.

## 5. Verdict

The ACL and PPE are separate substrates. The only defensible composition is indirect: ACL can drop,
trap to CPU, redirect to a switch port, set priority, mirror or count before the FDB lookup; the PPE
then processes whatever reaches the SoC through its own path. There is no evidence of ACL metadata
preservation into the PPE parser, ACL-driven FOE programming, or observation of PPE-forwarded
traffic beyond ingress counters. The composition matrix is a set of candidates and unknowns, not a
verified pipeline.

The first physical experiment should therefore verify **ACL classification alone** with a dedicated
counter, not an ACL/PPE composition. See
[`experiments/hardware/proposed/acl-ipv6-classification.md`](../../experiments/hardware/proposed/acl-ipv6-classification.md).
