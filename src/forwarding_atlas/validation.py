"""JSON Schema loading and validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .core import stimulus_from_dict
from .dut import SyntheticDutConfig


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


def _validate_stimulus_objects(path: Path, sequences: list[list[dict[str, Any]]]) -> None:
    for sequence_index, sequence in enumerate(sequences):
        for stimulus_index, item in enumerate(sequence):
            try:
                stimulus_from_dict(item)
            except Exception as exc:  # noqa: BLE001 - convert to a validation error
                raise SchemaValidationError(
                    f"{path}: stimulus {sequence_index}/{stimulus_index} is invalid: {exc}"
                ) from exc


def validate_committed_data(root: str | Path | None = None) -> list[tuple[str, str]]:
    """Validate committed JSON/YAML artifacts under ``root``.

    ``root`` defaults to the repository root inferred from the package location. The function
    validates schemas and also constructs the synthetic configuration/stimuli so that typos which
    the coarse schemas cannot express are caught before publication.
    """

    base = Path(root) if root is not None else SCHEMA_DIR.parent
    validated: list[tuple[str, str]] = []

    for path in sorted((base / "data" / "synthetic" / "scenarios").glob("*.json")):
        validate_file(path, "synthetic-scenario")
        document = json.loads(path.read_text(encoding="utf-8"))
        try:
            SyntheticDutConfig.from_dict(document["dut_config"])
        except Exception as exc:  # noqa: BLE001 - convert to a validation error
            raise SchemaValidationError(f"{path}: invalid dut_config: {exc}") from exc
        validated.append((str(path), "synthetic-scenario"))

    candidate_pools = base / "data" / "synthetic" / "candidate-pools.json"
    if candidate_pools.exists():
        validate_file(candidate_pools, "synthetic-data")
        document = json.loads(candidate_pools.read_text(encoding="utf-8"))
        _validate_stimulus_objects(
            candidate_pools,
            [sequence for sequences in document["pools"].values() for sequence in sequences],
        )
        validated.append((str(candidate_pools), "synthetic-data"))

    lstar = base / "data" / "synthetic" / "lstar.json"
    if lstar.exists():
        validate_file(lstar, "lstar-scenario")
        document = json.loads(lstar.read_text(encoding="utf-8"))
        try:
            SyntheticDutConfig.from_dict(document["dut_config"])
            _validate_stimulus_objects(lstar, [document["alphabet"]])
        except SchemaValidationError:
            raise
        except Exception as exc:  # noqa: BLE001 - convert to a validation error
            raise SchemaValidationError(f"{lstar}: invalid L* scenario: {exc}") from exc
        validated.append((str(lstar), "lstar-scenario"))

    analysis_results = base / "analysis" / "results"
    for path in sorted(analysis_results.glob("*.manifest.json")):
        validate_file(path, "run-manifest")
        validated.append((str(path), "run-manifest"))
    for path in sorted(analysis_results.glob("*.json")):
        if path.name.endswith(".manifest.json") or path.name == "summary.json":
            continue
        if path.name == "identifiability.json":
            validate_file(path, "identifiability-result")
            validated.append((str(path), "identifiability-result"))
            continue
        if path.name == "phase2b-selector-correction.json":
            validate_file(path, "selector-correction")
            validated.append((str(path), "selector-correction"))
            continue
        if path.name == "efficiency.json":
            validate_file(path, "efficiency-result")
            validated.append((str(path), "efficiency-result"))
            continue
        if path.name == "measurement-qualification.json":
            validate_file(path, "measurement-qualification")
            validated.append((str(path), "measurement-qualification"))
            continue
        if path.name == "phase2b-linux-surrogate.json":
            validate_file(path, "linux-surrogate")
            validated.append((str(path), "linux-surrogate"))
            continue
        if path.name == "phase2b-detection-limits.json":
            validate_file(path, "detection-limits")
            validated.append((str(path), "detection-limits"))
            continue
        if path.name == "phase2c-confirmatory.json":
            validate_file(path, "phase2c-confirmatory")
            validated.append((str(path), "phase2c-confirmatory"))
            continue
        validate_file(path, "synthetic-result")
        validated.append((str(path), "synthetic-result"))

    lstar_result = analysis_results / "lstar.json"
    if lstar_result.exists():
        document = json.loads(lstar_result.read_text(encoding="utf-8"))
        validate_instance(document["learning"]["machine"], "model")
        validated.append((str(lstar_result) + "#learning.machine", "model"))

    manifests = base / "data" / "manifests"
    if manifests.exists():
        for path in sorted(manifests.glob("*.json")):
            validate_file(path, "run-manifest")
            validated.append((str(path), "run-manifest"))

    return validated
