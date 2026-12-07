from __future__ import annotations

import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def _load_yaml(relative: str):
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def test_silicon_applicability_schema():
    schema = json.loads((ROOT / "schemas/silicon-applicability.schema.json").read_text(encoding="utf-8"))
    data = _load_yaml("platforms/mediatek/mt7621/silicon-applicability.yaml")
    Draft202012Validator(schema).validate(data)


def test_silicon_applicability_source_references_exist():
    corpus = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    known = {source["id"] for source in corpus["sources"]}
    matrix = _load_yaml("platforms/mediatek/mt7621/silicon-applicability.yaml")
    missing = [
        (feature["id"], source)
        for feature in matrix["features"]
        for source in feature["sources"]
        if source not in known
    ]
    assert not missing, f"unknown source references: {missing}"


def test_silicon_applicability_feature_ids_are_unique():
    matrix = _load_yaml("platforms/mediatek/mt7621/silicon-applicability.yaml")
    ids = [feature["id"] for feature in matrix["features"]]
    assert len(ids) == len(set(ids)), "duplicate feature ids"


def test_register_atlas_schema():
    schema = json.loads((ROOT / "schemas/register-atlas.schema.json").read_text(encoding="utf-8"))
    data = _load_yaml("platforms/mediatek/mt7621/registers.yaml")
    Draft202012Validator(schema).validate(data)


def test_register_atlas_bit_ranges_and_ppe_alias_offsets():
    data = _load_yaml("platforms/mediatek/mt7621/registers.yaml")
    for register in data["registers"]:
        width = register["width"]
        for field in register["fields"]:
            msb, lsb = field["bits"]
            assert 0 <= lsb <= msb < width, (register["id"], field["name"], field["bits"])
        if "vendor_offset" in register:
            assert register["vendor_offset"] - register["offset"] == 0xC00, register["id"]


def test_register_atlas_source_references_exist():
    corpus = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    known = {source["id"] for source in corpus["sources"]}
    atlas = _load_yaml("platforms/mediatek/mt7621/registers.yaml")
    missing = [
        (register["id"], source)
        for register in atlas["registers"]
        for source in register["sources"]
        if source not in known
    ]
    assert not missing, f"unknown source references: {missing}"


def test_register_atlas_ids_are_unique():
    atlas = _load_yaml("platforms/mediatek/mt7621/registers.yaml")
    ids = [register["id"] for register in atlas["registers"]]
    assert len(ids) == len(set(ids)), "duplicate register ids"


def test_hardware_primitive_schema():
    schema = json.loads((ROOT / "schemas/hardware-primitive.schema.json").read_text(encoding="utf-8"))
    data = _load_yaml("platforms/mediatek/mt7621/primitives.yaml")
    Draft202012Validator(schema).validate(data)


def test_hardware_primitive_categories_and_ids():
    data = _load_yaml("platforms/mediatek/mt7621/primitives.yaml")
    ids = [primitive["id"] for primitive in data["primitives"]]
    assert len(ids) == len(set(ids)), "duplicate primitive ids"
    categories = {primitive["category"] for primitive in data["primitives"]}
    assert categories == {"parsing", "matching", "transformation", "dispatch", "state"}


def test_hardware_primitive_source_references_exist():
    corpus = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    known = {source["id"] for source in corpus["sources"]}
    catalog = _load_yaml("platforms/mediatek/mt7621/primitives.yaml")
    missing = [
        (primitive["id"], source)
        for primitive in catalog["primitives"]
        for source in primitive["sources"]
        if source not in known
    ]
    assert not missing, f"unknown source references: {missing}"
