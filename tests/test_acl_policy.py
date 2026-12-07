from __future__ import annotations

import ipaddress
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import acl_codec  # noqa: E402
import acl_policy  # noqa: E402


def _counter_action(index: int) -> acl_codec.AclAction:
    return acl_codec.AclAction(counter_enable=True, counter_index=index % 8)


def test_tenant_comparison_shared_patterns():
    comparison = acl_policy.compare_strategies(
        acl_policy.tenant_terms(8),
        acl_policy.AclCapacity.mt7621_candidate(),
    )
    assert comparison.independent.pattern_count == 40
    assert comparison.shared.pattern_count == 12
    assert comparison.pattern_savings == 28
    assert comparison.pattern_savings_pct == 70.0
    assert comparison.independent.fits
    assert comparison.shared.fits
    assert comparison.shared.evidence == acl_policy.EvidenceLabel.HYPOTHETICAL


def test_sixteen_tenants_exceed_provisional_capacity_without_sharing():
    comparison = acl_policy.compare_strategies(
        acl_policy.tenant_terms(16),
        acl_policy.AclCapacity.mt7621_candidate(),
    )
    assert comparison.independent.pattern_count == 80
    assert comparison.shared.pattern_count == 20
    assert not comparison.independent.fits
    assert comparison.shared.fits


def test_service_word_sharing():
    services = acl_policy.service_terms(8)
    policy = acl_policy.compile_service_words(
        services,
        acl_policy.AclCapacity.mt7621_candidate(),
        common_prefix="2001:db8:1000::/48",
        service_word_offset=15,
    )
    assert policy.pattern_count == 12
    assert policy.rule_count == 8
    assert policy.action_count == 8
    assert policy.fits
    assert policy.evidence == acl_policy.EvidenceLabel.HYPOTHETICAL


def test_service_word_strategy_versus_independent_prefixes():
    services = acl_policy.service_terms(8)
    terms = [
        acl_policy.PolicyTerm(
            name=service.name,
            prefix=f"2001:db8:1000:{service.value:04x}::/64",
            field_name="dst",
            action=service.action,
        )
        for service in services
    ]
    independent = acl_policy.compile_independent(terms, acl_policy.AclCapacity.mt7621_candidate())
    service_words = acl_policy.compile_service_words(
        services,
        acl_policy.AclCapacity.mt7621_candidate(),
        common_prefix="2001:db8:1000::/48",
        service_word_offset=15,
    )
    assert independent.pattern_count == 40
    assert service_words.pattern_count == 12
    assert independent.pattern_count - service_words.pattern_count == 28


def test_hierarchical_policy_is_labelled_hypothetical():
    services = acl_policy.service_terms(8)
    class_action = acl_codec.AclAction(interrupt_enable=True, user_priority=1)
    policy = acl_policy.compile_hierarchical(
        services,
        class_action,
        acl_policy.AclCapacity.mt7621_candidate(),
        common_prefix="2001:db8:1000::/48",
        service_word_offset=15,
    )
    assert policy.pattern_count == 12
    assert policy.rule_count == 9
    assert policy.action_count == 9
    assert policy.evidence == acl_policy.EvidenceLabel.HYPOTHETICAL
    assert any("precedence" in note for note in policy.notes)


def test_pattern_selection_bitmap_limits_large_tables():
    capacity = acl_policy.AclCapacity(pattern_slots=128, rule_slots=32, action_slots=32)
    policy = acl_policy.compile_independent(acl_policy.tenant_terms(13), capacity)
    assert policy.pattern_count == 65
    assert policy.rule_count == 13
    assert not policy.encodable
    assert not policy.fits


def test_mt7531_nominal_capacity_still_hits_64_bit_selection_limit():
    capacity = acl_policy.AclCapacity.mt7531()
    independent = acl_policy.compile_independent(acl_policy.tenant_terms(16), capacity)
    shared = acl_policy.compile_shared(acl_policy.tenant_terms(16), capacity)
    assert independent.pattern_count == 80
    assert not independent.encodable
    assert not independent.fits
    assert shared.fits


def test_capacity_validation():
    with pytest.raises(ValueError):
        acl_policy.AclCapacity(pattern_slots=0)
    with pytest.raises(ValueError):
        acl_policy.AclCapacity(pattern_bitmap_width=65)
    with pytest.raises(ValueError):
        acl_policy.AclCapacity(word_offset_max=0x80)


def test_combine_evidence_order():
    assert acl_policy.combine_evidence([]) == acl_policy.EvidenceLabel.SOURCE_SUPPORTED
    assert (
        acl_policy.combine_evidence([acl_policy.EvidenceLabel.SOURCE_SUPPORTED, acl_policy.EvidenceLabel.HYPOTHETICAL])
        == acl_policy.EvidenceLabel.HYPOTHETICAL
    )
    assert (
        acl_policy.combine_evidence([acl_policy.EvidenceLabel.HYPOTHETICAL, acl_policy.EvidenceLabel.UNRESOLVED])
        == acl_policy.EvidenceLabel.UNRESOLVED
    )
    assert (
        acl_policy.combine_evidence([acl_policy.EvidenceLabel.UNRESOLVED, acl_policy.EvidenceLabel.UNSUPPORTED])
        == acl_policy.EvidenceLabel.UNSUPPORTED
    )


def test_policy_term_converts_string_prefix():
    term = acl_policy.PolicyTerm(
        name="example",
        prefix="2001:db8::/64",
        field_name="src",
        action=_counter_action(1),
    )
    assert isinstance(term.prefix, ipaddress.IPv6Network)
    assert term.prefix.prefixlen == 64


def test_policy_term_validation():
    action = _counter_action(1)
    with pytest.raises(ValueError):
        acl_policy.PolicyTerm(name="bad", prefix="2001:db8::/64", field_name="other", action=action)
    with pytest.raises(ValueError):
        acl_policy.PolicyTerm(name="bad", prefix="2001:db8::/64", field_name="src", action=action, ingress_portmap=256)
    with pytest.raises(ValueError):
        acl_policy.ServiceTerm(name="bad", value=0x10000, action=action)


def test_report_contains_capacity_and_evidence():
    comparison = acl_policy.compare_strategies(
        acl_policy.tenant_terms(8),
        acl_policy.AclCapacity.mt7621_candidate(),
    )
    report = comparison.report()
    assert report["shared"]["patterns"] == 12
    assert report["pattern_savings"] == 28
    assert report["shared"]["evidence"] == "hypothetical"
    assert "MT7621 candidate" in report["shared"]["capacity"]
