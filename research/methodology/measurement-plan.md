# Measurement uncertainty and calibration plan

**Status:** plan only. No calibration result is reported. No nanosecond or microsecond accuracy is
claimed. The purpose of this document is to make the conditions under which a timing claim would be
credible explicit before any physical experiment.

## 1. Measurement model

For a packet observed at a receiver, the measured latency can be decomposed as:

```text
T_measured = T_serialization
           + T_device_queueing
           + T_device_forwarding
           + T_link_propagation
           + T_receiver_stack
           + T_timestamp_error
           + T_clock_offset_drift
           + T_capture_loss_effect
```

Only `T_device_forwarding` and `T_device_queueing` are device-attributable. The other terms are
apparatus or path terms and must be measured, cancelled or bounded.

A path-class inference based on a latency difference is only credible if the difference is larger
than the combined uncertainty of the non-device terms and if the competing explanations predict
different signatures.

## 2. Calibration hierarchy

### C0 — Inventory and freeze

Record:

- host, kernel, CPU, memory, virtualisation;
- NIC model, driver, firmware, offload state, timestamping capabilities;
- link speed, duplex, MTU, cable/PHY;
- clock source and synchronisation state;
- capture tool, buffer size, filter, drop counters;
- generator tool, rate control, packet construction;
- DUT identity/configuration (only in an authorized physical phase);
- exact commands and versions in the run manifest.

### C1 — Timestamp resolution and offset

- Same-host loopback or direct-link experiment.
- Send timestamped packets at a low rate; measure the distribution of observed timestamps.
- Report the smallest resolvable difference, the quantization step, and the offset between
  user-space and kernel timestamps.
- If using two hosts, measure clock offset and drift with NTP/PTP; do not assume they are zero.

### C2 — Generator and receiver capacity

- Direct-link/bypass baseline without the DUT.
- Sweep offered rate and frame size.
- Measure achieved rate, loss, reordering and CPU load.
- Identify the rate at which the apparatus, not the DUT, becomes the bottleneck.
- Record the maximum rate at which the apparatus is demonstrably loss-free for the tested packet
  size.

### C3 — Capture loss

- Use a sequence-numbered stream.
- Compare sender count, receiver count, capture count and capture drop counters.
- Report loss rate with confidence interval.
- A capture configuration that loses packets is not a valid observer for drop inference.

### C4 — Host scheduling jitter

- Measure packet timing under idle, busy and CPU-isolated conditions.
- Report the distribution, not just the mean.
- Use CPU affinity, real-time priority or busy-poll only if the effect is measured and recorded.
- Do not compare a real-time-priority run with a default run without treating the scheduling change
  as a variable.

### C5 — NIC offload and interrupt coalescing

- Record `ethtool -k`, `ethtool -c`, `ethtool -T` and relevant driver settings.
- Run paired on/off conditions where the setting can be changed.
- Treat GRO/LRO as a packet-shape confounder, not a forwarding-path signal.
- Disabling offloads can change timing; the change is part of the measurement condition.

### C6 — Serialization

Ethernet serialization time at 1 Gbps, including preamble (8 B) and inter-frame gap (12 B):

| Frame bytes | Wire bytes | Time at 1 Gbps |
|---:|---:|---:|
| 64 | 84 | 0.672 µs |
| 128 | 148 | 1.184 µs |
| 256 | 276 | 2.208 µs |
| 512 | 532 | 4.256 µs |
| 1024 | 1044 | 8.352 µs |
| 1518 | 1538 | 12.304 µs |
| 9000 | 9020 | 72.160 µs |

At 2.5 Gbps, divide by 2.5; at 10 Gbps, divide by 10. These values are approximate and assume a
single frame with no pauses. They show why frame-size matching is mandatory: a 64 B vs 1518 B
comparison has an ~11.6 µs serialization difference before any device effect.

### C7 — Clock drift

- Same-host loopback: clock offset cancels, but host scheduling remains.
- Two-host: measure offset/drift over the run; NTP is coarse; PTP with hardware timestamping is
  required for sub-microsecond claims.
- Report the drift model and residual, not just "synchronised".

## 3. Uncertainty budget

| Source | Type | How measured / bounded | Reporting |
|---|---|---|---|
| Timestamp quantization | Systematic | C1 resolution test | Resolution step and half-step bound |
| Clock offset | Systematic | NTP/PTP offset measurement | Offset ± uncertainty |
| Clock drift | Systematic/time-varying | Repeated offset measurements | Drift rate and residual |
| Host scheduling | Random + systematic | C4 distribution under load | ECDF/quantiles, not mean only |
| NIC offload | Systematic | C5 paired on/off | Separate conditions; record setting |
| Capture loss | Random | C3 sequence accounting | Loss rate with CI |
| Serialization | Known | Frame size/link rate | Computed term, small model error |
| Cable/PHY | Systematic | Link state/duplex/MTU | Recorded; exclude bad links |
| Generator rate | Systematic | C2 calibration | Achieved rate vs requested |
| Thermal/power state | Systematic/time-varying | Monitor where available | Record; repeat if drift |
| DUT queueing | Part of phenomenon | Load sweep | Model separately from forwarding path |
| Observer effect | Systematic | Instrumentation on/off | Bound and report |

A combined uncertainty is reported only when the terms are commensurable and their distributions are
known. Otherwise the dominant term is reported and the result is labelled unresolved.

## 4. Statistical plan

### 4.1 Latency

- Report median, p95, p99 and the ECDF; do not report only the mean.
- Use paired comparisons where the same packet sizes/rates are run on bypass and DUT paths.
- Use bootstrap confidence intervals for quantiles.
- Use a non-parametric paired test (Wilcoxon signed-rank or permutation) when assumptions are
  uncertain.
- Report effect size (median difference or Cliff's delta), not only a p-value.

### 4.2 Path classes

- Report a contingency table with exact confidence intervals.
- Use Fisher's exact test or a permutation test for small samples.
- A path-class change is not established by a single packet; require a pre-declared minimum
  replication and control pass.

### 4.3 Timeouts and capacity

- Treat idle timeout as interval-censored: the transition occurs between the last active and first
  post-idle observation.
- Use survival analysis (Kaplan-Meier or parametric) where appropriate; report an interval, not a
  false point.
- For capacity, use change-point or segmented regression; report the uncertainty interval and the
  tested range.

### 4.4 Learning experiments

- Report exact recovery rate, ambiguity-set size, held-out accuracy and status per seed.
- Do not average away a misspecification failure; report it.
- Use a pre-declared query budget and held-out sequence generator.

### 4.5 Multiplicity and stopping

- Pre-register the primary comparisons for each experiment.
- Correct for multiple comparisons (Holm-Bonferroni or FDR) for exploratory families.
- Do not stop early because the result looks significant; use a pre-declared sequential design or
  report the stopping rule.
- Randomise run order to separate time drift from condition effects.

## 5. Accuracy language

| Claim | Minimum evidence |
|---|---|
| "The device is faster" | Paired bypass/DUT comparison with calibrated uncertainty and controls |
| "The difference is X µs" | Hardware timestamping or a same-host design with measured resolution; uncertainty interval |
| "The flow expires after X seconds" | Interval-censored observations across a range; not a single transition |
| "The table holds N flows" | Sweep with boundary resolution; report interval/lower bound |
| "The packet took the PPE" | Independent path-discriminating evidence, not latency alone |
| "The device is unidentifiable" | A formal observation-equivalence argument or a measured resolution limit |

A result that does not meet the minimum evidence is reported as **exploratory**, **unresolved** or
**ambiguous**, not as a measured fact.

## 6. Device versus measurement-host limits

The following procedure distinguishes them:

1. Measure the bypass/direct-link baseline at the same frame size and rate.
2. Measure the DUT path.
3. If the DUT curve matches the bypass curve at the apparent limit, the apparatus is the likely
   bottleneck.
4. Sweep CPU affinity, capture on/off and generator settings to see whether the limit moves with the
   host.
5. Use Track B counters (if available) to see whether the device is saturated while the host is not.
6. Report both curves and the inference, not just the DUT number.

## 7. Calibration records

Each calibration run produces:

- a run manifest with code commit, host/NIC inventory, settings and seed;
- raw timestamp/sequence files or their hashes;
- a calibration report with the measured resolution, loss, jitter and uncertainty;
- a link to the experiment that uses the calibration.

Calibration records are versioned with the repository. Large raw captures may live outside the
repository if the manifest records their hash and location; production data is never included.

## 8. What this plan does not do

- It does not calibrate the development host; it specifies how to calibrate it.
- It does not assume Pi 4 hardware timestamping.
- It does not claim that a latency difference proves a hardware path.
- It does not replace the physical-execution gate.
