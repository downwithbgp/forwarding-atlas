"""Synthetic scenarios, candidate pools and reproducible demonstrations."""

from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .core import (
    SCHEMA_VERSION,
    AdvanceTime,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
    Stimulus,
    StimulusSequence,
    sequence_from_dicts,
    sequence_to_dicts,
)
from .dut import NoisyObserver, SyntheticDut, SyntheticDutConfig
from .inference import IdentificationResult, RuleLearner, hypotheses_for_class
from .manifest import build_run_manifest, stable_hash, write_json
from .mealy import MealyLearner, validate_machine_against_oracle

# ---------------------------------------------------------------------------
# Packet templates


def _flow_packet(index: int, **overrides: Any) -> Packet:
    values: dict[str, Any] = {
        "src_addr": f"2001:db8:1::{index}",
        "dst_addr": f"2001:db8:2::{index}",
        "src_port": 10000 + index,
        "dst_port": 20000 + index,
    }
    values.update(overrides)
    return Packet(**values)


def packet_templates() -> dict[str, Packet]:
    """Return the synthetic packet library.

    Flows A-D are chosen for the synthetic hash: under two buckets, B and C collide and A and D
    collide; under one bucket, all collide. This gives the candidate pool a chance to distinguish
    hash-bucket and bucket-capacity hypotheses.
    """

    a = _flow_packet(1, frame_len=256)
    b = _flow_packet(2, frame_len=256)
    c = _flow_packet(3, frame_len=256)
    d = _flow_packet(7, frame_len=256)
    return {
        "a": a,
        "b": b,
        "c": c,
        "d": d,
        "large": _flow_packet(4, frame_len=1200),
        "max": _flow_packet(5, frame_len=1518),
        "tcp": _flow_packet(10, frame_len=256, protocol=Protocol.TCP),
        "icmp": _flow_packet(11, frame_len=256, protocol=Protocol.ICMPV6, src_port=0, dst_port=0),
        "ext": _flow_packet(12, frame_len=256, extension_headers=("hop_by_hop",)),
        "frag": _flow_packet(13, frame_len=256, fragmented=True),
        "vlan": _flow_packet(14, frame_len=256, vlan_tags=(100,)),
        "srv6": _flow_packet(15, frame_len=256, srv6=True),
        "vxlan": _flow_packet(16, frame_len=256, vxlan=True),
        # Same 5-tuple as A, different payload tag: used for the misspecification scenario.
        "blocked": _flow_packet(1, frame_len=256, payload_tag="blocked"),
    }


def _send(name: str, packets: dict[str, Packet]) -> SendPacket:
    return SendPacket(packets[name])


def _seq(*items: Stimulus | str) -> StimulusSequence:
    """Build a sequence; strings are packet template names and are converted to SendPacket."""

    packets = packet_templates()
    result: list[Stimulus] = []
    for item in items:
        if isinstance(item, str):
            result.append(_send(item, packets))
        else:
            result.append(item)
    return tuple(result)


def candidate_pool(pool_id: str) -> list[StimulusSequence]:
    """Return a deterministic candidate pool for a scenario."""

    core: list[StimulusSequence] = [
        _seq("a", "a"),
        _seq("a", "a", "a"),
        _seq("large", "large"),
        _seq("max", "max"),
        _seq("tcp", "tcp"),
        _seq("icmp", "icmp"),
        _seq("ext", "ext"),
        _seq("frag", "frag"),
        _seq("vlan", "vlan"),
        _seq("srv6", "srv6"),
        _seq("vxlan", "vxlan"),
        _seq("a", "a", AdvanceTime(1), "a"),
        _seq("a", "a", AdvanceTime(2), "a"),
        _seq("a", "a", AdvanceTime(4), "a"),
        _seq("a", "a", SetOffload(False), SetOffload(True), "a"),
        _seq("a", "b", "c", "c"),
        _seq("a", "blocked", "blocked"),
    ]
    resource: list[StimulusSequence] = [
        _seq("a", "a"),
        _seq("a", "b", "b"),
        _seq("b", "c", "c"),
        _seq("a", "d", "d"),
        _seq("a", "b", "c", "c"),
        _seq("a", "b", "c", "a", "a"),
        _seq("a", "b", "c", "d", "a", "a"),
        _seq("a", "b", "c", "d", "d"),
    ]
    if pool_id in {"baseline", "noisy", "misspecified"}:
        return core
    if pool_id == "ambiguous":
        # Remove the SRv6 probes so allow_srv6 remains observationally ambiguous.
        return [sequence for sequence in core if not _sequence_contains(sequence, "srv6")]
    if pool_id == "hash":
        return resource
    raise ValueError(f"unknown candidate pool id: {pool_id!r}")


def _sequence_contains(sequence: StimulusSequence, packet_name: str) -> bool:
    packet = packet_templates()[packet_name]
    return any(isinstance(item, SendPacket) and item.packet == packet for item in sequence)


def candidate_pool_document() -> dict[str, Any]:
    ids = ["baseline", "ambiguous", "misspecified", "noisy", "hash"]
    return {
        "schema_version": SCHEMA_VERSION,
        "description": "Deterministic synthetic candidate pools; generated from code and versioned.",
        "pools": {pool_id: [sequence_to_dicts(sequence) for sequence in candidate_pool(pool_id)] for pool_id in ids},
    }


def load_candidate_pool(pool_id: str, path: str | Path | None = None) -> list[StimulusSequence]:
    """Load a pool from the committed JSON document, or generate it if absent."""

    candidate_path = Path(path or "data/synthetic/candidate-pools.json")
    if candidate_path.exists():
        document = json.loads(candidate_path.read_text(encoding="utf-8"))
        raw = document["pools"][pool_id]
        return [sequence_from_dicts(item) for item in raw]
    return candidate_pool(pool_id)


# ---------------------------------------------------------------------------
# Scenarios


@dataclass(slots=True)
class Scenario:
    id: str
    title: str
    description: str
    dut_config: SyntheticDutConfig
    candidate_pool_id: str
    learner: dict[str, Any]
    observer: dict[str, Any]
    seed: int
    hypothesis_class: str = "core"
    notes: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scenario:
        return cls(
            id=data["id"],
            title=data["title"],
            description=data.get("description", ""),
            dut_config=SyntheticDutConfig.from_dict(data["dut_config"]),
            candidate_pool_id=data["candidate_pool_id"],
            learner=dict(data["learner"]),
            observer=dict(data.get("observer", {"type": "clean"})),
            seed=int(data.get("seed", 0)),
            hypothesis_class=data.get("hypothesis_class", "core"),
            notes=data.get("notes", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "dut_config": self.dut_config.to_dict(),
            "candidate_pool_id": self.candidate_pool_id,
            "learner": self.learner,
            "observer": self.observer,
            "seed": self.seed,
            "hypothesis_class": self.hypothesis_class,
            "notes": self.notes,
        }


def load_scenario(path: str | Path) -> Scenario:
    return Scenario.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def _observer_for(scenario: Scenario) -> SyntheticDut | NoisyObserver:
    dut = SyntheticDut(scenario.dut_config)
    if scenario.observer.get("type") == "noisy":
        return NoisyObserver(
            dut,
            unknown_every=int(scenario.observer.get("unknown_every", 4)),
            seed=int(scenario.observer.get("seed", 0)),
        )
    return dut


def _manifest_for(
    scenario: Scenario,
    result: dict[str, Any],
    *,
    learner_name: str,
    seed: int,
    host_label: str,
    cwd: str | Path | None,
) -> dict[str, Any]:
    experiment = {
        "id": scenario.id,
        "hash": stable_hash(scenario.to_dict()),
        "candidate_pool_id": scenario.candidate_pool_id,
        "learner": learner_name,
    }
    return build_run_manifest(
        run_id=f"{scenario.id}-{learner_name}-{seed}",
        experiment=experiment,
        seed=seed,
        result=result,
        host_label=host_label,
        cwd=cwd,
    )


def run_rule_scenario(
    scenario: Scenario,
    *,
    candidate_path: str | Path | None = None,
    host_label: str = "redacted",
    cwd: str | Path | None = None,
    seed: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    if scenario.learner.get("type", "rule") != "rule":
        raise ValueError(f"{scenario.id}: expected a rule learner scenario")
    pool = load_candidate_pool(scenario.candidate_pool_id, candidate_path)
    learner = RuleLearner(
        candidate_pool=pool,
        hypotheses=hypotheses_for_class(scenario.hypothesis_class),
        max_queries=int(scenario.learner.get("max_queries", 12)),
    )
    observer = _observer_for(scenario)
    started = time.monotonic()
    identification: IdentificationResult = learner.run(observer)
    elapsed = time.monotonic() - started

    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "scenario_id": scenario.id,
        "learner": "rule",
        "status": identification.status,
        "initial_hypothesis_count": identification.initial_hypothesis_count,
        "final_hypothesis_count": identification.final_hypothesis_count,
        "unknown_observations": identification.unknown_observations,
        "validation_checks": identification.validation_checks,
        "identified": identification.identified.to_dict() if identification.identified else None,
        "hypotheses": [item.to_dict() for item in identification.hypotheses],
        "queries": [item.to_dict() for item in identification.queries],
        "discriminating_candidates": identification.discriminating_candidates,
        "observations": [observation.to_dict() for query in identification.queries for observation in query.actual],
        "oracle_ground_truth": observer.oracle_snapshot(),
        "elapsed_seconds": round(elapsed, 3),
    }
    effective_seed = scenario.seed if seed is None else seed
    manifest = _manifest_for(
        scenario,
        result,
        learner_name="rule",
        seed=effective_seed,
        host_label=host_label,
        cwd=cwd,
    )
    result["manifest"] = manifest
    return result, manifest


def load_lstar_scenario(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data


def _held_out_sequences(
    alphabet: tuple[Stimulus, ...],
    seed: int,
    count: int,
    max_length: int,
    min_length: int = 1,
) -> list[StimulusSequence]:
    if min_length < 1 or min_length > max_length:
        raise ValueError("min_length must be between 1 and max_length")
    rng = random.Random(seed)
    sequences: list[StimulusSequence] = []
    for _ in range(count):
        length = rng.randint(min_length, max_length)
        sequences.append(tuple(rng.choice(alphabet) for _ in range(length)))
    return sequences


def run_lstar_scenario(
    data: dict[str, Any],
    *,
    host_label: str = "redacted",
    cwd: str | Path | None = None,
    seed: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    effective_data = dict(data)
    if seed is not None:
        effective_data["seed"] = seed
        effective_data["held_out_seed"] = seed + 1000
    config = SyntheticDutConfig.from_dict(effective_data["dut_config"])
    dut = SyntheticDut(config, record_events=False)
    alphabet = tuple(sequence_from_dicts([item])[0] for item in effective_data["alphabet"])
    learner = MealyLearner(
        alphabet=alphabet,
        max_depth=int(effective_data.get("max_depth", 3)),
        random_walks=int(effective_data.get("random_walks", 80)),
        max_random_length=int(effective_data.get("max_random_length", 8)),
        seed=int(effective_data.get("seed", 0)),
    )
    started = time.monotonic()
    learning = learner.learn(dut)
    elapsed = time.monotonic() - started

    held_out = _held_out_sequences(
        alphabet,
        seed=int(effective_data.get("held_out_seed", effective_data.get("seed", 0) + 1000)),
        count=int(effective_data.get("held_out_walks", 150)),
        max_length=int(effective_data.get("held_out_max_length", 8)),
        min_length=int(effective_data.get("held_out_min_length", 1)),
    )
    matched, total, mismatches = validate_machine_against_oracle(learning.machine, dut, held_out)
    scenario_id = effective_data.get("id", "lstar")
    ci_low = max(0.0, 1.0 - 3.0 / total) if total and not mismatches else None
    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "scenario_id": scenario_id,
        "learner": "lstar",
        "status": "learned" if not mismatches else "held-out-mismatch",
        "observation_count": learning.observations_collected,
        "learning": learning.to_dict(),
        "held_out": {
            "matched": matched,
            "total": total,
            "accuracy": matched / total if total else None,
            "ci_low": ci_low,
            "ci_method": "rule_of_three_one_sided_95" if ci_low is not None else None,
            "min_length": int(effective_data.get("held_out_min_length", 1)),
            "max_length": int(effective_data.get("held_out_max_length", 8)),
            "mismatches": mismatches[:10],
            "mismatch_count": len(mismatches),
        },
        "oracle_ground_truth": dut.oracle_snapshot(),
        "elapsed_seconds": round(elapsed, 3),
    }
    experiment = {
        "id": scenario_id,
        "hash": stable_hash(effective_data),
        "candidate_pool_id": "lstar-alphabet",
        "learner": "lstar",
    }
    manifest = build_run_manifest(
        run_id=f"{scenario_id}-{int(effective_data.get('seed', 0))}",
        experiment=experiment,
        seed=int(effective_data.get("seed", 0)),
        result=result,
        host_label=host_label,
        cwd=cwd,
    )
    result["manifest"] = manifest
    return result, manifest


def run_demo(
    out_dir: str | Path = "analysis/results",
    *,
    seed: int = 0,
    host_label: str = "redacted",
    root: str | Path | None = None,
) -> dict[str, Any]:
    repo = Path(root or Path.cwd())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scenario_dir = repo / "data" / "synthetic" / "scenarios"
    candidate_path = repo / "data" / "synthetic" / "candidate-pools.json"
    summary: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": None,
        "scenarios": {},
    }
    for scenario_id in ("baseline", "ambiguous", "misspecified", "noisy", "hash"):
        scenario = load_scenario(scenario_dir / f"{scenario_id}.json")
        result, manifest = run_rule_scenario(scenario, candidate_path=candidate_path, host_label=host_label, cwd=repo)
        write_json(out / f"{scenario_id}-rule.json", result)
        write_json(out / f"{scenario_id}-rule.manifest.json", manifest)
        summary["scenarios"][scenario_id] = {
            "status": result["status"],
            "hypothesis_class": scenario.hypothesis_class,
            "final_hypothesis_count": result["final_hypothesis_count"],
            "unknown_observations": result["unknown_observations"],
            "elapsed_seconds": result["elapsed_seconds"],
        }

    lstar_data = load_lstar_scenario(repo / "data" / "synthetic" / "lstar.json")
    lstar_result, lstar_manifest = run_lstar_scenario(lstar_data, host_label=host_label, cwd=repo, seed=seed)
    write_json(out / "lstar.json", lstar_result)
    write_json(out / "lstar.manifest.json", lstar_manifest)
    summary["scenarios"]["lstar"] = {
        "status": lstar_result["status"],
        "state_count": lstar_result["learning"]["state_count"],
        "held_out_accuracy": lstar_result["held_out"]["accuracy"],
        "elapsed_seconds": lstar_result["elapsed_seconds"],
    }
    from .manifest import utc_now

    summary["seed"] = seed
    summary["generated_at"] = utc_now()
    write_json(out / "summary.json", summary)
    return summary
