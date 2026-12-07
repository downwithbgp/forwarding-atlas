# Hardware QoS feasibility assessment

**Status:** Phase III offline assessment. No QoS experiment is executed. The candidate is C-002 in
[`capability-ledger.yaml`](capability-ledger.yaml).

## 1. Question

Does the MT7621 acceleration subsystem provide useful hardware queue selection, scheduling, shaping,
policing or metering for accelerated flows, and why does the inspected software gate hardware QoS on
MT7623?

## 2. Evidence

| Source | Observation |
|---|---|
| 2018 OpenWrt `424a9ae1` | `NET_MEDIATEK_OFFLOAD` depends on `NET_MEDIATEK_MT7621`; `NET_MEDIATEK_HW_QOS` depends on `NET_MEDIATEK_MT7623`. The FOE IB2 defines `qid`, `fqos`, `dscp`, `port_mg`, `port_ag`. The code sets `qid=1`/`fqos=1` only under `CONFIG_NET_MEDIATEK_HW_QOS`. |
| Vendor `kernel_e50` 4.14.54 | The same Kconfig gate (`NET_MEDIATEK_HW_QOS` depends on `NET_MEDIATEK_MT7623`). The vendor code adds a QTX/QDMA scheduler and queue helper under the same symbol. |
| Upstream V1 | `mtk_foe_entry_set_queue` and IB2 QID/PSE_QOS exist. The entry format is V1 80 B for MT7621/MT7623/MT7622; V2/V3 are MT7981/MT7986 and MT7988 (see `driver-lineages.md` §4.1); MT7629 has no PPE init observed. |
| MediaTek MT7621 product page | Advertises "NAPT+HQoS" / a network accelerator. This is a marketing term, not a block diagram. |

The vendor QTX helper configures:

- `QDMA_TX_SCH_TX` at FE-relative `0x1a14`;
- `QTX_CFG(x) = 0x1800 + x*0x10` and `QTX_SCH(x) = 0x1804 + x*0x10`;
- per-queue weight, reservation, minimum rate/mantissa/exponent and maximum rate/mantissa/exponent.

The vendor code **computes** a masked `reg` value but **writes** `val` in `mtk_ppe_scheduler`. That is
a source-level defect or at least an unexplained write; it must not be used as a trusted primitive.

## 3. Generation discrimination

- **V1 80 B** covers MT7621/MT7623/MT7622. The 2018 and vendor Kconfigs enable IPv4 offload for
  MT7621 but gate QoS on MT7623.
- **V2 96 B** covers MT7981/MT7986; **V3 128 B** covers MT7988. MT7629 has no PPE init in the
  inspected driver. Their QoS fields are not MT7621 evidence.
- The MT7621 and MT7623 share `offload_version 1` and the V1 80-byte format upstream. Sharing a
  format does not prove sharing a queue block.

## 4. Queue selection is not full QoS

| Function | Evidence | Status on MT7621 |
|---|---|---|
| Queue ID / PSE QoS selection | FOE `qid`, `fqos` | Potentially dormant; gated |
| DSCP remarking | FOE `dscp` | Present but unused; effect unknown |
| Meter group | FOE `port_mg`, `mlen`/`alen` | Present but unused |
| Accounting group | FOE `port_ag`, AC_BASE/MIB | Present but gated/unclear |
| Scheduling / shaping | QTX weight/min/max, `QDMA_TX_SCH_TX` | Source-derived; MT7621 unknown |
| Policing / metering | `pcpl`, `mlen`, `alen`, meter group | Not established |
| Full HQoS | Marketing term | Not established |

The narrowest testable primitive is **per-flow queue selection** (`qid`/`fqos`), not full QoS.

## 5. Competing explanations for the MT7623 gate

1. MT7621 lacks the queueing hardware.
2. The hardware exists but the MT7621 port was never completed.
3. MT7621 uses a different queueing architecture (switch/PSE instead of QDMA).
4. The code is shared with MT7623 and dead on MT7621.
5. A known silicon defect or erratum.
6. Vendor policy or product segmentation.

The sources do not decide. The gate is consistent across the 2018 OpenWrt import and the vendor
4.14.54 tree, which raises the prior for a real limitation but does not prove it.

## 6. Risks

- **Source defect:** the QTX scheduler write may clobber the other scheduler half.
- **Priority inversion / starvation:** a wrong queue mapping can starve production traffic.
- **IPv6 coexistence:** enabling QoS may change IPv6 offload eligibility or exception behavior.
- **Switch interaction:** the embedded switch has its own queues; a PPE queue selection may not be
  the end-to-end scheduling decision.
- **EdgeOS exposure:** no EdgeOS configuration was inspected; the path may be disabled or replaced.

## 7. Verification plan (future, not executed)

1. Pin the MT7623 QoS source and compare QDMA/QTX registers with the MT7621 map.
2. Build an offline model of queue selection and the QTX scheduler; test it against the vendor source.
3. If a dedicated/recoverable device is authorized, run a **single-variable** R3 experiment:
   - one flow class, one queue-ID change;
   - positive control: a known queue/priority effect;
   - negative control: unchanged mapping;
   - independent egress capture and CPU/exception observation;
   - bounded rate, flow count and duration;
   - rollback to the baseline.
4. Do not combine QoS with IPv6, tunneling or table-capacity changes in the first experiment.

## 8. Verdict

**Queue selection:** plausible but unproven; `potentially_dormant`/`applicability_uncertain`.
**Scheduling/shaping/policing:** not established on MT7621.
**Full hardware QoS:** not supported by the inspected evidence.

No production QoS change is proposed. The first step is source/register comparison, not a router
configuration change.
