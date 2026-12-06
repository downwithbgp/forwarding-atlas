from __future__ import annotations

from pathlib import Path

import yaml

from forwarding_atlas.experiments import load_scenario
from forwarding_atlas.inference import core_hypotheses, resource_hypotheses
from forwarding_atlas.validation import validate_yaml_file


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_experiment_registry(repo_root: Path):
    path = repo_root / "experiments" / "specifications" / "registry.yaml"
    validate_yaml_file(path, "experiment-registry")
    experiments = _load(path)["experiments"]
    ids = [item["id"] for item in experiments]
    assert len(ids) == len(set(ids))
    assert len(experiments) == 15
    hypothesis_data = _load(repo_root / "research" / "hypotheses" / "registry.yaml")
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


def test_planned_experiment_backlog(repo_root: Path):
    path = repo_root / "experiments" / "specifications" / "planned.yaml"
    validate_yaml_file(path, "planned-experiment-registry")
    planned = _load(path)["experiments"]
    planned_ids = [item["id"] for item in planned]
    assert len(planned) == 20
    assert len(planned_ids) == len(set(planned_ids))
    assert all(item["status"] == "planned" for item in planned)


def test_hypothesis_registry(repo_root: Path):
    path = repo_root / "research" / "hypotheses" / "registry.yaml"
    validate_yaml_file(path, "hypothesis-registry")
    data = _load(path)
    hypotheses = data["hypotheses"]
    ids = [item["id"] for item in hypotheses]
    assert len(ids) == len(set(ids))
    assert len(hypotheses) == 20
    for hypothesis in hypotheses:
        assert hypothesis["status"] in data["status_legend"]
        assert hypothesis["falsification"].strip()
        assert hypothesis["experiments"]


def test_traceability_graph_is_closed(repo_root: Path):
    experiments = _load(repo_root / "experiments" / "specifications" / "registry.yaml")["experiments"]
    planned = _load(repo_root / "experiments" / "specifications" / "planned.yaml")["experiments"]
    hypotheses = _load(repo_root / "research" / "hypotheses" / "registry.yaml")["hypotheses"]
    existing_ids = {item["id"] for item in experiments}
    planned_ids = {item["id"] for item in planned}
    assert not (existing_ids & planned_ids)
    all_ids = existing_ids | planned_ids
    hypothesis_ids = {item["id"] for item in hypotheses}

    for hypothesis in hypotheses:
        for experiment_id in hypothesis["experiments"]:
            assert experiment_id in all_ids, f"{hypothesis['id']} -> {experiment_id}"
    for experiment in experiments:
        assert set(experiment["hypothesis_ids"]) <= hypothesis_ids
    for experiment in planned:
        assert set(experiment["hypothesis_ids"]) <= hypothesis_ids
        assert experiment["question_ids"]


def test_synthetic_status_traceability(repo_root: Path):
    experiments = _load(repo_root / "experiments" / "specifications" / "registry.yaml")["experiments"]
    hypotheses = _load(repo_root / "research" / "hypotheses" / "registry.yaml")["hypotheses"]
    model = next(item for item in experiments if item["id"] == "EXP-MODEL-001")
    assert model["phase"] == "I-synthetic"
    class_member = [item for item in hypotheses if item["status"] == "synthetic-class-member-recovered"]
    assert class_member
    for hypothesis in class_member:
        assert "EXP-MODEL-001" in hypothesis["experiments"]
        assert hypothesis["id"] in model["hypothesis_ids"]
    assert [item["id"] for item in hypotheses if item["status"] == "synthetic-supported"] == ["H-017"]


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
