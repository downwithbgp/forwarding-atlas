"""Run manifests and environment fingerprints.

Manifests are designed to be publishable: they record code, environment, dependency and result
hashes, but not hostnames, usernames, IP addresses, MAC addresses or paths outside the repository.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from . import __version__


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def stable_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _git(args: list[str]) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def git_info(cwd: str | Path | None = None) -> dict[str, Any]:
    root = str(cwd or Path.cwd())
    commit = _git(["-C", root, "rev-parse", "HEAD"])
    short = _git(["-C", root, "rev-parse", "--short=12", "HEAD"])
    status = _git(["-C", root, "status", "--porcelain"])
    return {
        "commit": commit,
        "short_commit": short,
        "dirty": bool(status),
        "status_hash": stable_hash(status) if status is not None else None,
    }


def _package_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def environment_fingerprint(host_label: str = "redacted") -> dict[str, Any]:
    uname = os.uname()
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "kernel": uname.release,
        "cpu_count": os.cpu_count(),
        "host_label": host_label,
        "packages": {
            "forwarding-atlas": _package_version("forwarding-atlas") or __version__,
            "jsonschema": _package_version("jsonschema"),
        },
    }


def build_run_manifest(
    run_id: str,
    experiment: dict[str, Any],
    seed: int,
    result: dict[str, Any],
    *,
    host_label: str = "redacted",
    cwd: str | Path | None = None,
    created_at: str | None = None,
) -> dict[str, Any]:
    observations = result.get("observations", [])
    observation_count = result.get("observation_count", len(observations))
    unknown_count = result.get("unknown_count", sum(1 for item in observations if item.get("outcome") == "unknown"))
    return {
        "schema_version": "0.1.0",
        "run_id": run_id,
        "created_at": created_at or utc_now(),
        "code": {
            "package_version": __version__,
            **git_info(cwd),
        },
        "environment": environment_fingerprint(host_label=host_label),
        "experiment": experiment,
        "seed": seed,
        "result": {
            "observation_count": observation_count,
            "unknown_count": unknown_count,
            "status": result.get("status"),
            "result_hash": stable_hash(result),
        },
    }


def write_json(path: str | Path, value: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))
