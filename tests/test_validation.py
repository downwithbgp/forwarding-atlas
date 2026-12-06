from __future__ import annotations

import json
from pathlib import Path

import pytest

from forwarding_atlas.validation import (
    SchemaValidationError,
    load_schema,
    validate_committed_data,
    validate_file,
    validate_instance,
    validate_yaml_file,
)


def test_schema_exists():
    schema = load_schema("observation")
    assert schema["$schema"].startswith("https://json-schema.org/")


def test_valid_scenario(repo_root: Path):
    validate_file(repo_root / "data" / "synthetic" / "scenarios" / "baseline.json", "synthetic-scenario")


def test_invalid_scenario(repo_root: Path, tmp_path: Path):
    data = json.loads((repo_root / "data" / "synthetic" / "scenarios" / "baseline.json").read_text(encoding="utf-8"))
    del data["learner"]
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SchemaValidationError, match="learner"):
        validate_file(path, "synthetic-scenario")


def test_valid_observation():
    validate_instance(
        {
            "outcome": "forwarded_hardware",
            "egress_port": 2,
            "latency_bucket": "low",
            "note": "",
            "path_class_source": "inferred_timing",
        },
        "observation",
    )


def test_invalid_observation():
    with pytest.raises(SchemaValidationError):
        validate_instance({"outcome": "forwarded_hardware"}, "observation")


def test_registry_yaml_validation(repo_root: Path):
    validate_yaml_file(repo_root / "research" / "hypotheses" / "registry.yaml", "hypothesis-registry")
    validate_yaml_file(repo_root / "experiments" / "specifications" / "registry.yaml", "experiment-registry")


def test_committed_data(repo_root: Path):
    validated = validate_committed_data()
    assert len(validated) >= 7
    schemas = {schema for _, schema in validated}
    assert {"synthetic-scenario", "synthetic-data", "lstar-scenario"} <= schemas


def test_candidate_pool_file(repo_root: Path):
    validate_file(repo_root / "data" / "synthetic" / "candidate-pools.json", "synthetic-data")


def test_missing_schema_raises():
    with pytest.raises(FileNotFoundError):
        load_schema("does-not-exist")
