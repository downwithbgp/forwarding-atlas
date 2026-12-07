"""One-shot evaluation of the frozen phase2c-v1 learner on the withheld specification."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from dataclasses import asdict
from pathlib import Path

from forwarding_atlas.manifest import build_run_manifest, write_json
from forwarding_atlas.phase2c.attribution import AttributionContext
from forwarding_atlas.phase2c.contract import CONTRACT_VERSION, Level1Status, Shape
from forwarding_atlas.phase2c.datasets import ScenarioSpec, generate
from forwarding_atlas.phase2c.detector import infer_layered
from forwarding_atlas.phase2c.evaluation import _score_one
from forwarding_atlas.phase2c.protocol import DEFAULT_PROTOCOL


class FrozenLearner:
    def predict(self, observations, context=None):
        return infer_layered(observations, context=context, config=DEFAULT_PROTOCOL)


def _scenarios(path: Path):
    rows = json.loads(path.read_text())
    scenarios = []
    for row in rows:
        context = AttributionContext(
            apparatus_controlled=row["apparatus_controlled"],
            apparatus_changed=row["apparatus_changed"],
            dut_changed=row["dut_changed"],
            environment_changed=row["environment_changed"],
        )
        spec = ScenarioSpec(
            id=row["id"],
            kind=row["kind"],
            n=row["n"],
            seed=row["seed"],
            effect=row["effect"],
            change_at=row["change_at"],
            noise=row["noise"],
            loss_before=row["loss_before"],
            loss_after=row["loss_after"],
            context=context,
            expected_status=Level1Status(row["expected_status"]),
            expected_shape=Shape(row["expected_shape"]),
            note=row.get("note", ""),
        )
        scenarios.append(generate(spec))
    return scenarios


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    spec_path = repo / "spec" / "phase2c" / "confirmatory-spec.json"
    raw = spec_path.read_bytes()
    scenarios = _scenarios(spec_path)
    learner = FrozenLearner()
    metrics = _score_one(scenarios, learner)
    outcomes = []
    for scenario in scenarios:
        inference = learner.predict(scenario.observations, context=scenario.context)
        outcomes.append(
            {
                "id": scenario.id,
                "kind": scenario.kind,
                "expected_status": scenario.expected_status.value,
                "expected_shape": scenario.expected_shape.value,
                "observed_status": inference.level1.status.value,
                "observed_shape": inference.level2.shape.value,
                "change_index": inference.level1.change_index,
                "p_value": inference.level1.p_value,
                "source": inference.level4.source.value,
            }
        )
    document = {
        "schema_version": "0.1.0",
        "experiment": "phase2c-confirmatory",
        "status": "completed",
        "contract_version": CONTRACT_VERSION,
        "spec_path": "spec/phase2c/confirmatory-spec.json",
        "spec_sha256": hashlib.sha256(raw).hexdigest(),
        "config": asdict(DEFAULT_PROTOCOL),
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
        },
        "metrics": metrics,
        "outcomes": outcomes,
    }
    manifest = build_run_manifest(
        run_id="phase2c-confirmatory-0",
        experiment={
            "id": "phase2c-confirmatory",
            "hash": document["spec_sha256"],
            "candidate_pool_id": "not-applicable: withheld synthetic specification",
            "learner": "phase2c-v1",
        },
        seed=0,
        result=document,
        host_label="redacted",
        cwd=repo,
    )
    output = repo / "analysis" / "results"
    write_json(output / "phase2c-confirmatory.json", document)
    write_json(output / "phase2c-confirmatory.manifest.json", manifest)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
