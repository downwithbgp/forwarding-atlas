"""Tests for the measurement detection-limits study.

The statistical helpers are tested on synthetic data with known properties. The end-to-end test is
marked ``netns`` and runs only when the environment explicitly allows isolated namespaces.
"""

from __future__ import annotations

import math
import os
import random

import pytest

from forwarding_atlas.phase2b.detection_limits import (
    Trial,
    analyse,
    analytic_mde,
    autocorrelation,
    block_bootstrap_ci,
    effective_sample_size,
    normal_power,
    permutation_median_difference,
    required_trials,
    run_experiment,
    trial_bootstrap_ci,
)


def _samples(median: float, *, sigma: float = 0.05, n: int = 100, seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    return [int(rng.lognormvariate(math.log(median), sigma)) for _ in range(n)]


def _synthetic_trials() -> list[Trial]:
    trials: list[Trial] = []
    for index in range(20):
        trials.append(Trial("baseline", index, 5.0, _samples(1_000.0, seed=index), 0.0))
    for delay_us in (50, 100, 250, 500, 1_000):
        for repetition in range(10):
            base = _samples(1_000.0, seed=1_000 + delay_us + repetition)
            samples = [value + delay_us * 1_000 for value in base]
            trials.append(Trial("delay", repetition, 5.0, samples, 0.0, delay_us=delay_us))
    for interval_ms in (1.0, 2.0, 5.0, 10.0, 20.0):
        for repetition in range(10):
            seed = 2_000 + int(interval_ms) + repetition
            trials.append(Trial("load", repetition, interval_ms, _samples(1_000.0, seed=seed), 0.0))
    return trials


def test_autocorrelation_of_an_ar1_series():
    rng = random.Random(0)
    values = [0.0]
    for _ in range(2_000):
        values.append(0.7 * values[-1] + rng.gauss(0.0, 1.0))
    rho = autocorrelation(values[100:], 1)
    assert 0.55 < rho < 0.8


def test_effective_sample_size_is_reduced_by_autocorrelation():
    rng = random.Random(1)
    values = [0.0]
    for _ in range(2_000):
        values.append(0.7 * values[-1] + rng.gauss(0.0, 1.0))
    n_eff = effective_sample_size(values)
    assert 0 < n_eff < len(values)


def test_permutation_detects_a_large_shift():
    left = _samples(1_000.0, seed=1)
    right = [value + 1_000_000 for value in _samples(1_000.0, seed=2)]
    result = permutation_median_difference(left, right, trials=500)
    assert result["p_value"] < 0.01
    assert result["observed_difference"] > 0


def test_permutation_does_not_detect_identical_distributions():
    left = _samples(1_000.0, seed=3)
    right = _samples(1_000.0, seed=4)
    assert permutation_median_difference(left, right, trials=500)["p_value"] > 0.01


def test_block_bootstrap_ci_for_a_large_shift():
    left = _samples(1_000.0, seed=5)
    right = _samples(2_000.0, seed=6)
    interval = block_bootstrap_ci(left, right)
    assert interval is not None
    assert interval["low"] > 0
    assert interval["high"] > interval["low"]


def test_trial_bootstrap_ci_for_a_large_shift():
    left = [1_000.0 + index for index in range(10)]
    right = [2_000.0 + index for index in range(10)]
    interval = trial_bootstrap_ci(left, right)
    assert interval is not None
    assert interval["low"] > 0
    assert interval["high"] > interval["low"]


def test_analytic_mde_and_power_are_consistent():
    mde = analytic_mde(100.0, 10)
    assert 100.0 < mde < 150.0
    assert 0.75 < normal_power(mde, 100.0, 10) < 0.85
    assert 8 <= required_trials(mde, 100.0) <= 12


def test_analyse_reports_every_requested_quantity_on_synthetic_trials():
    result = analyse(
        _synthetic_trials(),
        null_splits=20,
        null_pairs=5,
        regime_pairs=2,
        coverage_simulations=5,
    )
    assert result["baseline"]["trials"] == 20
    assert result["baseline"]["nominal_packets_per_trial"] == 100
    assert result["delays"]["1000"]["detected"] is True
    assert result["delays"]["1000"]["baseline_sd_ns"] > 0
    assert result["delays"]["1000"]["planning_mde_us"] is not None
    assert result["delays"]["1000"]["block_bootstrap_ci_ns"] is not None
    assert result["empirical_mde_us"] is not None
    assert result["null_calibration"]["trial_level_splits"] == 20
    assert result["observation_count"] == 20 * 100 + 5 * 10 * 100 + 5 * 10 * 100
    assert set(result["offered_load"]) == {"1.0", "2.0", "5.0", "10.0", "20.0"}


@pytest.mark.netns
def test_detection_limits_end_to_end(tmp_path):
    if not os.environ.get("FORWARDING_ATLAS_NETNS"):
        pytest.skip("set FORWARDING_ATLAS_NETNS=1 to run the isolated namespace experiment")
    document = run_experiment(
        repetitions=1,
        baseline_trials=4,
        count=20,
        root=tmp_path,
        write_artifacts=False,
        null_splits=10,
        null_pairs=2,
        regime_pairs=1,
        coverage_simulations=2,
    )
    assert document["experiment"] == "phase2b-detection-limits"
    assert document["design"]["repetitions"] == 1
    assert document["baseline"]["trials"] == 4
    assert document["observation_count"] > 0
    assert document["environment"]["physical_ethernet"] is False
    assert document["environment"]["hardware_timestamping"] is False
