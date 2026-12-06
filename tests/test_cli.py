from __future__ import annotations

from pathlib import Path

import pytest

from forwarding_atlas.cli import main
from forwarding_atlas.validation import validate_file


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "forwarding-atlas" in capsys.readouterr().out


def test_validate_data(repo_root: Path, capsys):
    assert main(["validate-data", "--root", str(repo_root)]) == 0
    assert "validated" in capsys.readouterr().out


def test_export_candidates(tmp_path: Path):
    target = tmp_path / "candidate-pools.json"
    assert main(["export-candidates", "--out", str(target)]) == 0
    assert target.exists()
    validate_file(target, "synthetic-data")


def test_demo_smoke(repo_root: Path, tmp_path: Path):
    from forwarding_atlas.experiments import run_demo

    summary = run_demo(out_dir=tmp_path, root=repo_root, host_label="test")
    assert summary["scenarios"]["baseline"]["status"] == "identified"
    assert summary["scenarios"]["ambiguous"]["status"] == "ambiguous"
    assert summary["scenarios"]["misspecified"]["status"] == "inconsistent"
    assert summary["scenarios"]["lstar"]["held_out_accuracy"] == 1.0
    for name in (
        "baseline-rule.json",
        "baseline-rule.manifest.json",
        "ambiguous-rule.json",
        "misspecified-rule.json",
        "noisy-rule.json",
        "hash-rule.json",
        "lstar.json",
        "lstar.manifest.json",
        "summary.json",
    ):
        assert (tmp_path / name).exists(), name
    validate_file(tmp_path / "baseline-rule.manifest.json", "run-manifest")
    validate_file(tmp_path / "lstar.manifest.json", "run-manifest")
