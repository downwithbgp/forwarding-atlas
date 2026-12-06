#!/usr/bin/env python3
"""Regenerate committed synthetic fixtures from the code.

Run from the repository root:

    python3 tools/export_fixtures.py

The generated files are the versioned experiment inputs. Regenerate and review the diff whenever the
packet library, candidate pool or scenario configuration changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from forwarding_atlas.core import SCHEMA_VERSION, FlushFlows, SendPacket, SetOffload
from forwarding_atlas.dut import SyntheticDutConfig
from forwarding_atlas.experiments import (
    candidate_pool_document,
    packet_templates,
)
from forwarding_atlas.manifest import write_json


def baseline_config() -> SyntheticDutConfig:
    return SyntheticDutConfig(
        offload_enabled=True,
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
        require_bidirectional=False,
        ineligible_action="software",
        payload_dependent=False,
        payload_block_tag="blocked",
    )


def scenario(
    scenario_id: str,
    title: str,
    description: str,
    config: SyntheticDutConfig,
    pool_id: str,
    *,
    hypothesis_class: str = "core",
    observer: dict | None = None,
    max_queries: int = 10,
    notes: str = "",
) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "id": scenario_id,
        "title": title,
        "description": description,
        "notes": notes,
        "dut_config": config.to_dict(),
        "candidate_pool_id": pool_id,
        "hypothesis_class": hypothesis_class,
        "learner": {"type": "rule", "max_queries": max_queries},
        "observer": observer or {"type": "clean"},
        "seed": 0,
    }


def main() -> int:
    data_dir = ROOT / "data" / "synthetic"
    scenario_dir = data_dir / "scenarios"
    scenario_dir.mkdir(parents=True, exist_ok=True)

    base = baseline_config()
    ambiguous = SyntheticDutConfig(**{**base.to_dict(), "allow_srv6": True})
    misspecified = SyntheticDutConfig(**{**base.to_dict(), "payload_dependent": True, "payload_block_tag": "blocked"})
    hash_config = SyntheticDutConfig(**{**base.to_dict(), "flow_table_capacity": 2, "bucket_capacity": 1})

    scenarios = [
        scenario(
            "baseline",
            "Baseline synthetic forwarding rule",
            "A hidden rule inside the learner's hypothesis class. The learner should identify it exactly.",
            base,
            "baseline",
        ),
        scenario(
            "ambiguous",
            "Ambiguous synthetic rule",
            "The DUT allows SRv6, but the candidate pool contains no SRv6 stimulus. The learner should report a non-singleton ambiguity set rather than fabricate a single answer.",
            ambiguous,
            "ambiguous",
            notes="The only unexercised parameter is allow_srv6.",
        ),
        scenario(
            "misspecified",
            "Misspecified synthetic rule",
            "The DUT makes eligibility depend on payload, a feature outside the learner's hypothesis class. The learner should report inconsistency, not a confident exact match.",
            misspecified,
            "misspecified",
        ),
        scenario(
            "noisy",
            "Baseline rule with a noisy observer",
            "Every fourth packet observation is hidden as UNKNOWN. The learner must preserve the unknowns rather than convert them into negative outcomes.",
            base,
            "noisy",
            observer={"type": "noisy", "unknown_every": 4, "seed": 0},
            max_queries=20,
        ),
        scenario(
            "hash",
            "Resource and hash-bucket inference",
            "The DUT has a finite flow table with two hash buckets and one slot per bucket. The candidate pool focuses on flow placement, bucket contention and table policy.",
            hash_config,
            "hash",
            hypothesis_class="resource",
            notes="The resource hypothesis class fixes eligibility and timers and varies capacity, hash buckets, bucket capacity and table policy.",
        ),
    ]
    for document in scenarios:
        write_json(scenario_dir / f"{document['id']}.json", document)

    write_json(data_dir / "candidate-pools.json", candidate_pool_document())

    packets = packet_templates()
    alphabet = [
        SendPacket(packets["a"]).to_dict(),
        SendPacket(packets["b"]).to_dict(),
        SetOffload(False).to_dict(),
        SetOffload(True).to_dict(),
        FlushFlows().to_dict(),
    ]
    lstar_config = SyntheticDutConfig(
        offload_enabled=True,
        max_frame_len=1518,
        allowed_protocols=("udp", "tcp"),
        allow_fragmented=False,
        allow_extension_headers=False,
        allow_vlan=True,
        allow_srv6=False,
        allow_vxlan=False,
        flow_table_capacity=1,
        hash_buckets=1,
        bucket_capacity=1,
        idle_timeout_ticks=4,
        warmup_packets=1,
        on_table_full="software_fallback",
        flush_on_offload_change=True,
        require_bidirectional=False,
        ineligible_action="software",
        payload_dependent=False,
        payload_block_tag="blocked",
    )
    lstar = {
        "schema_version": SCHEMA_VERSION,
        "id": "lstar-baseline",
        "title": "Active Mealy learning of a small synthetic DUT",
        "description": "A bounded-alphabet L* experiment over a one-entry flow table with explicit offload and flush transitions. Time is intentionally absent from this alphabet; timer learning is a Phase II extension.",
        "dut_config": lstar_config.to_dict(),
        "alphabet": alphabet,
        "max_depth": 3,
        "random_walks": 40,
        "max_random_length": 6,
        "seed": 0,
        "held_out_seed": 1000,
        "held_out_walks": 150,
        "held_out_max_length": 8,
        "held_out_min_length": 4,
    }
    write_json(data_dir / "lstar.json", lstar)
    print(f"wrote fixtures under {data_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
