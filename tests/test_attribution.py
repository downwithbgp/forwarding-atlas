"""Tests for the architectural attribution controls.

These tests police the licensing logic, not the physical world: a claim about a forwarding path must
be refused unless an intervention separated the candidates, and a physical-component claim must be
refused even then. The synthetic controls are asserted to preserve ambiguity where the interface
cannot decide.
"""

from __future__ import annotations

from forwarding_atlas.phase2b.attribution import (
    AttributionEvidence,
    ClaimKind,
    ClaimLevel,
    apparatus_change_control,
    assess,
    burst_sharing_probe,
    cache_priming_probe,
    ceiling,
    gradual_transition_control,
    identical_observations_control,
    one_architecture_multiple_regimes_control,
    overlapping_architectures_control,
    reset_negative_probe,
    summary,
)


def test_claim_levels_map_to_the_three_level_hierarchy():
    assert ClaimKind.PERFORMANCE_DESCRIPTION.level is ClaimLevel.PERFORMANCE
    assert ClaimKind.STATISTICAL_VARIATION.level is ClaimLevel.LATENT_STATE
    assert ClaimKind.DISCRETE_STATES.level is ClaimLevel.LATENT_STATE
    assert ClaimKind.FORWARDING_PATH.level is ClaimLevel.ARCHITECTURE
    assert ClaimKind.PHYSICAL_COMPONENT.level is ClaimLevel.ARCHITECTURE


def test_performance_claim_is_always_licensed():
    evidence = AttributionEvidence(controlled_apparatus=False)
    assert assess(ClaimKind.PERFORMANCE_DESCRIPTION, evidence).licensed
    assert ceiling(evidence) is ClaimLevel.PERFORMANCE


def test_passive_timing_does_not_license_architecture():
    evidence = AttributionEvidence(
        controlled_apparatus=True,
        structural_analysis=True,
        transition_shape_checked=True,
    )
    assert assess(ClaimKind.STATISTICAL_VARIATION, evidence).licensed
    assert assess(ClaimKind.DISCRETE_STATES, evidence).licensed
    assert not assess(ClaimKind.FORWARDING_PATH, evidence).licensed
    assert not assess(ClaimKind.PHYSICAL_COMPONENT, evidence).licensed
    assert ceiling(evidence) is ClaimLevel.LATENT_STATE


def test_forwarding_path_requires_both_intervention_and_elimination():
    intervention_only = AttributionEvidence(
        controlled_apparatus=True,
        structural_analysis=True,
        transition_shape_checked=True,
        discriminating_intervention=True,
    )
    assert not assess(ClaimKind.FORWARDING_PATH, intervention_only).licensed

    both = AttributionEvidence(
        controlled_apparatus=True,
        structural_analysis=True,
        transition_shape_checked=True,
        discriminating_intervention=True,
        alternatives_eliminated=True,
    )
    assert assess(ClaimKind.FORWARDING_PATH, both).licensed
    assert not assess(ClaimKind.PHYSICAL_COMPONENT, both).licensed
    assert ceiling(both) is ClaimLevel.ARCHITECTURE

    isolated = AttributionEvidence(
        controlled_apparatus=True,
        structural_analysis=True,
        transition_shape_checked=True,
        discriminating_intervention=True,
        alternatives_eliminated=True,
        component_isolated=True,
    )
    assert assess(ClaimKind.PHYSICAL_COMPONENT, isolated).licensed


def test_identical_observations_preserve_the_architecture_ambiguity():
    outcome = identical_observations_control()
    assert outcome.observations_identical is True
    assert outcome.architectures == ("single-path", "dual-path")
    assert outcome.tempted_claim is ClaimKind.FORWARDING_PATH
    assert outcome.tempted_claim_licensed is False
    assert outcome.ambiguity_preserved is True


def test_one_architecture_can_show_multiple_regimes():
    outcome = one_architecture_multiple_regimes_control()
    assert outcome.architectures[0] == outcome.architectures[1]
    assert outcome.observed_verdict == "multiple-regimes"
    assert outcome.observed_regime_count == 2
    assert outcome.tempted_claim_licensed is False


def test_overlapping_architectures_remain_indistinguishable():
    outcome = overlapping_architectures_control()
    assert outcome.best_architecture_accuracy is not None
    assert 0.45 <= outcome.best_architecture_accuracy <= 0.60
    assert outcome.observed_verdict in {"inconclusive", "one-regime"}
    assert outcome.tempted_claim_licensed is False
    assert outcome.ambiguity_preserved is True


def test_apparatus_change_can_fool_the_method_but_not_the_policy():
    outcome = apparatus_change_control()
    assert outcome.observed_verdict == "multiple-regimes"
    assert outcome.observed_regime_count == 2
    assert outcome.evidence.controlled_apparatus is False
    assert assess(ClaimKind.DISCRETE_STATES, outcome.evidence).licensed is False
    assert assess(ClaimKind.PERFORMANCE_DESCRIPTION, outcome.evidence).licensed is True


def test_gradual_transition_is_not_licensed_as_a_discrete_state():
    outcome = gradual_transition_control()
    assert outcome.observed_verdict == "multiple-regimes"
    assert outcome.evidence.transition_shape_checked is False
    assert outcome.tempted_claim is ClaimKind.DISCRETE_STATES
    assert outcome.tempted_claim_licensed is False


def test_cache_priming_separates_and_licenses_a_path_not_a_component():
    result = cache_priming_probe()
    assert result.baseline_identical is True
    assert result.separated is True
    assert result.p_value < 0.01
    assert result.effect_ratio > 2.0
    assert result.forwarding_path_licensed is True
    assert result.physical_component_licensed is False


def test_burst_sharing_separates_a_shared_engine():
    result = burst_sharing_probe()
    assert result.baseline_identical is True
    assert result.separated is True
    assert result.effect_ratio > 2.0
    assert result.forwarding_path_licensed is True
    assert result.physical_component_licensed is False


def test_reset_probe_with_no_effect_licenses_nothing():
    result = reset_negative_probe()
    assert result.separated is False
    assert result.p_value > 0.01
    assert result.forwarding_path_licensed is False
    assert result.physical_component_licensed is False


def test_summary_reports_every_control_refusing_its_tempting_claim():
    data = summary()
    assert data["controls"] == 5
    assert data["tempted_claims_refused"] == 5
    assert data["ambiguities_preserved"] == 5
    assert data["probes"] == 3
    assert data["probes_separating"] == 2
    for row in data["control_rows"]:
        assert row["tempted_claim_licensed"] is False
        assert row["ambiguity_preserved"] is True
