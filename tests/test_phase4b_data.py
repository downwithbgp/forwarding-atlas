from __future__ import annotations

import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def _load_yaml(relative: str):
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def test_reclamation_ledger_schema():
    schema = json.loads((ROOT / "schemas/hardware-reclamation.schema.json").read_text(encoding="utf-8"))
    data = _load_yaml("research/hardware-reclamation/ledger.yaml")
    Draft202012Validator(schema).validate(data)


def test_reclamation_resource_ids_are_unique():
    data = _load_yaml("research/hardware-reclamation/ledger.yaml")
    ids = [resource["id"] for resource in data["resources"]]
    assert len(ids) == len(set(ids)), "duplicate resource ids"
    assert data["gaps"], "gaps must be preserved"


def test_reclamation_source_references_exist():
    corpus = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    known = {source["id"] for source in corpus["sources"]}
    data = _load_yaml("research/hardware-reclamation/ledger.yaml")
    missing = [
        (resource["id"], source)
        for resource in data["resources"]
        for source in resource["sources"]
        if source not in known
    ]
    assert not missing, f"unknown source references: {missing}"


def test_reclamation_each_resource_has_verification():
    data = _load_yaml("research/hardware-reclamation/ledger.yaml")
    for resource in data["resources"]:
        assert resource["verification_requirements"], resource["id"]
        assert resource["evidence"], resource["id"]
