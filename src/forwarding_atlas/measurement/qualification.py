"""Off-device measurement qualification: does the framework detect what it is told to detect?

The harness is only useful if it can *see* an effect that was deliberately introduced. This module
runs a baseline, then a series of calibrated controls, and records whether each control was detected
at the magnitude it was applied.

Nothing here is physical evidence. The link is virtual Ethernet on one kernel, so:

* the delay, loss and reorder figures are properties of the virtual path and the kernel, not of any
  physical NIC, PHY or switch fabric;
* all namespaces share one ``CLOCK_MONOTONIC``, which makes a one-way delay computable here without
  clock synchronisation — a convenience that does **not** exist across physical hosts;
* software timestamp accuracy measured this way must not be extrapolated to hardware timestamping.

Results are reported per control with an explicit expectation and an explicit verdict, including
"not detected" when that is what happened.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from ..manifest import build_run_manifest, stable_hash, write_json
from .harness import MeasurementHarness, environment

# Ports are per-trial so concurrent or repeated runs cannot overwrite each other's records.
BASE_PORT = 9100


def _trial(harness: MeasurementHarness, index: int, count: int, interval_ms: float, timeout_s: float) -> dict[str, Any]:
    return harness.run_trial(count=count, interval_ms=interval_ms, port=BASE_PORT + index, timeout_s=timeout_s)


def _verdict(observed: float, expected: float, tolerance: float) -> tuple[bool, float]:
    difference = observed - expected
    return abs(difference) <= tolerance, difference


def run_all(root: str | Path = ".", *, repetitions: int = 3) -> dict[str, Any]:
    repo = Path(root).resolve()
    controls: list[dict[str, Any]] = []
    started = time.time()

    with MeasurementHarness() as harness:
        # -- baseline: the noise floor, repeated to expose variability -------------------------
        baseline_trials = [
            _trial(harness, index, count=100, interval_ms=5.0, timeout_s=3.0) for index in range(repetitions)
        ]
        baseline_loss = [item["loss_ratio"] for item in baseline_trials]
        baseline_owd = [item["one_way_ns"]["median"] for item in baseline_trials if item["one_way_ns"].get("count")]
        baseline = {
            "trial": "baseline",
            "description": "no calibration applied; establishes the noise floor",
            "repetitions": repetitions,
            "loss_ratio": baseline_loss,
            "loss_ratio_max": max(baseline_loss) if baseline_loss else None,
            "one_way_ns_median": baseline_owd,
            "one_way_ns_median_min": min(baseline_owd) if baseline_owd else None,
            "one_way_ns_median_max": max(baseline_owd) if baseline_owd else None,
            "sent": baseline_trials[0]["sent"],
            "received": baseline_trials[0]["received"],
            "achieved_rate_pps": [item["achieved_rate_pps"] for item in baseline_trials],
            "trials": baseline_trials,
        }
        baseline_median_owd = baseline_owd[len(baseline_owd) // 2] if baseline_owd else 0.0
        index = repetitions

        # -- control: introduced delay ---------------------------------------------------------
        delay_ms = 20
        harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, delay_ms=delay_ms)
        delayed = _trial(harness, index, count=100, interval_ms=5.0, timeout_s=3.0)
        index += 1
        harness.clear_netem(harness.layout.dut, harness.layout.dut_recv_if)
        measured_owd = delayed["one_way_ns"].get("median")
        if measured_owd is None:
            delay_detected, delay_delta = False, None
        else:
            delay_delta = measured_owd - baseline_median_owd
            delay_detected = delay_delta >= 0.7 * delay_ms * 1_000_000
        controls.append(
            {
                "trial": "delay",
                "description": f"netem delay {delay_ms}ms on the DUT's egress toward the receiver",
                "introduced": {"delay_ms": delay_ms},
                "observed_owd_median_ns": measured_owd,
                "expected_delta_ns": delay_ms * 1_000_000,
                "observed_delta_ns": delay_delta,
                "detected": delay_detected,
                "criterion": "observed median one-way delay rises by at least 70% of the introduced delay",
                "result": delayed,
            }
        )

        # -- control: introduced loss ----------------------------------------------------------
        loss_pct = 10.0
        harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, loss_pct=loss_pct)
        lossy = _trial(harness, index, count=200, interval_ms=5.0, timeout_s=4.0)
        index += 1
        harness.clear_netem(harness.layout.dut, harness.layout.dut_recv_if)
        # Binomial tolerance: n=200 at p=0.10 has a standard deviation of about 0.021, so 0.06 is
        # roughly three standard deviations and will not fire on ordinary sampling noise.
        loss_detected, loss_delta = _verdict(lossy["loss_ratio"], loss_pct / 100.0, 0.06)
        controls.append(
            {
                "trial": "loss",
                "description": f"netem loss {loss_pct}% on the DUT's egress toward the receiver",
                "introduced": {"loss_pct": loss_pct},
                "observed_loss_ratio": lossy["loss_ratio"],
                "expected_loss_ratio": loss_pct / 100.0,
                "observed_delta": loss_delta,
                "detected": loss_detected,
                "criterion": "observed loss ratio within 0.06 of the introduced loss",
                "result": lossy,
            }
        )

        # -- control: introduced reordering ----------------------------------------------------
        reorder_pct = 25.0
        harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, delay_ms=10, reorder_pct=reorder_pct)
        reordered = _trial(harness, index, count=100, interval_ms=5.0, timeout_s=3.0)
        index += 1
        harness.clear_netem(harness.layout.dut, harness.layout.dut_recv_if)
        controls.append(
            {
                "trial": "reorder",
                "description": f"netem delay 10ms with reorder {reorder_pct}%",
                "introduced": {"reorder_pct": reorder_pct, "delay_ms": 10},
                "observed_reorder_ratio": reordered["reorder_ratio"],
                "observed_reordered_packets": reordered["reordered"],
                "detected": reordered["reordered"] > 0,
                "criterion": "at least one arrival-order inversion is observed",
                "result": reordered,
            }
        )

        # -- control: introduced duplication ---------------------------------------------------
        duplicate_pct = 10.0
        harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, duplicate_pct=duplicate_pct)
        duplicated = _trial(harness, index, count=100, interval_ms=5.0, timeout_s=3.0)
        index += 1
        harness.clear_netem(harness.layout.dut, harness.layout.dut_recv_if)
        controls.append(
            {
                "trial": "duplicate",
                "description": f"netem duplicate {duplicate_pct}%",
                "introduced": {"duplicate_pct": duplicate_pct},
                "observed_duplicated": duplicated["duplicated"],
                "expected_duplicated": round(duplicate_pct / 100.0 * duplicated["sent"], 1),
                "detected": duplicated["duplicated"] > 0,
                "criterion": "at least one duplicated sequence number is observed",
                "result": duplicated,
            }
        )

        # -- control: introduced rate limitation -----------------------------------------------
        # Paired control: the same offered interval is run once without and once with the limiter.
        # Comparing against the 5 ms baseline instead would confound the configuration change with
        # the offered load, which is exactly the mistake the first version of this control made.
        rate = "200kbit"
        offered_interval_ms = 1.0
        unthrottled_fast = _trial(harness, index, count=200, interval_ms=offered_interval_ms, timeout_s=6.0)
        index += 1
        harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, rate=rate)
        throttled = _trial(harness, index, count=200, interval_ms=offered_interval_ms, timeout_s=6.0)
        index += 1
        harness.clear_netem(harness.layout.dut, harness.layout.dut_recv_if)
        # The spacing a working limiter must impose: one 78-byte frame (IPv6 40 + UDP 8 + payload 16 +
        # Ethernet framing 14) at 200 kbit/s.
        expected_spacing_ns = 78 * 8 / 200_000 * 1e9
        unthrottled_spacing = unthrottled_fast["inter_arrival_ns"].get("median", 0) or 0
        throttled_spacing = throttled["inter_arrival_ns"].get("median", 0) or 0
        rate_detected = throttled_spacing >= 0.5 * expected_spacing_ns and throttled_spacing > 2 * unthrottled_spacing
        controls.append(
            {
                "trial": "rate",
                "description": f"netem rate {rate} with the same offered interval as its control",
                "introduced": {"rate": rate, "offered_interval_ms": offered_interval_ms},
                "expected_spacing_ns": expected_spacing_ns,
                "unthrottled_median_inter_arrival_ns": unthrottled_spacing,
                "observed_median_inter_arrival_ns": throttled_spacing,
                "observed_rate_pps": throttled["observed_rate_pps"],
                "unthrottled_control": unthrottled_fast,
                "detected": rate_detected,
                "criterion": (
                    "median arrival spacing reaches at least half the spacing implied by the "
                    "configured rate, and more than twice the unthrottled spacing at the same "
                    "offered interval"
                ),
                "result": throttled,
            }
        )

        # -- capture overhead: same load, with a live capture on the DUT egress ----------------
        import subprocess

        capture_path = f"/tmp/{harness.layout.tag}-capture.pcap"
        capture = subprocess.Popen(
            harness.prefix
            + [
                "ip",
                "netns",
                "exec",
                harness.layout.dut,
                "tcpdump",
                "-i",
                harness.layout.dut_recv_if,
                "-c",
                "100",
                "-w",
                capture_path,
                "-q",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(0.3)
        under_capture = _trial(harness, index, count=100, interval_ms=5.0, timeout_s=3.0)
        index += 1
        try:
            capture.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            capture.kill()
            capture.communicate()
        capture_bytes = 0
        try:
            capture_bytes = Path(capture_path).stat().st_size
            Path(capture_path).unlink()
        except OSError:
            pass
        controls.append(
            {
                "trial": "capture_overhead",
                "description": "the baseline load with tcpdump capturing on the DUT egress",
                "introduced": {"capture": "tcpdump -c 100 -w <file>"},
                "observed_loss_ratio": under_capture["loss_ratio"],
                "observed_owd_median_ns": under_capture["one_way_ns"].get("median"),
                "baseline_owd_median_ns": baseline_median_owd,
                "capture_file_bytes": capture_bytes,
                "detected": capture_bytes > 0,
                "criterion": "the capture produced a non-empty file, so the probe traffic was observable",
                "result": under_capture,
            }
        )

        setup_log = harness.setup_log

    detected = sum(1 for item in controls if item["detected"])
    summary: dict[str, Any] = {
        "schema_version": "0.1.0",
        "scenario_id": "measurement-qualification",
        "status": "completed",
        "description": "Off-device measurement qualification with calibrated controls",
        "scope": {
            "link_type": "virtual Ethernet (veth) inside one Linux kernel",
            "physical_ethernet": False,
            "hardware_timestamping": False,
            "rss_or_physical_calibration": False,
            "statement": (
                "Virtual Ethernet results only. Not physical Ethernet calibration, not Raspberry Pi "
                "calibration, and software timestamp accuracy here must not be extrapolated to "
                "hardware timestamping."
            ),
        },
        "environment": environment(),
        "setup_log": setup_log,
        "baseline": baseline,
        "controls": controls,
        "controls_total": len(controls),
        "controls_detected": detected,
        "all_controls_detected": detected == len(controls),
        "elapsed_seconds": round(time.time() - started, 3),
        "observation_count": sum(item["result"]["received"] for item in controls)
        + sum(item["received"] for item in baseline_trials),
        "unknown_count": 0,
    }
    experiment = {
        "id": "measurement-qualification",
        "hash": stable_hash(
            {
                "controls": [{"trial": item["trial"], "detected": item["detected"]} for item in controls],
                "repetitions": repetitions,
                "baseline_loss": baseline_loss,
            }
        ),
        "candidate_pool_id": "not-applicable: measurement harness",
        "learner": "not-applicable: no learner involved",
    }
    manifest = build_run_manifest(
        run_id="measurement-qualification-0",
        experiment=experiment,
        seed=0,
        result=summary,
        host_label="redacted",
        cwd=repo,
    )
    summary["manifest"] = manifest
    out = repo / "analysis" / "results"
    write_json(out / "measurement-qualification.json", summary)
    write_json(out / "measurement-qualification.manifest.json", manifest)
    return summary


if __name__ == "__main__":  # pragma: no cover
    import json
    import sys

    print(json.dumps(run_all(Path("."))["controls_detected"], indent=2))
    sys.exit(0)
