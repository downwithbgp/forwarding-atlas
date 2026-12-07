"""Tests for latent processing-regime inference.

The tests pin three properties that matter more than accuracy on any single series:

* the number of regimes is estimated, not assumed;
* labels carry no mechanism semantics, so a cluster cannot be read as "hardware";
* disagreement between methods yields ``inconclusive`` rather than a forced partition.
"""

from __future__ import annotations

import random

from forwarding_atlas.regimes import (
    RegimeInference,
    change_point_regimes,
    infer_regimes,
    mixture_regimes,
    permutation_separation,
    sequential_test,
)


def _bimodal(count: int = 60, seed: int = 0) -> list[float]:
    rng = random.Random(seed)
    return [rng.gauss(1000.0, 40.0) for _ in range(count // 2)] + [rng.gauss(5000.0, 40.0) for _ in range(count // 2)]


def _unimodal(count: int = 60, seed: int = 0) -> list[float]:
    rng = random.Random(seed)
    return [rng.gauss(2000.0, 200.0) for _ in range(count)]


def test_clearly_bimodal_series_is_detected_as_two_regimes():
    inference = infer_regimes(_bimodal())
    assert inference.verdict == "multiple-regimes"
    assert inference.regime_count == 2
    assert len(inference.labels) == 60


def test_unimodal_series_is_not_split():
    inference = infer_regimes(_unimodal())
    assert inference.verdict == "one-regime"
    assert inference.regime_count == 1
    assert set(inference.labels) == {0}


def test_change_point_finds_a_sharp_boundary():
    series = [100.0] * 30 + [900.0] * 30
    result = change_point_regimes(series)
    assert result["regimes"] == 2
    assert 25 <= result["splits"][0] <= 35


def test_mixture_selects_two_components_for_bimodal_data():
    result = mixture_regimes(_bimodal())
    assert result["regimes"] == 2
    assert len(result["component_means"]) == 2
    # Means are canonicalised ascending, so the first is the faster group.
    assert result["component_means"][0] < result["component_means"][1]


def test_regime_labels_carry_no_mechanism_semantics():
    # The labels themselves must be purely statistical. The architecture disclaimer is scanned
    # separately: it necessarily names the thing it disclaims.
    inference = infer_regimes(_bimodal())
    label_text = str(inference.labels) + inference.verdict
    for forbidden in ("hardware", "accelerat", "fast path", "asic", "ppe", "offload", "fast", "slow"):
        assert forbidden not in label_text.lower()
    assert set(inference.labels).issubset(set(range(inference.regime_count or 0)))
    assert inference.to_dict()["architectural_claim"].startswith("none")


def test_inference_never_asserts_an_architecture():
    inference = infer_regimes(_bimodal())
    assert isinstance(inference, RegimeInference)
    assert inference.to_dict()["architectural_claim"] == (
        "none: a regime is a statistical grouping, not a hardware component"
    )


def test_short_series_is_inconclusive_not_guessed():
    inference = infer_regimes([1000.0, 1001.0, 1002.0])
    assert inference.verdict == "inconclusive"
    assert inference.regime_count is None


def test_gradual_transition_is_not_forced_into_two_regimes():
    """A ramp has no boundary; forcing one would manufacture a regime change."""

    ramp = [float(value) for value in range(100, 250, 2)]
    inference = infer_regimes(ramp)
    # Either no structure, or an explicit inconclusive. What it must not do is confidently claim two.
    assert inference.verdict in {"one-regime", "inconclusive"} or inference.regime_count != 2


def test_permutation_test_separates_distinct_groups():
    left = [1000.0] * 20
    right = [5000.0] * 20
    result = permutation_separation(left, right)
    assert result["separated"] is True
    assert result["p_value"] < 0.01


def test_permutation_test_does_not_separate_identical_groups():
    values = [1000.0, 1010.0] * 10
    result = permutation_separation(values, values)
    assert result["separated"] is False
    assert result["p_value"] > 0.01


def test_sequential_test_declares_change_after_a_boundary():
    series = [1000.0] * 10 + [1600.0] * 15
    result = sequential_test(1000.0, 100.0, series)
    assert result["declared_change_at"] is not None
    assert 8 <= result["declared_change_at"] <= 16
    assert result["direction"] == "increase"


def test_sequential_test_is_quiet_when_the_series_stays_in_control():
    series = [1000.0, 1010.0, 990.0, 1005.0, 995.0] * 6
    result = sequential_test(1000.0, 100.0, series)
    assert result["declared_change_at"] is None


def test_sequential_test_detects_a_decrease():
    series = [1000.0] * 10 + [400.0] * 15
    result = sequential_test(1000.0, 100.0, series)
    assert result["declared_change_at"] is not None
    assert result["direction"] == "decrease"


def test_inference_is_deterministic():
    series = _bimodal(seed=3)
    first = infer_regimes(series, seed=5).to_dict()
    second = infer_regimes(series, seed=5).to_dict()
    assert first == second


def test_estimated_count_is_not_capped_at_two():
    """Three well-separated groups must be allowed to be three."""

    rng = random.Random(1)
    series = (
        [rng.gauss(500.0, 20.0) for _ in range(30)]
        + [rng.gauss(3000.0, 20.0) for _ in range(30)]
        + [rng.gauss(9000.0, 20.0) for _ in range(30)]
    )
    inference = infer_regimes(series, max_regimes=4)
    assert inference.regime_count is not None
    assert inference.regime_count >= 3


def test_methods_are_reported_so_a_reader_can_disagree():
    inference = infer_regimes(_bimodal())
    assert "change_point" in inference.methods
    assert "mixture" in inference.methods
    assert inference.methods["change_point"]["method"] == "change-point"
    assert inference.methods["mixture"]["method"] == "gaussian-mixture"
