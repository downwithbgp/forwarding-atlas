from __future__ import annotations

import json
from pathlib import Path

from forwarding_atlas.manifest import (
    build_run_manifest,
    environment_fingerprint,
    git_info,
    read_json,
    stable_hash,
    utc_now,
    write_json,
)
from forwarding_atlas.validation import validate_instance


def test_environment_fingerprint_is_publishable():
    fingerprint = environment_fingerprint(host_label="test-host")
    assert fingerprint["host_label"] == "test-host"
    assert "hostname" not in fingerprint
    assert "username" not in fingerprint
    assert "user" not in fingerprint
    assert "path" not in fingerprint
    assert isinstance(fingerprint["python_version"], str)
    assert isinstance(fingerprint["kernel"], str)
    encoded = json.dumps(fingerprint, sort_keys=True)
    assert ("/" + "home/") not in encoded
    assert "hostname" not in encoded.lower()
    assert "username" not in encoded.lower()


def test_stable_hash_is_deterministic_and_sensitive():
    value = {"b": [1, 2], "a": "x"}
    assert stable_hash(value) == stable_hash({"a": "x", "b": [1, 2]})
    assert stable_hash(value) != stable_hash({"a": "x", "b": [1, 2, 3]})


def test_git_info(repo_root: Path):
    info = git_info(repo_root)
    assert info["commit"] is not None
    assert info["short_commit"] is not None
    assert isinstance(info["dirty"], bool)


def test_manifest_schema_and_unknown_count():
    result = {
        "status": "in_progress",
        "observations": [
            {"outcome": "forwarded_hardware"},
            {"outcome": "unknown"},
            {"outcome": "unknown"},
        ],
    }
    manifest = build_run_manifest(
        run_id="test-run",
        experiment={
            "id": "test",
            "hash": "abc",
            "candidate_pool_id": "test-pool",
            "learner": "rule",
        },
        seed=0,
        result=result,
        host_label="test-host",
        created_at="2026-12-06T00:00:00Z",
    )
    validate_instance(manifest, "run-manifest")
    assert manifest["result"]["unknown_count"] == 2
    assert manifest["result"]["observation_count"] == 3
    assert manifest["result"]["result_hash"] == stable_hash(result)


def test_write_and_read_json(tmp_path: Path):
    path = tmp_path / "value.json"
    write_json(path, {"b": 2, "a": 1})
    assert read_json(path) == {"a": 1, "b": 2}
    assert path.read_text(encoding="utf-8").endswith("\n")


def test_utc_now_is_zulu():
    value = utc_now()
    assert value.endswith("Z")
    assert "T" in value
