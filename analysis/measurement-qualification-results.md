# Off-device measurement qualification results

**Status:** Virtual Ethernet, one kernel. **Not physical Ethernet calibration. Not Raspberry Pi
calibration.** No production device was contacted. Software timestamp accuracy measured here must not
be extrapolated to hardware timestamping.

**Run date:** 2026-12-06
**Command:**

```bash
.venv/bin/python -m forwarding_atlas.cli measurement-qualification --root . --repetitions 3
```

Raw output: [`results/measurement-qualification.json`](results/measurement-qualification.json) and
[`results/measurement-qualification.manifest.json`](results/measurement-qualification.manifest.json).

**Experiment hash:** `c1fddb182b60f969…`
**Result hash:** `f50586db22f1e946…`

---

## 1. Topology

Three isolated namespaces joined by two veth pairs, with the middle one acting as a Linux software
forwarding DUT:

```
fa-*-gen  <--veth-->  fa-*-dut  <--veth-->  fa-*-recv
generator             forwarding            receiver
                      (IPv6 forwarding)
```

IPv6 only, ULA prefixes, per-run random namespace names, all namespaces deleted on exit (verified by a
test that lists namespaces afterwards). Every next hop is a **permanent neighbour entry** with a pinned
MAC, so neighbour discovery is not in the measured path.

The probes are UDP datagrams carrying `(sequence, CLOCK_MONOTONIC send timestamp)`. The receiver
records `CLOCK_MONOTONIC` on arrival. All three namespaces share one kernel clock, which is what makes
one-way delay computable here — **a convenience that does not exist across physical hosts.**

## 2. Baseline: the noise floor

Three repetitions, 100 probes each, 5 ms offered interval, no calibration applied.

| Metric | Value |
|---|---|
| Loss | 0.000, 0.000, 0.000 |
| Median one-way delay | 241 µs, 352 µs, 228 µs |
| Achieved rate | 200 pps (offered 200 pps) |

Zero loss across 300 probes and a few hundred microseconds of median delay on a virtual path. This is
the floor: any effect smaller than a few hundred microseconds is not separable from harness noise here.

## 3. Calibrated controls

Every control introduces a known effect with `netem` on the DUT's egress toward the receiver, then
measures it. A control is *detected* when the measurement shows the effect at the intended magnitude.

| Control | Introduced | Measured | Detected |
|---|---|---|---|
| Delay | 20 ms | +19.91 ms on median one-way delay | **yes** |
| Loss | 10 % | 8.5 % (200 probes) | **yes** |
| Reorder | 25 % (with 10 ms delay) | 6 inversions, 6 % of arrivals | **yes** |
| Duplicate | 10 % | 8 duplicates (100 probes) | **yes** |
| Rate | 200 kbit/s | median spacing 3.118 ms ≈ 320 pps | **yes** |
| Capture overhead | `tcpdump -c 100 -w file` during a baseline run | 9,424-byte capture, 0 % loss, 191 µs median delay | **yes** |

**6 of 6 controls detected.** 1,083 observations, 13.0 s wall time.

The rate control is the sharpest result: the limiter's expected spacing for a 78-byte frame at
200 kbit/s is 3.120 ms; the observed median inter-arrival was 3.118 ms, an agreement of 0.06 %.

## 4. Two harness defects the qualification found

The qualification is worth running precisely because it found real problems. Both were fixed; neither
was papered over.

### 4.1 A 2-second phantom delay from neighbour discovery

The first end-to-end run reported a median one-way delay of **865 ms** with arrivals bunched into a
0.29 ms burst. That is not a delay: it is IPv6 neighbour discovery queueing the first probes while it
resolves the next hop, then releasing them together.

The fix was structural, not statistical: pin MAC addresses and install **permanent** neighbour entries
on both sides of each link. Re-measured median: **175 µs**. Had the first number been reported, every
timing statement downstream would have been wrong by three orders of magnitude.

### 4.2 A rate control that failed for the wrong reason

The first rate control reported "not detected". Inspection showed the limiter was working perfectly
(3.117 ms spacing) and the *criterion* was wrong: it compared maximum inter-arrival against a baseline
recorded at a **different offered interval**, so the configuration change was confounded with the load
change. Additionally, maximum inter-arrival is dominated by scheduler jitter, which is the noisiest
statistic available.

The control was rewritten as a **paired** experiment — the same offered interval run once without and
once with the limiter — and the criterion now compares median spacing against the spacing the
configured rate implies. It then detected the effect at 0.06 % error.

A calibration control that reports a false negative is worse than no control, because it licenses the
claim that the apparatus "cannot see" an effect it actually sees.

## 5. What is characterised

| Property | Characterised? | Note |
|---|---|---|
| Packet generation | yes | offered vs achieved rate at 200 pps |
| Packet capture | yes | live capture produced a valid file; negligible loss at this rate |
| Sequence-number accounting | yes | loss computed on sequence numbers, not counts |
| Packet loss detection | yes | detected a calibrated 10 % loss as 8.5 % |
| Timestamp collection | yes | `CLOCK_MONOTONIC` before send and on arrival |
| Clock selection | yes | one kernel clock shared by all namespaces — **not** a cross-host clock |
| Scheduling jitter | partly | quantified only as the baseline spread and the inter-arrival distribution |
| Offered-load accuracy | yes | 200 pps offered, 200 pps achieved |
| Capture overhead | yes | 0 % loss under capture at 200 pps |
| Repetition variability | yes | 3 baseline repetitions, median delay 228–352 µs |

## 6. What is explicitly **not** established

- **No physical Ethernet result.** veth endpoints have no PHY, no wire, no switch fabric. None of these
  numbers transfer to a physical link.
- **No Raspberry Pi calibration.** No Pi was attached or contacted.
- **No hardware timestamp accuracy.** Only software timestamps exist on this host; the ~200 µs delay is
  a property of a virtual path, not a timestamp resolution.
- **No cross-host one-way delay.** A single kernel clock makes one-way delay trivially computable; a
  physical experiment needs two clocks and a synchronisation budget.
- **No line-rate claim.** 200 pps is deliberate; the harness is not characterised at high rates and the
  host is a KVM guest on virtio.
- **No ER-X result.** The production device was never contacted.

## 7. Consequences for the physical plan

1. **Neighbour discovery must be controlled on the physical path too.** If ND or ARP resolution happens
   inside a measured window, the first packets will show a multi-second artefact. The physical plan
   must pre-populate neighbour state and state that it did.
2. **Paired controls are mandatory.** Comparing a treatment run against a baseline recorded under a
   different configuration is how the rate control first failed. Every physical control must differ
   from its baseline in exactly one dimension.
3. **Medians, not maxima.** Maximum inter-arrival was dominated by scheduler jitter and would have
   hidden the limiter. The physical analysis should report distributions and use medians for effect
   detection.
4. **Software timestamps cap the claims.** With ~200 µs of virtual-path delay and no hardware clock,
   every physical timing claim must be scoped to what software timestamps can support, or the
   measurement host needs a timestamping NIC. That is an owner question in
   [`../docs/equipment-inventory.md`](../docs/equipment-inventory.md).
