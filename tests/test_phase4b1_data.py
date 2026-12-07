from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _load_yaml(relative: str):
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def test_phase4b1_sources_are_pinned():
    data = _load_yaml("research/silicon-discovery/source-corpus.yaml")
    by_id = {source["id"]: source for source in data["sources"]}
    required = {
        "rfc-mt7530-acl-2021-07-28",
        "rfc-mt7530-acl-followup-2021-07-30",
        "rfc-mt7530-acl-v2-2021-08-01",
        "ralink-switch-gsw-mt7620",
        "mtk-switch-753x-utility",
        "bananapi-mt7531-switch-thread",
        "linux-ba37b7caf1ed-ppe",
    }
    missing = required - set(by_id)
    assert not missing, f"missing Phase IV-B.1 sources: {sorted(missing)}"
    for source_id in required:
        source = by_id[source_id]
        assert source["access"] == "remote", source_id
        assert source["access_date"] == "2026-12-07", source_id
        assert source["url"].startswith("https://"), source_id
        assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"]), source_id
    assert "20210730173511" in by_id["rfc-mt7530-acl-followup-2021-07-30"]["message_id"]
    assert "20210731191023" in by_id["rfc-mt7530-acl-v2-2021-08-01"]["message_id"]


def test_ledger_acl_entries_are_reconciled():
    data = _load_yaml("research/hardware-reclamation/ledger.yaml")
    by_id = {resource["id"]: resource for resource in data["resources"]}
    for resource_id in ("HR-001", "HR-002", "HR-009", "HR-010"):
        assert by_id[resource_id]["evidence_label"] == "SOURCE-DERIVED", resource_id
        assert by_id[resource_id]["status"] == "source_derived", resource_id
    assert "rfc-mt7530-acl-2021-07-28" in by_id["HR-001"]["sources"]
    assert "not arbitrary IPv6 classification" in " ".join(by_id["HR-001"]["evidence"])
    for resource_id in ("HR-009", "HR-010", "HR-011", "HR-012"):
        assert resource_id in by_id
        assert by_id[resource_id]["experiment_risk"] in {"R0", "R1", "R2", "R3", "R4", "R5"}


def test_phase4b1_artifacts_exist():
    paths = [
        "spec/phase4b1/requirements.md",
        "spec/phase4b1/design.md",
        "spec/phase4b1/tasks.md",
        "spec/phase4b1/traceability.md",
        "research/hardware-reclamation/acl-rfc-recovery.md",
        "research/hardware-reclamation/acl-utility-lineage.md",
        "research/hardware-reclamation/acl-architecture.md",
        "research/hardware-reclamation/acl-ipv6-grammar.md",
        "research/hardware-reclamation/acl-offline-model.md",
        "research/hardware-reclamation/acl-policy-compilation.md",
        "research/hardware-reclamation/acl-ppe-composition.md",
        "research/hardware-reclamation/foe-boundary.md",
        "experiments/hardware/proposed/acl-ipv6-classification.md",
    ]
    missing = [path for path in paths if not (ROOT / path).exists()]
    assert not missing, f"missing Phase IV-B.1 artifacts: {missing}"


def test_offline_tools_do_not_import_hardware_access():
    for name in ("tools/acl_codec.py", "tools/acl_policy.py", "tools/foe_boundary.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for forbidden in ("import mmap", "import socket", "import subprocess", "import fcntl", "os.open"):
            assert forbidden not in text, (name, forbidden)


def test_experiment_is_proposal_only():
    text = (ROOT / "experiments/hardware/proposed/acl-ipv6-classification.md").read_text(encoding="utf-8")
    assert "Not authorised" in text or "Not authorized" in text
    assert "not executed" in text.lower()
    assert "no register" in text.lower()
