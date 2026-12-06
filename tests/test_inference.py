from __future__ import annotations

from forwarding_atlas.dut import SyntheticDutConfig
from forwarding_atlas.experiments import load_scenario
from forwarding_atlas.inference import (
    all_hypotheses,
    core_hypotheses,
    hypothesis_from_config,
    resource_hypotheses,
)


def test_hypothesis_class_sizes():
    assert len(core_hypotheses()) == 1024
    assert len(resource_hypotheses()) == 16
    assert len(all_hypotheses()) == 16384


def test_hypothesis_from_config():
    config = SyntheticDutConfig(
        max_frame_len=1518,
        allowed_protocols=("udp", "tcp"),
        allow_fragmented=False,
        allow_extension_headers=False,
        allow_vlan=True,
        allow_srv6=False,
        allow_vxlan=False,
        flow_table_capacity=4,
        hash_buckets=2,
        bucket_capacity=2,
        idle_timeout_ticks=4,
        warmup_packets=1,
        on_table_full="software_fallback",
        flush_on_offload_change=True,
    )
    hypothesis = hypothesis_from_config(config)
    assert hypothesis is not None
    assert hypothesis in core_hypotheses()


def test_baseline_identified(rule_results, repo_root):
    result = rule_results["baseline"]
    assert result["status"] == "identified"
    assert result["final_hypothesis_count"] == 1
    identified = result["identified"]
    assert identified is not None
    assert identified["max_frame_len"] == 1518
    assert identified["allowed_protocols"] == ["udp", "tcp"]
    assert identified["allow_vlan"] is True
    assert identified["allow_srv6"] is False
    assert identified["flow_table_capacity"] == 4
    assert identified["idle_timeout_ticks"] == 4
    assert identified["warmup_packets"] == 1
    scenario = load_scenario(repo_root / "data" / "synthetic" / "scenarios" / "baseline.json")
    truth = hypothesis_from_config(scenario.dut_config)
    assert truth is not None
    assert identified == truth.to_dict()


def test_ambiguous_reports_two_srv6_hypotheses(rule_results):
    result = rule_results["ambiguous"]
    assert result["status"] == "ambiguous"
    assert result["final_hypothesis_count"] == 2
    hypotheses = result["hypotheses"]
    differences = {key for key in hypotheses[0] if hypotheses[0][key] != hypotheses[1][key]}
    assert differences == {"allow_srv6"}
    assert {item["allow_srv6"] for item in hypotheses} == {False, True}


def test_misspecified_is_inconsistent(rule_results):
    result = rule_results["misspecified"]
    assert result["status"] == "inconsistent"
    assert result["final_hypothesis_count"] == 0
    assert result["validation_checks"] > 0
    validation_queries = [q for q in result["queries"] if q["phase"] == "validation"]
    assert validation_queries
    assert validation_queries[-1]["remaining_after"] == 0


def test_noisy_observer_preserves_unknowns(rule_results):
    result = rule_results["noisy"]
    assert result["unknown_observations"] >= 1
    assert result["status"] in {"identified", "ambiguous", "budget-exhausted"}
    if result["status"] == "ambiguous":
        assert result["final_hypothesis_count"] >= 2


def test_hash_scenario_reports_capacity_ambiguity(rule_results):
    result = rule_results["hash"]
    assert result["status"] == "ambiguous"
    assert result["final_hypothesis_count"] == 2
    hypotheses = result["hypotheses"]
    differences = {key for key in hypotheses[0] if hypotheses[0][key] != hypotheses[1][key]}
    assert differences == {"flow_table_capacity"}
    assert {item["flow_table_capacity"] for item in hypotheses} == {2, 4}
    assert all(item["hash_buckets"] == 2 for item in hypotheses)
    assert all(item["bucket_capacity"] == 1 for item in hypotheses)


def test_query_lengths_match(rule_results):
    for result in rule_results.values():
        for query in result["queries"]:
            assert len(query["stimuli"]) == len(query["actual"])
            assert query["phase"] in {"learning", "validation"}


def test_baseline_has_validation_checks(rule_results):
    result = rule_results["baseline"]
    assert result["validation_checks"] > 0
    assert any(query["phase"] == "validation" for query in result["queries"])
