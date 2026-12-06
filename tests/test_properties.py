from __future__ import annotations

import random
from pathlib import Path

from forwarding_atlas.core import (
    AdvanceTime,
    FlushFlows,
    LatencyBucket,
    Observation,
    Outcome,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    observations_compatible,
)
from forwarding_atlas.dut import SyntheticDut, SyntheticDutConfig
from forwarding_atlas.experiments import load_candidate_pool, load_scenario
from forwarding_atlas.hashing import flow_hash
from forwarding_atlas.inference import RuleLearner, core_hypotheses, hypothesis_from_config
from forwarding_atlas.manifest import stable_hash


def random_packet(rng: random.Random, index: int) -> Packet:
    return Packet(
        frame_len=rng.choice([64, 128, 256, 512, 1024, 1518]),
        protocol=rng.choice([Protocol.UDP, Protocol.TCP, Protocol.ICMPV6]),
        src_addr=f"2001:db8:1::{index}",
        dst_addr=f"2001:db8:2::{index}",
        src_port=10000 + index,
        dst_port=20000 + index,
        flow_label=rng.choice([0, 1, 7]),
        traffic_class=rng.choice([0, 46, 255]),
        hop_limit=rng.choice([1, 2, 64, 255]),
        extension_headers=rng.choice([(), ("hop_by_hop",), ("destination_options",)]),
        fragmented=rng.choice([False, False, True]),
        vlan_tags=rng.choice([(), (100,)]),
        srv6=rng.choice([False, False, True]),
        vxlan=rng.choice([False, False, True]),
        payload_tag=rng.choice(["default", "blocked"]),
    )


def random_sequence(rng: random.Random, length: int = 15):
    sequence = []
    for index in range(length):
        kind = rng.random()
        if kind < 0.65:
            sequence.append(SendPacket(random_packet(rng, index + 1)))
        elif kind < 0.80:
            sequence.append(AdvanceTime(rng.choice([1, 2, 4])))
        elif kind < 0.90:
            sequence.append(SetOffload(rng.choice([True, False])))
        else:
            sequence.append(FlushFlows())
    return tuple(sequence)


def test_dut_determinism_on_random_sequences():
    for seed in range(20):
        rng = random.Random(seed)
        sequence = random_sequence(rng)
        config = SyntheticDutConfig(
            flow_table_capacity=rng.choice([2, 4]),
            hash_buckets=rng.choice([1, 2]),
            bucket_capacity=rng.choice([1, 2]),
            idle_timeout_ticks=rng.choice([2, 4]),
            warmup_packets=rng.choice([1, 2]),
            on_table_full=rng.choice(["software_fallback", "evict_lru"]),
            flush_on_offload_change=rng.choice([True, False]),
        )
        first = SyntheticDut(config).execute_sequence(sequence)
        second = SyntheticDut(config).execute_sequence(sequence)
        assert first == second


def test_flow_count_never_exceeds_capacity():
    for seed in range(20):
        rng = random.Random(seed + 1000)
        sequence = random_sequence(rng, length=25)
        config = SyntheticDutConfig(flow_table_capacity=rng.choice([1, 2, 4]))
        dut = SyntheticDut(config)
        for stimulus in sequence:
            dut.execute(stimulus)
            assert dut.oracle_snapshot()["flow_count"] <= config.flow_table_capacity


def test_learner_never_eliminates_in_class_truth(repo_root: Path):
    pool = load_candidate_pool("baseline", repo_root / "data" / "synthetic" / "candidate-pools.json")
    configs = [
        SyntheticDutConfig(),
        SyntheticDutConfig(
            allow_vlan=False,
            flow_table_capacity=2,
            idle_timeout_ticks=2,
            warmup_packets=2,
        ),
        SyntheticDutConfig(
            max_frame_len=1024,
            allowed_protocols=(Protocol.UDP,),
            allow_srv6=True,
            flow_table_capacity=4,
            idle_timeout_ticks=4,
            warmup_packets=1,
        ),
    ]
    for config in configs:
        truth = hypothesis_from_config(config)
        assert truth is not None
        learner = RuleLearner(pool, hypotheses=core_hypotheses(), max_queries=10)
        result = learner.run(SyntheticDut(config))
        assert result.status != "inconsistent"
        if result.status == "identified":
            assert result.hypotheses[0] == truth
        else:
            assert truth in result.hypotheses


def test_unknown_compatibility_is_one_sided():
    known = Observation(Outcome.FORWARDED_HARDWARE, egress_port=2, latency_bucket=LatencyBucket.LOW)
    unknown = Observation(Outcome.UNKNOWN, latency_bucket=LatencyBucket.UNKNOWN)
    assert unknown.is_unknown
    assert observations_compatible(known, unknown)
    assert not observations_compatible(unknown, known)


def test_flow_hash_range():
    rng = random.Random(0)
    for _ in range(500):
        key = (
            "udp",
            "2001:db8::1",
            "2001:db8::2",
            rng.randrange(65536),
            rng.randrange(65536),
        )
        buckets = rng.choice([1, 2, 4, 8])
        assert 0 <= flow_hash(key, buckets) < buckets


def test_manifest_hash_sensitivity():
    value = {"sequence": [1, 2, 3]}
    assert stable_hash(value) == stable_hash({"sequence": [1, 2, 3]})
    assert stable_hash(value) != stable_hash({"sequence": [1, 2, 3, 4]})


def test_scenario_roundtrip(repo_root: Path):
    scenario = load_scenario(repo_root / "data" / "synthetic" / "scenarios" / "baseline.json")
    assert scenario.to_dict()["id"] == scenario.id
    assert scenario.to_dict()["dut_config"]["flow_table_capacity"] == 4
