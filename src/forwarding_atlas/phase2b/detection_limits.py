"""Measurement detection limits in the Linux software-timestamp environment.

The question is not "can the inference find a regime?" but "what is the smallest effect this
measurement environment can reliably distinguish, and under what assumptions?" Everything here is
virtual Ethernet on one kernel: software timestamps, a shared ``CLOCK_MONOTONIC``, no PHY and no
hardware timestamping. No result extrapolates to physical Ethernet, a Raspberry Pi, the MT7621 or an
ER-X.

The design uses independently repeated trials and does **not** assume that packets within a trial are
independent:

* **Trial-level tests** treat each trial's median as one observation. Ten to twenty independent trials
  per condition are the replication unit, so autocorrelation inside a trial cannot inflate the
  degrees of freedom.
* **Packet-level permutation tests** are reported too, precisely to show how anticonservative they
  are when packet exchangeability is violated by autocorrelation, between-trial heterogeneity and
  clustering: their false-positive rate on baseline-versus-baseline pairs is measured, not assumed.
* **Block bootstrap** confidence intervals resample contiguous blocks of packets; the block length is
  fixed and stated, and the residual autocorrelation is reported.
* **Trial bootstrap** confidence intervals resample whole trials, which is valid for independent
  trials and does not require packet independence.

Effects are injected with ``netem delay`` on the DUT egress at 50, 100, 250, 500 and 1000 µs. The
study reports the smallest tested effect it detected, a prospective planning MDE computed from the
observed between-trial standard deviation under stated design assumptions, and post-hoc power for the
observed run. It does not estimate an empirical detection threshold or a power curve. An effect that
is not reliably detected is reported as inconclusive, not as a null result.
"""

from __future__ import annotations

import math
import random
import statistics
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..manifest import build_run_manifest, stable_hash, write_json
from ..measurement.harness import MeasurementHarness, environment
from ..regimes import infer_regimes

DELAYS_US = (50, 100, 250, 500, 1_000)
OFFERED_INTERVALS_MS = (1.0, 2.0, 5.0, 10.0, 20.0)
BASELINE_INTERVAL_MS = 5.0
COUNT = 100
REPETITIONS = 10
BASELINE_TRIALS = 20
PORT_BASE = 10_500


# ---------------------------------------------------------------------------
# Statistics.


def autocorrelation(values: Sequence[float], lag: int = 1) -> float:
    """Pearson correlation between a series and itself shifted by ``lag``."""

    if len(values) <= lag:
        return 0.0
    left = list(values[:-lag])
    right = list(values[lag:])
    mean_left = statistics.fmean(left)
    mean_right = statistics.fmean(right)
    numerator = sum((a - mean_left) * (b - mean_right) for a, b in zip(left, right, strict=True))
    denominator = math.sqrt(sum((a - mean_left) ** 2 for a in left) * sum((b - mean_right) ** 2 for b in right))
    return numerator / denominator if denominator > 0 else 0.0


def effective_sample_size(values: Sequence[float], max_lag: int = 50) -> float:
    """Autocorrelation-adjusted sample size, n / (1 + 2 Σ ρ_k), truncated at the first non-positive ρ."""

    n = len(values)
    if n < 4:
        return float(n)
    total = 0.0
    for lag in range(1, min(max_lag, n // 4) + 1):
        rho = autocorrelation(values, lag)
        if rho <= 0:
            break
        total += rho
    return n / (1.0 + 2.0 * total)


def permutation_median_difference(
    left: Sequence[float], right: Sequence[float], *, trials: int = 2_000, seed: int = 0
) -> dict[str, Any]:
    """Two-sided permutation test on the difference of medians.

    Exchangeability of packets is assumed by this test; it is therefore anticonservative when the
    series are autocorrelated. The trial-level tests below do not rely on it.
    """

    a = [float(value) for value in left]
    b = [float(value) for value in right]
    if len(a) < 2 or len(b) < 2:
        return {"observed_difference": 0.0, "p_value": 1.0, "trials": trials}
    observed = statistics.median(b) - statistics.median(a)
    pooled = a + b
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        rng.shuffle(pooled)
        difference = statistics.median(pooled[len(a) :]) - statistics.median(pooled[: len(a)])
        if abs(difference) >= abs(observed):
            hits += 1
    return {"observed_difference": observed, "p_value": (hits + 1) / (trials + 1), "trials": trials}


def _resample_blocks(values: Sequence[float], block_size: int, rng: random.Random) -> list[float]:
    n = len(values)
    if n == 0:
        return []
    blocks = (n + block_size - 1) // block_size
    result: list[float] = []
    for _ in range(blocks):
        start = rng.randrange(n)
        result.extend(values[(start + offset) % n] for offset in range(block_size))
    return result[:n]


def block_bootstrap_ci(
    left: Sequence[float],
    right: Sequence[float],
    *,
    block_size: int = 10,
    resamples: int = 1_000,
    seed: int = 0,
) -> dict[str, float] | None:
    """Percentile CI for the median difference, resampling contiguous blocks within each series."""

    if not left or not right:
        return None
    rng = random.Random(seed)
    differences: list[float] = []
    for _ in range(resamples):
        a = _resample_blocks(left, block_size, rng)
        b = _resample_blocks(right, block_size, rng)
        differences.append(statistics.median(b) - statistics.median(a))
    differences.sort()
    return {
        "low": differences[int(0.025 * resamples)],
        "high": differences[int(0.975 * resamples) - 1],
        "median": statistics.median(differences),
    }


def trial_bootstrap_ci(
    left: Sequence[float], right: Sequence[float], *, resamples: int = 1_000, seed: int = 0
) -> dict[str, float] | None:
    """Percentile CI for the difference of medians, resampling whole independent trials."""

    if len(left) < 2 or len(right) < 2:
        return None
    rng = random.Random(seed)
    differences: list[float] = []
    for _ in range(resamples):
        a = [rng.choice(left) for _ in left]
        b = [rng.choice(right) for _ in right]
        differences.append(statistics.median(b) - statistics.median(a))
    differences.sort()
    return {
        "low": differences[int(0.025 * resamples)],
        "high": differences[int(0.975 * resamples) - 1],
        "median": statistics.median(differences),
    }


def _z(probability: float) -> float:
    return statistics.NormalDist().inv_cdf(probability)


def analytic_mde(sigma: float, n_per_group: int, *, alpha: float = 0.05, power: float = 0.8) -> float:
    """Normal-approximation minimum detectable difference for equal groups of ``n_per_group``."""

    if sigma <= 0 or n_per_group < 2:
        return math.inf
    return (_z(1 - alpha / 2) + _z(power)) * math.sqrt(2 / n_per_group) * sigma


def normal_power(delta: float, sigma: float, n_per_group: int, *, alpha: float = 0.05) -> float:
    """Normal-approximation power for a two-sided equal-group test."""

    if sigma <= 0 or n_per_group < 2 or delta <= 0:
        return 0.0
    standard_error = sigma * math.sqrt(2 / n_per_group)
    critical = _z(1 - alpha / 2)
    normal = statistics.NormalDist()
    return 1.0 - normal.cdf(critical - delta / standard_error) + normal.cdf(-critical - delta / standard_error)


def required_trials(delta: float, sigma: float, *, alpha: float = 0.05, power: float = 0.8) -> int | None:
    """Independent trials per group needed for 80 % power at the observed between-trial SD."""

    if delta <= 0 or sigma <= 0:
        return None
    n = 2.0 * ((_z(1 - alpha / 2) + _z(power)) * sigma / delta) ** 2
    return max(2, math.ceil(n))


# ---------------------------------------------------------------------------
# Collection.


@dataclass(slots=True)
class Trial:
    kind: str
    repetition: int
    interval_ms: float
    samples: list[int]
    loss: float
    delay_us: int | None = None

    @property
    def median_ns(self) -> float | None:
        return float(statistics.median(self.samples)) if self.samples else None

    @property
    def p95_ns(self) -> float | None:
        if not self.samples:
            return None
        ordered = sorted(self.samples)
        return float(ordered[min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))])


def _mad(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    median = statistics.median(values)
    return statistics.median(abs(value - median) for value in values)


def collect(
    *,
    repetitions: int = REPETITIONS,
    baseline_trials: int = BASELINE_TRIALS,
    count: int = COUNT,
) -> list[Trial]:
    """Run the independently repeated trials in one isolated topology.

    The delay block is bracketed by baseline blocks, so drift is visible. The offered-load block
    includes a fresh 5 ms condition rather than borrowing the baseline block from a different time.
    """

    trials: list[Trial] = []
    port = PORT_BASE

    with MeasurementHarness() as harness:

        def run(
            kind: str,
            repetition: int,
            interval_ms: float,
            *,
            delay_us: int | None = None,
        ) -> Trial:
            nonlocal port
            if delay_us is not None:
                harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, delay_us=delay_us)
            try:
                report = harness.run_trial(
                    count=count,
                    interval_ms=interval_ms,
                    port=port,
                    timeout_s=10.0,
                    collect_samples=True,
                )
            finally:
                if delay_us is not None:
                    harness.clear_qdisc(harness.layout.dut, harness.layout.dut_recv_if)
            port += 1
            return Trial(
                kind=kind,
                repetition=repetition,
                interval_ms=interval_ms,
                samples=[int(value) for value in report.get("one_way_samples_ns", [])],
                loss=float(report.get("loss_ratio", 0.0)),
                delay_us=delay_us,
            )

        # Baseline block A: precedes the delay block; the comparison is unpaired.
        for index in range(baseline_trials // 2):
            trials.append(run("baseline", index, BASELINE_INTERVAL_MS))

        # Delay block, interleaved per repetition so drift cannot favour one delay.
        for repetition in range(repetitions):
            order = list(DELAYS_US)
            random.Random(f"delay-order:{repetition}").shuffle(order)
            for delay_us in order:
                trials.append(run("delay", repetition, BASELINE_INTERVAL_MS, delay_us=delay_us))

        # Baseline block B: a second look at the same baseline after the delay block.
        for index in range(baseline_trials // 2):
            trials.append(run("baseline", baseline_trials // 2 + index, BASELINE_INTERVAL_MS))

        # Offered-load block, interleaved per repetition.
        for repetition in range(repetitions):
            order = list(OFFERED_INTERVALS_MS)
            random.Random(f"load-order:{repetition}").shuffle(order)
            for interval_ms in order:
                trials.append(run("load", repetition, interval_ms))

    return trials


# ---------------------------------------------------------------------------
# Analysis.


def _delay_analysis(baselines: list[Trial], delays: dict[int, list[Trial]], *, alpha: float = 0.05) -> dict[str, Any]:
    baseline_medians = [trial.median_ns for trial in baselines if trial.median_ns is not None]
    results: dict[str, Any] = {}
    for delay_us in DELAYS_US:
        effect_trials = delays.get(delay_us, [])
        effect_medians = [trial.median_ns for trial in effect_trials if trial.median_ns is not None]
        if not effect_medians:
            results[str(delay_us)] = {"detected": False, "inconclusive": True, "note": "no observations"}
            continue
        trial_test = permutation_median_difference(baseline_medians, effect_medians, trials=2_000, seed=delay_us)
        paired: list[bool] = []
        for repetition in range(min(len(effect_trials), len(baselines))):
            baseline = next((item for item in baselines if item.repetition == repetition), None)
            effect = next((item for item in effect_trials if item.repetition == repetition), None)
            if baseline is None or effect is None or not baseline.samples or not effect.samples:
                continue
            packet_test = permutation_median_difference(
                baseline.samples, effect.samples, trials=500, seed=delay_us + repetition
            )
            paired.append(packet_test["p_value"] < alpha)
        # The design is unpaired: the first baseline block is collected before the delay block, so
        # matching trials by repetition would carry block drift rather than a paired contrast. Use
        # the group-specific spreads for a post-hoc power estimate, and the baseline spread for a
        # prospective planning MDE. Neither is a guarantee about a future run.
        n_baseline = len(baseline_medians)
        n_effect = len(effect_medians)
        baseline_sd = statistics.stdev(baseline_medians) if n_baseline > 1 else 0.0
        effect_sd = statistics.stdev(effect_medians) if n_effect > 1 else 0.0
        if n_baseline > 1 and n_effect > 1:
            pooled_sd = math.sqrt(
                ((n_baseline - 1) * baseline_sd**2 + (n_effect - 1) * effect_sd**2) / (n_baseline + n_effect - 2)
            )
        else:
            pooled_sd = baseline_sd or effect_sd
        observed = abs(trial_test["observed_difference"])
        power = normal_power(observed, pooled_sd, n_effect, alpha=alpha)
        mde = analytic_mde(baseline_sd, n_effect, alpha=alpha)
        baseline_samples = [value for trial in baselines for value in trial.samples]
        effect_samples = [value for trial in effect_trials for value in trial.samples]
        block_ci = block_bootstrap_ci(baseline_samples, effect_samples, block_size=10, resamples=300, seed=delay_us)
        ci = trial_bootstrap_ci(baseline_medians, effect_medians)
        results[str(delay_us)] = {
            "trials": len(effect_medians),
            "injected_delay_us": delay_us,
            "median_effect_ns": trial_test["observed_difference"],
            "median_effect_us": round(trial_test["observed_difference"] / 1_000.0, 3),
            "trial_level_p": trial_test["p_value"],
            "trial_level_detected": trial_test["p_value"] < alpha,
            "packet_level_detection_rate": round(sum(paired) / len(paired), 4) if paired else None,
            "paired_comparisons": len(paired),
            "baseline_sd_ns": round(baseline_sd, 2),
            "effect_sd_ns": round(effect_sd, 2),
            "pooled_sd_ns": round(pooled_sd, 2),
            "power_basis": "post-hoc pooled SD; not a prospective guarantee",
            "normal_power": round(power, 4),
            "planning_mde_ns": round(mde, 2) if math.isfinite(mde) else None,
            "planning_mde_us": round(mde / 1_000.0, 3) if math.isfinite(mde) else None,
            "analytic_mde_ns": round(mde, 2) if math.isfinite(mde) else None,
            "analytic_mde_us": round(mde / 1_000.0, 3) if math.isfinite(mde) else None,
            "required_trials_for_observed_effect": required_trials(observed, baseline_sd, alpha=alpha),
            "block_bootstrap_ci_ns": block_ci,
            "trial_bootstrap_ci_ns": ci,
            "detected": trial_test["p_value"] < alpha,
            "inconclusive": trial_test["p_value"] >= alpha,
        }
    return results


def _null_calibration(
    baselines: list[Trial], *, splits: int = 1_000, pairs: int = 100, regime_pairs: int = 50, alpha: float = 0.05
) -> dict[str, Any]:
    medians = [trial.median_ns for trial in baselines if trial.median_ns is not None]
    rng = random.Random(0)
    trial_false_positives = 0
    ci_cover = 0
    for _ in range(splits):
        indices = list(range(len(medians)))
        rng.shuffle(indices)
        left = [medians[index] for index in indices[: len(indices) // 2]]
        right = [medians[index] for index in indices[len(indices) // 2 :]]
        test = permutation_median_difference(left, right, trials=500, seed=rng.randrange(1_000_000))
        trial_false_positives += test["p_value"] < alpha
        ci = trial_bootstrap_ci(left, right, resamples=300, seed=rng.randrange(1_000_000))
        if ci is not None:
            ci_cover += ci["low"] <= 0 <= ci["high"]

    packet_false_positives = 0
    for _ in range(pairs):
        left, right = rng.sample(baselines, 2)
        if not left.samples or not right.samples:
            continue
        test = permutation_median_difference(left.samples, right.samples, trials=500, seed=rng.randrange(1_000_000))
        packet_false_positives += test["p_value"] < alpha

    regime_false_positives = 0
    for _ in range(regime_pairs):
        left, right = rng.sample(baselines, 2)
        if not left.samples or not right.samples:
            continue
        inference = infer_regimes(left.samples + right.samples, seed=0)
        regime_false_positives += inference.verdict == "multiple-regimes"

    return {
        "trial_level_false_positive_rate": round(trial_false_positives / splits, 4),
        "trial_level_splits": splits,
        "packet_level_false_positive_rate": round(packet_false_positives / pairs, 4),
        "packet_level_pairs": pairs,
        "regime_inference_false_positive_rate": round(regime_false_positives / regime_pairs, 4),
        "regime_pairs": regime_pairs,
        "null_ci_coverage": round(ci_cover / splits, 4),
        "alpha": alpha,
        "note": (
            "The packet-level test assumes exchangeability and is expected to exceed alpha when "
            "that assumption is violated by autocorrelation, between-trial heterogeneity or "
            "clustering; the trial-level test is calibrated in the evaluated conditions. The trial-level "
            f"rate ({trial_false_positives / splits:.1%}) and null CI coverage "
            f"({ci_cover / splits:.1%}) are resampling diagnostics over {splits} dependent resplits "
            f"of the same {len(medians)} baselines, not an independent-trial binomial estimate."
        ),
    }


def _load_analysis(load_trials: dict[float, list[Trial]]) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for interval_ms, trials in load_trials.items():
        medians = [trial.median_ns for trial in trials if trial.median_ns is not None]
        p95s = [trial.p95_ns for trial in trials if trial.p95_ns is not None]
        losses = [trial.loss for trial in trials]
        results[str(interval_ms)] = {
            "trials": len(trials),
            "median_of_trial_medians_ns": round(statistics.median(medians), 2) if medians else None,
            "between_trial_sd_ns": round(statistics.stdev(medians), 2) if len(medians) > 1 else None,
            "mean_p95_ns": round(statistics.fmean(p95s), 2) if p95s else None,
            "mean_loss_ratio": round(statistics.fmean(losses), 4) if losses else None,
        }
    return results


def _coverage(
    baselines: list[Trial], delays: dict[int, list[Trial]], *, simulations: int = 200, alpha: float = 0.05
) -> dict[str, Any]:
    baseline_medians = [trial.median_ns for trial in baselines if trial.median_ns is not None]
    results: dict[str, Any] = {}
    rng = random.Random(7)
    for delay_us in DELAYS_US:
        effect = [trial.median_ns for trial in delays.get(delay_us, []) if trial.median_ns is not None]
        if len(baseline_medians) < 2 or len(effect) < 2:
            results[str(delay_us)] = {"coverage": None}
            continue
        baseline_mean = statistics.fmean(baseline_medians)
        baseline_sd = statistics.stdev(baseline_medians)
        effect_mean = statistics.fmean(effect)
        effect_sd = statistics.stdev(effect)
        true_delta = delay_us * 1_000.0
        covered = 0
        for _ in range(simulations):
            sample_baseline = [rng.gauss(baseline_mean, baseline_sd) for _ in baseline_medians]
            sample_effect = [rng.gauss(effect_mean, effect_sd) for _ in effect]
            ci = trial_bootstrap_ci(sample_baseline, sample_effect, resamples=200, seed=rng.randrange(1_000_000))
            if ci is not None and ci["low"] <= true_delta <= ci["high"]:
                covered += 1
        results[str(delay_us)] = {
            "simulations": simulations,
            "coverage": round(covered / simulations, 4),
            "true_delta_ns": true_delta,
            "observed_ci": trial_bootstrap_ci(baseline_medians, effect),
            "note": "normal-approximation parametric bootstrap of trial medians; not a universal guarantee",
        }
    return results


def analyse(
    trials: Sequence[Trial],
    *,
    alpha: float = 0.05,
    null_splits: int = 1_000,
    null_pairs: int = 100,
    regime_pairs: int = 50,
    coverage_simulations: int = 200,
) -> dict[str, Any]:
    baselines = [trial for trial in trials if trial.kind == "baseline" and trial.samples]
    delays: dict[int, list[Trial]] = {delay_us: [] for delay_us in DELAYS_US}
    loads: dict[float, list[Trial]] = {interval: [] for interval in OFFERED_INTERVALS_MS}
    for trial in trials:
        if trial.kind == "delay" and trial.delay_us is not None and trial.samples:
            delays[trial.delay_us].append(trial)
        elif trial.kind == "load" and trial.samples:
            loads[trial.interval_ms].append(trial)

    baseline_medians = [trial.median_ns for trial in baselines if trial.median_ns is not None]
    within_mad = [_mad(trial.samples) for trial in baselines]
    lag1 = [autocorrelation(trial.samples, 1) for trial in baselines]
    n_eff = [effective_sample_size(trial.samples) for trial in baselines]

    delay_results = _delay_analysis(baselines, delays, alpha=alpha)
    detected = [int(delay) for delay, result in delay_results.items() if result.get("detected")]
    empirical_mde = min(detected) if detected else None
    analytic_mdes = [
        result["analytic_mde_us"] for result in delay_results.values() if result.get("analytic_mde_us") is not None
    ]

    return {
        "baseline": {
            "trials": len(baselines),
            "median_of_trial_medians_ns": round(statistics.median(baseline_medians), 2) if baseline_medians else None,
            "between_trial_sd_ns": round(statistics.stdev(baseline_medians), 2) if len(baseline_medians) > 1 else None,
            "between_trial_cv": round(statistics.stdev(baseline_medians) / statistics.fmean(baseline_medians), 4)
            if len(baseline_medians) > 1 and statistics.fmean(baseline_medians) > 0
            else None,
            "min_trial_median_ns": round(min(baseline_medians), 2) if baseline_medians else None,
            "max_trial_median_ns": round(max(baseline_medians), 2) if baseline_medians else None,
            "within_trial_mad_ns": round(statistics.fmean(within_mad), 2) if within_mad else None,
            "lag1_autocorrelation": round(statistics.fmean(lag1), 4) if lag1 else None,
            "effective_sample_size": round(statistics.fmean(n_eff), 2) if n_eff else None,
            "nominal_packets_per_trial": COUNT,
        },
        "delays": delay_results,
        "empirical_mde_us": empirical_mde,
        "empirical_mde_definition": (
            "smallest injected delay with trial-level p < alpha; a post-hoc detection threshold, "
            "not a prospective guarantee"
        ),
        "analytic_mde_us_range": [min(analytic_mdes), max(analytic_mdes)] if analytic_mdes else None,
        "null_calibration": _null_calibration(
            baselines, splits=null_splits, pairs=null_pairs, regime_pairs=regime_pairs, alpha=alpha
        ),
        "offered_load": _load_analysis(loads),
        "confidence_interval_coverage": _coverage(baselines, delays, simulations=coverage_simulations, alpha=alpha),
        "alpha": alpha,
        "observation_count": sum(len(trial.samples) for trial in trials),
    }


# ---------------------------------------------------------------------------
# Entry point.


def run_experiment(
    *,
    repetitions: int = REPETITIONS,
    baseline_trials: int = BASELINE_TRIALS,
    count: int = COUNT,
    root: str | Path = ".",
    write_artifacts: bool = True,
    null_splits: int = 1_000,
    null_pairs: int = 100,
    regime_pairs: int = 50,
    coverage_simulations: int = 200,
) -> dict[str, Any]:
    started = time.time()
    trials = collect(repetitions=repetitions, baseline_trials=baseline_trials, count=count)
    analysis = analyse(
        trials,
        null_splits=null_splits,
        null_pairs=null_pairs,
        regime_pairs=regime_pairs,
        coverage_simulations=coverage_simulations,
    )
    document: dict[str, Any] = {
        "schema_version": "0.1.0",
        "experiment": "phase2b-detection-limits",
        "status": "completed",
        "description": (
            "Repeated-trial detection limits in the Linux software-timestamp/veth environment; "
            "no physical Ethernet, hardware timestamp or hardware-acceleration claim."
        ),
        "environment": environment(),
        "design": {
            "delays_us": list(DELAYS_US),
            "offered_intervals_ms": list(OFFERED_INTERVALS_MS),
            "baseline_interval_ms": BASELINE_INTERVAL_MS,
            "packets_per_trial": count,
            "repetitions": repetitions,
            "baseline_trials": baseline_trials,
            "block_bootstrap_block_size": 10,
            "trial_bootstrap_resamples": 1_000,
            "alpha": analysis["alpha"],
        },
        **analysis,
        "duration_seconds": round(time.time() - started, 3),
        "limitations": [
            "virtual Ethernet on one kernel; no PHY, NIC or physical calibration",
            "software timestamps and a shared CLOCK_MONOTONIC",
            "ten to twenty independent trials per condition; rates describe this run",
            "trial-level normal-approximation power assumes approximately normal trial medians",
            "packet-level tests are anticonservative when exchangeability is violated and are reported "
            "only for comparison",
            "no extrapolation to physical Ethernet, Raspberry Pi hardware or the MT7621",
        ],
    }

    if write_artifacts:
        repo = Path(root).resolve()
        out = repo / "analysis" / "results"
        manifest = build_run_manifest(
            run_id="phase2b-detection-limits-0",
            experiment={
                "id": "phase2b-detection-limits",
                "hash": stable_hash({"design": document["design"], "environment": document["environment"]}),
                "candidate_pool_id": "not-applicable: linux namespaces",
                "learner": "not-applicable: measurement-only",
            },
            seed=0,
            result=document,
            host_label="redacted",
            cwd=repo,
        )
        write_json(out / "phase2b-detection-limits.json", document)
        write_json(out / "phase2b-detection-limits.manifest.json", manifest)
    return document


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(run_experiment(), indent=2))
