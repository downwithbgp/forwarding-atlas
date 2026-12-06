"""Run the identifiability experiments and record the evidence.

Each pair is searched under its defined interface and, where one is declared, under a deliberately
larger interface. The result distinguishes three outcomes that must never be merged:

* **unbounded equivalence** — no permitted intervention separated the pair under the largest
  interface searched, and a state-mapping argument explains why none could;
* **bounded equivalence** — the pair agreed on every intervention of the defined interface and
  separated once the budget grew, so the equivalence was a property of the experiment;
* **distinguishable** — the defined interface already contains a separating intervention.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..manifest import build_run_manifest, stable_hash, write_json
from .interface import Distinguishability, ExperimentalInterface, find_distinction
from .pairs import IdentifiabilityPair, pairs


def _verdict(pair: IdentifiabilityPair, defined: Distinguishability, extended: Distinguishability | None) -> str:
    if defined.distinguished:
        return "distinguishable"
    if extended is None:
        if not pair.equivalence_argument:
            raise ValueError(
                f"{pair.id}: an equivalence claim needs an equivalence_argument; a finite search "
                "cannot establish equivalence on its own"
            )
        return "equivalent-under-declared-interface"
    if extended.distinguished:
        return "bounded-equivalence"
    if not pair.equivalence_argument:
        raise ValueError(
            f"{pair.id}: an equivalence claim needs an equivalence_argument; a finite search "
            "cannot establish equivalence on its own"
        )
    return "unbounded-equivalence"


def _interface_summary(interface: ExperimentalInterface) -> dict[str, Any]:
    return {
        "name": interface.name,
        "description": interface.description,
        "input_alphabet_size": len(interface.alphabet),
        "max_sequence_length": interface.max_sequence_length,
        "sequence_count": interface.sequence_count(),
        "observation_fields": ["outcome", "egress_port", "latency_bucket"],
        "reset_semantics": interface.reset_semantics,
    }


def run_pair(pair: IdentifiabilityPair) -> dict[str, Any]:
    dut_a = pair.factory_a()
    dut_b = pair.factory_b()
    defined = find_distinction(dut_a, dut_b, pair.defined_interface)
    extended = find_distinction(dut_a, dut_b, pair.extended_interface) if pair.extended_interface is not None else None
    return {
        "pair": pair.id,
        "description": pair.description,
        "internal_difference": pair.internal_difference,
        "verdict": _verdict(pair, defined, extended),
        "implication": pair.implication,
        "device_a": dut_a.implementation(),
        "device_b": dut_b.implementation(),
        "defined_interface": _interface_summary(pair.defined_interface),
        "defined_search": defined.to_dict(),
        "extended_interface": (
            _interface_summary(pair.extended_interface) if pair.extended_interface is not None else None
        ),
        "extended_search": extended.to_dict() if extended is not None else None,
    }


def run_all(root: str | Path = ".") -> dict[str, Any]:
    repo = Path(root).resolve()
    results = [run_pair(pair) for pair in pairs()]
    verdicts: dict[str, list[str]] = {}
    for item in results:
        verdicts.setdefault(item["verdict"], []).append(item["pair"])
    total_searches = sum(
        item["defined_search"]["sequences_tested"]
        + (item["extended_search"]["sequences_tested"] if item["extended_search"] else 0)
        for item in results
    )
    summary: dict[str, Any] = {
        "schema_version": "0.1.0",
        "scenario_id": "identifiability",
        "status": "completed",
        "description": (
            "Observational equivalence and distinguishability of device pairs under declared experimental interfaces"
        ),
        "verdict_counts": {name: len(items) for name, items in sorted(verdicts.items())},
        "pairs": results,
        "sequences_searched": total_searches,
        "observation_count": 0,
        "unknown_count": 0,
    }
    experiment = {
        "id": "identifiability",
        "hash": stable_hash(
            {
                "pairs": [item["pair"] for item in results],
                "verdicts": {item["pair"]: item["verdict"] for item in results},
                "sequences_searched": total_searches,
            }
        ),
        # This experiment runs no learner and draws on no candidate pool: it compares two devices
        # directly under an interface. The manifest schema requires string fields, so state that
        # explicitly rather than leaving a null that could read as "unknown".
        "candidate_pool_id": "not-applicable: device-to-device comparison",
        "learner": "not-applicable: no learner involved",
    }
    manifest = build_run_manifest(
        run_id="identifiability-0",
        experiment=experiment,
        seed=0,
        result=summary,
        host_label="redacted",
        cwd=repo,
    )
    summary["manifest"] = manifest
    out = repo / "analysis" / "results"
    write_json(out / "identifiability.json", summary)
    write_json(out / "identifiability.manifest.json", manifest)
    return summary


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(run_all(Path("."))["verdict_counts"], indent=2, sort_keys=True))
