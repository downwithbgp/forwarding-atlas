from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("capability_validate", ROOT / "tools/capability_validate.py")
capability_validate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capability_validate)


def test_ipv4_napt_policy_is_representable():
    policy = {
        "match": ["ipv4_5tuple"],
        "transform": ["ipv4_nat", "l4_port", "l2_rewrite"],
        "dispatch": ["dispatch_cpu"],
        "state": ["dynamic_entry"],
    }
    result = capability_validate.validate_policy(policy)
    assert result["status"] == "representable"
    assert result["unsupported_primitives"] == []


def test_ipv6_static_policy_is_unknown():
    policy = {"match": ["ipv6_3tuple"], "state": ["static_match"]}
    result = capability_validate.validate_policy(policy)
    assert result["status"] == "unknown"
    assert result["unknown_primitives"]


def test_unknown_operation_is_invalid():
    result = capability_validate.validate_policy({"match": ["vxlan"]})
    assert result["status"] == "invalid"


def test_missing_primitive_is_unsupported():
    result = capability_validate.validate_policy({"transform": ["vxlan_decap"]})
    assert result["status"] == "unsupported"
    assert "vxlan-decap" in result["reasons"][0]


def test_multi_ppe_is_unsupported():
    result = capability_validate.validate_policy({"dispatch": ["multi_ppe"]})
    assert result["status"] == "unsupported"


def test_non_mapping_policy_is_invalid():
    result = capability_validate.validate_policy([])
    assert result["status"] == "invalid"
