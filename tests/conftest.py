"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from forwarding_atlas.experiments import load_scenario, run_rule_scenario

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def rule_results(repo_root: Path) -> dict[str, dict]:
    """Run each rule-learning scenario once and share the results."""

    results: dict[str, dict] = {}
    candidate_path = repo_root / "data" / "synthetic" / "candidate-pools.json"
    for scenario_id in ("baseline", "ambiguous", "misspecified", "noisy", "hash"):
        scenario = load_scenario(repo_root / "data" / "synthetic" / "scenarios" / f"{scenario_id}.json")
        result, _ = run_rule_scenario(
            scenario,
            candidate_path=candidate_path,
            host_label="test",
            cwd=repo_root,
        )
        results[scenario_id] = result
    return results
