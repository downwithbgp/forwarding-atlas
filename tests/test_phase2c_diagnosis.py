"""Minimal reproducers for the Phase II-B failure mechanisms.

These are deterministic reconstructions, not replays of the original Linux packet traces. The
historical artifact is summary-only, so exact packet-level replay is impossible; see
``analysis/phase2c-root-cause.md``.
"""

from __future__ import annotations

import math
import random

from forwarding_atlas.oracle_free import PhysicalObservation
from forwarding_atlas.phase2b.environments import environments, run_environment
from forwarding_atlas.phase2b.linux_surrogate import _matches_expected, predict
from forwarding_atlas.regimes import infer_regimes


def _spec(identifier: str):
    return next(spec for spec in environments() if spec.id == identifier)


def _counts(inference) -> tuple[int, int]:
    return (
        inference.methods["change_point"]["regimes"],
        inference.methods["mixture"]["regimes"],
    )


def test_stable_single_regime_over_splits_change_point_and_abstains():
    row = run_environment(_spec("stable-single-regime"))
    assert row["observed"] == "inconclusive"
    assert row["inference"]["methods"]["change_point"]["regimes"] == 2
    assert row["inference"]["methods"]["mixture"]["regimes"] == 1


def test_gradual_transition_is_falsely_reported_as_multiple():
    row = run_environment(_spec("gradual-transition"))
    assert row["observed"] == "multiple-regimes"
    assert row["inference"]["methods"]["change_point"]["regimes"] == 2
    assert row["inference"]["methods"]["mixture"]["regimes"] == 2


def test_three_regimes_over_split_mixture_and_abstains():
    row = run_environment(_spec("three-regimes"))
    assert row["observed"] == "inconclusive"
    assert row["inference"]["methods"]["change_point"]["regimes"] == 3
    assert row["inference"]["methods"]["mixture"]["regimes"] == 4


def test_two_group_step_reproduces_mixture_over_split():
    rng = random.Random(13)
    plain = [rng.lognormvariate(math.log(167_000), 0.30) for _ in range(80)]
    delayed = [rng.lognormvariate(math.log(6_200_000), 0.02) for _ in range(80)]
    inference = infer_regimes(plain + delayed)
    assert inference.verdict == "inconclusive"
    assert _counts(inference) == (2, 4)


def test_stateful_ramp_reproduces_method_disagreement():
    # A queue-building ramp with no declared shape model: change-point over-segments it while the
    # mixture finds three components. This is the qualitative structure of the stateful Linux trial.
    values = [160_000.0] * 36
    values.extend(160_000.0 * (1.0 + 440.0 * (index / 70.0) ** 2) for index in range(71))
    inference = infer_regimes(values)
    assert inference.verdict == "inconclusive"
    assert _counts(inference) == (4, 3)


def test_loss_channel_is_not_used_by_the_frozen_learner():
    latencies = [1_000] * 6 + [6_000] * 6
    delivered = [
        PhysicalObservation(
            delivered=True,
            egress_port=2,
            payload_tag="probe",
            latency_ns=value,
            sequence=index,
        )
        for index, value in enumerate(latencies)
    ]
    with_losses = delivered + [
        PhysicalObservation(
            delivered=False,
            egress_port=None,
            payload_tag="probe",
            latency_ns=None,
            sequence=len(delivered) + index,
        )
        for index in range(8)
    ]
    assert predict(delivered).to_dict()["verdict"] == predict(with_losses).to_dict()["verdict"]
    assert (
        predict(delivered).to_dict()["methods"]["change_point"]["regimes"]
        == predict(with_losses).to_dict()["methods"]["change_point"]["regimes"]
    )


def test_abstention_is_counted_as_a_negative_control_match():
    # This is an evaluation-semantics defect, not a learner success.
    assert _matches_expected("inconclusive", "not-multiple")
    assert _matches_expected("one-regime", "not-multiple")
    assert _matches_expected("multiple-regimes", "any")
