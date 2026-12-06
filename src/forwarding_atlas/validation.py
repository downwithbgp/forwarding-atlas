"""JSON Schema loading and validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


class SchemaValidationError(ValueError):
    """Raised when an instance does not satisfy its schema."""


SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas"


def schema_path(name: str) -> Path:
    if not name.endswith(".json"):
        name = f"{name}.schema.json"
    path = SCHEMA_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"schema not found: {path}")
    return path


def load_schema(name: str) -> dict[str, Any]:
    return json.loads(schema_path(name).read_text(encoding="utf-8"))


def validate_instance(instance: Any, schema_name: str) -> None:
    schema = load_schema(schema_name)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.path))
    if not errors:
        return
    details = []
    for error in errors[:8]:
        location = "/".join(str(item) for item in error.absolute_path) or "<root>"
        details.append(f"{location}: {error.message}")
    raise SchemaValidationError(f"{schema_name}: {len(errors)} validation error(s); " + "; ".join(details))


def validate_file(path: str | Path, schema_name: str) -> None:
    instance = json.loads(Path(path).read_text(encoding="utf-8"))
    try:
        validate_instance(instance, schema_name)
    except SchemaValidationError as exc:
        raise SchemaValidationError(f"{path}: {exc}") from exc


def validate_yaml_file(path: str | Path, schema_name: str) -> None:
    import yaml  # development-only dependency

    instance = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    try:
        validate_instance(instance, schema_name)
    except SchemaValidationError as exc:
        raise SchemaValidationError(f"{path}: {exc}") from exc


def validate_committed_data() -> list[tuple[str, str]]:
    """Validate committed JSON/YAML artifacts. Return (path, schema) pairs on success."""

    validated: list[tuple[str, str]] = []
    root = SCHEMA_DIR.parent
    for path in sorted((root / "data" / "synthetic" / "scenarios").glob("*.json")):
        validate_file(path, "synthetic-scenario")
        validated.append((str(path), "synthetic-scenario"))
    for path in sorted((root / "data" / "manifests").glob("*.json")):
        validate_file(path, "run-manifest")
        validated.append((str(path), "run-manifest"))
    candidate_pools = root / "data" / "synthetic" / "candidate-pools.json"
    if candidate_pools.exists():
        validate_file(candidate_pools, "synthetic-data")
        validated.append((str(candidate_pools), "synthetic-data"))
    lstar = root / "data" / "synthetic" / "lstar.json"
    if lstar.exists():
        validate_file(lstar, "lstar-scenario")
        validated.append((str(lstar), "lstar-scenario"))
    return validated
