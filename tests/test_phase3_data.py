from __future__ import annotations

import json
import re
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
    assert "0xc00" in data["addressing"]["ppe_base_upstream"]
    assert "0xe00" in data["addressing"]["ppe_base_vendor"]
    for register in data["registers"]:
        width = register["width"]
        for field in register["fields"]:
            msb, lsb = field["bits"]
            assert 0 <= lsb <= msb < width, (register["id"], field["name"], field["bits"])
        if "vendor_fe_offset" in register:
            assert register["offset_base"] == "ppe_base_upstream", register["id"]
            assert register["vendor_fe_offset_base"] == "fe_base", register["id"]
            assert register["vendor_fe_offset"] - register["offset"] == 0xC00, register["id"]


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


def test_capability_ledger_schema():
    schema = json.loads((ROOT / "schemas/capability-ledger.schema.json").read_text(encoding="utf-8"))
    data = _load_yaml("research/silicon-discovery/capability-ledger.yaml")
    Draft202012Validator(schema).validate(data)


def test_capability_ledger_ranks_and_ids():
    data = _load_yaml("research/silicon-discovery/capability-ledger.yaml")
    ids = [candidate["id"] for candidate in data["candidates"]]
    assert len(ids) == len(set(ids)), "duplicate candidate ids"
    ranks = sorted(candidate["rank"] for candidate in data["candidates"])
    assert ranks == list(range(1, len(ranks) + 1)), f"ranks are not 1..N: {ranks}"
    false_ids = [lead["id"] for lead in data["false_leads"]]
    assert len(false_ids) == len(set(false_ids)), "duplicate false-lead ids"


def test_capability_ledger_references_exist():
    corpus = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    known_sources = {source["id"] for source in corpus["sources"]}
    primitives = _load_yaml("platforms/mediatek/mt7621/primitives.yaml")
    known_primitives = {primitive["id"] for primitive in primitives["primitives"]}
    ledger = _load_yaml("research/silicon-discovery/capability-ledger.yaml")

    bad_sources = [
        (candidate["id"], source)
        for candidate in ledger["candidates"] + ledger["false_leads"]
        for source in candidate["sources"]
        if source not in known_sources
    ]
    bad_primitives = [
        (candidate["id"], primitive)
        for candidate in ledger["candidates"]
        for primitive in candidate["related_primitives"]
        if primitive not in known_primitives
    ]
    assert not bad_sources, f"unknown source references: {bad_sources}"
    assert not bad_primitives, f"unknown primitive references: {bad_primitives}"


def test_source_corpus_structure():
    data = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    ids = [source["id"] for source in data["sources"]]
    assert len(ids) == len(set(ids)), "duplicate source ids"
    for source in data["sources"]:
        assert source.get("id") and source.get("kind")
        assert source.get("access") in {"local", "remote"}, source["id"]
        assert source.get("access_date") == "2026-12-07", source["id"]
        for item in source.get("files", []):
            digest = item.get("sha256")
            if digest is not None:
                assert re.fullmatch(r"[0-9a-f]{64}", digest), (source["id"], item.get("path"), digest)
    assert data["gaps"], "source corpus must preserve its gaps"


def test_primitive_foe_fields_exist_in_codec():
    import importlib.util

    spec = importlib.util.spec_from_file_location("foe_codec", ROOT / "tools/foe_codec.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    known = {field.name for fmt in module.FORMATS.values() for field in fmt.fields}
    catalog = _load_yaml("platforms/mediatek/mt7621/primitives.yaml")
    missing = [
        (primitive["id"], field)
        for primitive in catalog["primitives"]
        for field in primitive["foe_fields"]
        if field not in known
    ]
    assert not missing, f"unknown FOE fields: {missing}"


def test_ipv6_applicability_features_declare_claim_scope():
    matrix = _load_yaml("platforms/mediatek/mt7621/silicon-applicability.yaml")
    features = [feature for feature in matrix["features"] if feature["id"].startswith("ppe-ipv6")]
    assert features
    allowed = {
        "silicon",
        "upstream-generic",
        "upstream-mt7621",
        "edgeos-historical",
        "edgeos-3.0.1",
        "owner-device",
    }
    for feature in features:
        assert feature.get("claim_scope") in allowed, feature["id"]
        if feature.get("claim_scope") == "silicon":
            assert feature["evidence_label"] in {"EXPERIMENTALLY-VERIFIED", "LIVE-OBSERVED"}, feature["id"]
