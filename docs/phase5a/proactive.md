# Proactive IPv6 forwarding feasibility

## What the upstream rework changed

Linux commit `c4f033d9e03e99fb024b2300d61e099aa7646bb7` ("net: ethernet:
mtk_eth_soc: rework hardware flow table management") states:

- the hardware was designed to detect flows and create flow entries itself;
- software primarily supplies egress routing information;
- hardware maintains the most active flow when hash collisions occur;
- hardware only keeps offloading entries with at least 30 packets per second;
- the CPU checks a matching unbound flow at most once per 100 ms;
- the rework stops creating hardware entries directly and prepares for
  on-demand L4/bridge offload.

The implementation matches this: `mtk_ppe_check_skb` is called on
`MTK_PPE_CPU_REASON_HIT_UNBIND_RATE_REACHED`; `__mtk_ppe_check_skb` matches a software
flow entry against the hardware entry's lookup-key prefix and commits the action data
to that same hardware entry. `mtk_foe_entry_prepare` prepares software action/state
data; it no longer allocates the hardware slot.

## Four models

| Model | Description | Shipping/upstream status | IPv6 implication |
|---|---|---|---|
| 1 | Fully proactive hardware entry creation | Old upstream approach; abandoned in `c4f033d9` | Conflicts with hardware flow detection, collision ownership and rate-based binding; high risk |
| 2 | Precomputed software forwarding intent, hardware-triggered binding | Not implemented in shipping; compatible with `c4f033d9` | Promising: precompute L2/action/queue/policy, let hardware create keys and trigger binding |
| 3 | Hardware-managed lookup-key creation with software-supplied actions | Shipping HNAT v2 and modern upstream | Strongest current model; the CPU must preserve hardware keys, not write them |
| 4 | Conventional reactive connection-tracking offload | EdgeOS control path / generic conntrack | Works but retains per-flow software state and CPU binding overhead |

## Constraints

- **Flow activity:** hardware binds/keeps offload only above its minimum rate
  (30 pps in the upstream description). A proactive entry with no activity may be
  aged, ignored or never bound.
- **Hash collisions:** the hardware chooses and maintains the most active flow in a
  collision set; a software-preferred entry cannot be assumed to win.
- **Entry selection:** the hardware supplies the index; software does not choose a
  free slot. Direct table writes can race hardware selection and aging.
- **Binding thresholds:** `HIT_UNBIND_RATE_REACH` is the normal CPU bind trigger.
  Pre-binding every candidate contradicts the hardware design.
- **Aging:** hardware timestamps and aging own the lifecycle; software must not
  overwrite timestamp/state blindly.
- **CPU overhead:** the 100 ms per-hash check limit exists to bound CPU work.
  Per-packet software lookup defeats the purpose.
- **Cache ownership:** the hardware/CPU DMA cache rules and `dma_wmb`/cache-clear
  sequences must be respected; a naive userspace table writer is unsafe.
- **Software bookkeeping:** `struct mtk_flow_entry`, hash lists, cookie matching and
  the `0xffff` sentinel are part of the ownership model.
- **Correctness:** a direct entry must preserve the hardware lookup key and supply only
  the action fields; otherwise NAT/route semantics and collision handling break.

## Assessment

Fully proactive hardware entry creation (model 1) is not the strongest path. The
shipping implementation and the upstream rework both rely on hardware-created keys.
The strongest model is **3**, with **2** as the incremental proactive extension:

- For IPv6, model 3 means: verify the hardware-owned 3T/5T keys, preserve
  `sport`/`dport`/`prot`, and correct only CPU-owned action/L2 fields.
- Model 2 can precompute per-service/per-tenant L2/action/queue policy and attach it
  to a software flow entry; hardware creates the key and triggers binding. This is a
  plausible way to realize proactive IPv6 service intent without a hardware table
  writer.
- Model 1 should not be pursued without evidence that the hardware honors static
  entries and does not overwrite/age them.

## Recommendation

Do not implement a direct FOE table writer. First verify the hardware-owned key model
(see `physical-verification.md`). If confirmed, pursue model 3 correctness and model 2
precomputed intent; treat model 1 as unproven and high-risk.
