#!/usr/bin/env python3
"""Oracle-blind random-pool evaluation.

This is a negative/qualification experiment: the candidate pool is generated randomly over a broad
packet-feature space, without using the hidden DUT configuration or the hand-designed flow pairs.
It tests whether the exact recovery observed with the oracle-informed pool survives a pool that was
not designed around the answer.

Run from the repository root:

    python3 tools/oracle_blind_eval.py --seed 0
"""

from __future__ import annotations

import argparse
import random
import time
from pathlib import Path
from typing import Any

from forwarding_atlas.core import (
    SCHEMA_VERSION,
    AdvanceTime,
    FlushFlows,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    StimulusSequence,
)
from forwarding_atlas.dut import SyntheticDut
from forwarding_atlas.experiments import load_scenario
from forwarding_atlas.inference import RuleLearner, core_hypotheses
from forwarding_atlas.manifest import build_run_manifest, stable_hash, write_json


def random_packet(rng: random.Random, index: int) -> Packet:
    return Packet(
        frame_len=rng.choice([64, 128, 256, 512, 1024, 1200, 1518]),
        protocol=rng.choice([Protocol.UDP, Protocol.TCP, Protocol.ICMPV6]),
        src_addr=f"2001:db8:100::{index}",
        dst_addr=f"2001:db8:200::{index}",
        src_port=rng.randrange(1024, 65535),
        dst_port=rng.randrange(1, 65535),
        flow_label=rng.choice([0, 1, 7, 12345]),
        traffic_class=rng.choice([0, 46, 255]),
        hop_limit=rng.choice([1, 2, 64, 255]),
        extension_headers=rng.choice([(), ("hop_by_hop",), ("destination_options",)]),
        fragmented=rng.choice([False, False, True]),
        vlan_tags=rng.choice([(), (100,), (100, 200)]),
        srv6=rng.choice([False, False, True]),
        vxlan=rng.choice([False, False, True]),
        payload_tag=rng.choice(["default", "blocked"]),
    )


def random_pool(seed: int, count: int = 20, max_length: int = 6) -> list[StimulusSequence]:
    rng = random.Random(seed)
    pool: list[StimulusSequence] = []
    for _ in range(count):
        length = rng.randint(2, max_length)
        sequence: list[Any] = []
        for index in range(length):
            roll = rng.random()
            if roll < 0.72:
                sequence.append(SendPacket(random_packet(rng, index + 1)))
            elif roll < 0.84:
                sequence.append(AdvanceTime(rng.choice([1, 2, 4])))
            elif roll < 0.94:
                sequence.append(SetOffload(rng.choice([True, False])))
            else:
                sequence.append(FlushFlows())
        pool.append(tuple(sequence))
    return pool


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="analysis/results")
    args = parser.parse_args()

    repo = Path(args.root).resolve()
    scenario = load_scenario(repo / "data" / "synthetic" / "scenarios" / "baseline.json")
    pool = random_pool(args.seed)
    dut = SyntheticDut(scenario.dut_config)
    learner = RuleLearner(pool, hypotheses=core_hypotheses(), max_queries=10)
    started = time.monotonic()
    identification = learner.run(dut)
    elapsed = time.monotonic() - started

    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "scenario_id": "oracle-blind-random",
        "learner": "rule",
        "status": identification.status,
        "initial_hypothesis_count": identification.initial_hypothesis_count,
        "final_hypothesis_count": identification.final_hypothesis_count,
        "unknown_observations": identification.unknown_observations,
        "validation_checks": identification.validation_checks,
        "identified": identification.identified.to_dict() if identification.identified else None,
        "hypotheses": [item.to_dict() for item in identification.hypotheses],
        "queries": [item.to_dict() for item in identification.queries],
        "observations": [observation.to_dict() for query in identification.queries for observation in query.actual],
        "oracle_blind": True,
        "pool_seed": args.seed,
        "pool_size": len(pool),
        "pool_hash": stable_hash([[stimulus.to_dict() for stimulus in sequence] for sequence in pool]),
        "elapsed_seconds": round(elapsed, 3),
    }
    experiment = {
        "id": "oracle-blind-random",
        "hash": result["pool_hash"],
        "candidate_pool_id": "random-oracle-blind",
        "learner": "rule",
    }
    manifest = build_run_manifest(
        run_id=f"oracle-blind-{args.seed}",
        experiment=experiment,
        seed=args.seed,
        result=result,
        host_label="redacted",
        cwd=repo,
    )
    result["manifest"] = manifest
    out = Path(args.out)
    write_json(out / "oracle-blind.json", result)
    write_json(out / "oracle-blind.manifest.json", manifest)
    print(
        {
            "status": result["status"],
            "final_hypothesis_count": result["final_hypothesis_count"],
            "unknown_observations": result["unknown_observations"],
            "pool_size": result["pool_size"],
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
