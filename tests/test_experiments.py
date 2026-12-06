from __future__ import annotations

from pathlib import Path

import yaml

from forwarding_atlas.experiments import load_scenario
from forwarding_atlas.inference import core_hypotheses, resource_hypotheses
from forwarding_atlas.validation import validate_yaml_file


def test_experiment_registry(repo_root: Path):
    path = repo_root / "experiments" / "specifications" / "registry.yaml"
    validate_yaml_file(path, "experiment-registry")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    experiments = data["experiments"]
    ids = [item["id"] for item in experiments]
    assert len(ids) == len(set(ids))
    assert len(experiments) == 15
    hypothesis_data = yaml.safe_load(
        (repo_root / "research" / "hypotheses" / "registry.yaml").read_text(encoding="utf-8")
    )
    hypothesis_ids = {item["id"] for item in hypothesis_data["hypotheses"]}
    for experiment in experiments:
        assert set(experiment["hypothesis_ids"]) <= hypothesis_ids
        assert len(experiment["competing_explanations"]) >= 2
        assert experiment["positive_control"].strip()
        assert experiment["negative_control"].strip()
        assert experiment["phase"] in {"I-synthetic", "II-proposed"}
        if experiment["phase"] == "II-proposed":
            assert "gate" in experiment["authorization"].lower()
    assert len(core_hypotheses()) == 1024
    assert len(resource_hypotheses()) == 16


def test_hypothesis_registry(repo_root: Path):
    path = repo_root / "research" / "hypotheses" / "registry.yaml"
    validate_yaml_file(path, "hypothesis-registry")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    hypotheses = data["hypotheses"]
    ids = [item["id"] for item in hypotheses]
    assert len(ids) == len(set(ids))
    assert len(hypotheses) == 20
    for hypothesis in hypotheses:
        assert hypothesis["status"] in data["status_legend"]
        assert hypothesis["falsification"].strip()
        assert hypothesis["experiments"]


def test_scenarios_are_loadable(repo_root: Path):
    expected = {
        "baseline": ("core", "baseline"),
        "ambiguous": ("core", "ambiguous"),
        "misspecified": ("core", "misspecified"),
        "noisy": ("core", "noisy"),
        "hash": ("resource", "hash"),
    }
    for scenario_id, (hypothesis_class, pool_id) in expected.items():
        scenario = load_scenario(repo_root / "data" / "synthetic" / "scenarios" / f"{scenario_id}.json")
        assert scenario.hypothesis_class == hypothesis_class
        assert scenario.candidate_pool_id == pool_id
        assert scenario.learner["type"] == "rule"
