#!/usr/bin/env python3
"""Offline capability validator for the MT7621 primitive catalog.

The validator maps a small policy description to documented primitives and returns
``representable``, ``unknown``, ``unsupported`` or ``invalid``. It performs no hardware access and
has no FOE/register write backend.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
PRIMITIVES = ROOT / "platforms/mediatek/mt7621/primitives.yaml"

OPERATION_TO_PRIMITIVE = {
    "ipv4_5tuple": "match-ipv4-5tuple",
    "ipv6_3tuple": "match-ipv6-3tuple",
    "ipv6_5tuple": "match-ipv6-5tuple",
    "vlan_match": "parse-vlan",
    "static_match": "match-static-entry",
    "ipv4_nat": "translate-ipv4-nat",
    "l4_port": "translate-l4-port",
    "l2_rewrite": "rewrite-mac",
    "vlan_transform": "vlan-insert-remove",
    "pppoe": "parse-pppoe",
    "tunnel_decap": "tunnel-decap",
    "vxlan_decap": "vxlan-decap",
    "multi_ppe": "multi-ppe",
    "dscp": "dscp-remark",
    "dispatch_port": "dispatch-port",
    "dispatch_cpu": "dispatch-cpu",
    "queue": "select-queue",
    "dynamic_entry": "foe-entry-create",
    "aging": "foe-aging",
    "accounting": "foe-accounting",
    "cache": "foe-cache",
}

UNSUPPORTED_STATUSES = {"demonstrably_unsupported", "unsupported_by_current_driver"}
UNKNOWN_STATUSES = {
    "potentially_dormant",
    "potentially_undocumented",
    "potentially_composable",
    "present_but_unused",
    "applicability_uncertain",
}


def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class PrimitiveCatalog:
    def __init__(self, path: Path = PRIMITIVES):
        data = _load(path)
        self.primitives = {item["id"]: item for item in data["primitives"]}

    def get(self, primitive_id: str) -> dict[str, Any] | None:
        return self.primitives.get(primitive_id)


def _flatten(policy: dict[str, Any]) -> list[str]:
    operations: list[str] = []
    for key in ("match", "transform", "dispatch", "state"):
        value = policy.get(key, [])
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, list):
            raise ValueError(f"policy.{key} must be a list or string")
        operations.extend(str(item) for item in value)
    return operations


def validate_policy(policy: dict[str, Any], catalog: PrimitiveCatalog | None = None) -> dict[str, Any]:
    if not isinstance(policy, dict):
        return {"status": "invalid", "reasons": ["policy must be a mapping"], "required_primitives": []}
    catalog = catalog or PrimitiveCatalog()
    try:
        operations = _flatten(policy)
    except ValueError as exc:
        return {"status": "invalid", "reasons": [str(exc)], "required_primitives": []}

    required: list[str] = []
    unknown_operations: list[str] = []
    for operation in operations:
        primitive_id = OPERATION_TO_PRIMITIVE.get(operation)
        if primitive_id is None:
            unknown_operations.append(operation)
        elif primitive_id not in required:
            required.append(primitive_id)

    if unknown_operations:
        return {
            "status": "invalid",
            "reasons": [f"unknown operation(s): {', '.join(sorted(unknown_operations))}"],
            "required_primitives": required,
        }

    missing = [primitive_id for primitive_id in required if catalog.get(primitive_id) is None]
    if missing:
        return {
            "status": "unsupported",
            "reasons": [f"primitive(s) not in catalog: {', '.join(missing)}"],
            "required_primitives": required,
        }

    unsupported = []
    unknown = []
    for primitive_id in required:
        primitive = catalog.get(primitive_id)
        status = primitive["capability_status"]
        if status in UNSUPPORTED_STATUSES:
            unsupported.append(primitive_id)
        elif status in UNKNOWN_STATUSES:
            unknown.append(primitive_id)

    if unsupported:
        return {
            "status": "unsupported",
            "reasons": [f"unsupported primitive(s): {', '.join(unsupported)}"],
            "required_primitives": required,
            "unsupported_primitives": unsupported,
            "unknown_primitives": unknown,
        }
    if unknown:
        return {
            "status": "unknown",
            "reasons": [f"unresolved primitive(s): {', '.join(unknown)}"],
            "required_primitives": required,
            "unsupported_primitives": [],
            "unknown_primitives": unknown,
        }
    return {
        "status": "representable",
        "reasons": [
            "all required primitives are implemented in the inspected source; EdgeOS exposure may still be unknown",
        ],
        "required_primitives": required,
        "unsupported_primitives": [],
        "unknown_primitives": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline MT7621 capability validator (no hardware access)")
    parser.add_argument("--policy", required=True, help="JSON policy file")
    parser.add_argument("--catalog", default=str(PRIMITIVES), help="primitive catalog YAML")
    args = parser.parse_args(argv)

    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    result = validate_policy(policy, PrimitiveCatalog(Path(args.catalog)))
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "representable" else 1


if __name__ == "__main__":
    sys.exit(main())
