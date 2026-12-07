from __future__ import annotations

import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def _load_yaml(relative: str):
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def test_ipv6_ledger_schema():
    schema = json.loads((ROOT / "schemas/capability-ledger.schema.json").read_text(encoding="utf-8"))
    data = _load_yaml("research/ipv6-native/ledger.yaml")
    Draft202012Validator(schema).validate(data)


def test_ipv6_ledger_ranks_and_ids_are_unique():
    data = _load_yaml("research/ipv6-native/ledger.yaml")
    ids = [candidate["id"] for candidate in data["candidates"]]
    assert len(ids) == len(set(ids)), "duplicate candidate ids"
    ranks = sorted(candidate["rank"] for candidate in data["candidates"])
    assert ranks == list(range(1, len(ranks) + 1)), f"ranks are not 1..N: {ranks}"
    false_ids = [lead["id"] for lead in data["false_leads"]]
    assert len(false_ids) == len(set(false_ids)), "duplicate false-lead ids"


def test_ipv6_ledger_source_references_exist():
    corpus = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    known = {source["id"] for source in corpus["sources"]}
    data = _load_yaml("research/ipv6-native/ledger.yaml")
    missing = [
        (candidate["id"], source)
        for candidate in data["candidates"] + data["false_leads"]
        for source in candidate["sources"]
        if source not in known
    ]
    assert not missing, f"unknown source references: {missing}"


def test_ipv6_ledger_primitive_references_exist():
    primitives = _load_yaml("platforms/mediatek/mt7621/primitives.yaml")
    known = {primitive["id"] for primitive in primitives["primitives"]}
    data = _load_yaml("research/ipv6-native/ledger.yaml")
    missing = [
        (candidate["id"], primitive)
        for candidate in data["candidates"]
        for primitive in candidate["related_primitives"]
        if primitive not in known
    ]
    assert not missing, f"unknown primitive references: {missing}"
