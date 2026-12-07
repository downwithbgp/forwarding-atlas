from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_phase4b2_artifacts_exist():
    paths = [
        "spec/phase4b2/requirements.md",
        "spec/phase4b2/design.md",
        "spec/phase4b2/tasks.md",
        "spec/phase4b2/traceability.md",
        "docs/phase4b2/review.md",
        "docs/phase4b2/foe-inquiry.md",
        "docs/phase4b2/readiness.md",
        "docs/phase4b2/campaign-ranking.md",
        "docs/phase4b2/pr-integration.md",
        "experiments/hardware/proposed/acl-ipv6-classification.md",
    ]
    missing = [path for path in paths if not (ROOT / path).exists()]
    assert not missing, f"missing Phase IV-B.2 artifacts: {missing}"


def test_review_records_blocking_and_vendor_findings():
    text = _text("docs/phase4b2/review.md")
    assert "A1" in text and "A4" in text and "A5" in text and "C1" in text
    assert "vendor" in text.lower()
    assert "no VTCR lock" in text
    assert "sa_20261207_182425_000000000_8c28447b2a59" in text


def test_foe_inquiry_is_draft_only_and_targeted():
    text = _text("docs/phase4b2/foe-inquiry.md")
    assert "Not sent" in text
    assert "get_maintainer.pl" in text
    assert "nbd@nbd.name" in text
    assert "9200-9279" in text
    assert "not asserting a bug" in text


def test_experiment_is_blocked_and_target_specific():
    text = _text("experiments/hardware/proposed/acl-ipv6-classification.md")
    assert "Blocked readiness draft" in text
    assert "vendor" in text.lower()
    assert "no VTCR lock" in text
    assert "inconclusive" in text
    assert "No register" in text
    assert "counter" in text.lower()


def test_readiness_names_d2_and_unresolved_equipment():
    text = _text("docs/phase4b2/readiness.md")
    assert "RECOVERY_REQUIRED" in text
    assert "edgeos-vxlan" in text
    assert "VLAN isolation alone is insufficient" in text
    assert "Raspberry Pi" in text
    assert "No physical action authorized" in text


def test_campaign_ranking_has_all_candidates_and_no_benchmark():
    text = _text("docs/phase4b2/campaign-ranking.md")
    for marker in ("A —", "B —", "C —", "D —", "E —"):
        assert marker in text
    assert "throughput benchmark" in text
    assert "No campaign is authorized" in text


def test_pr_integration_preserves_signed_history():
    text = _text("docs/phase4b2/pr-integration.md")
    assert "merge commits" in text.lower()
    assert "no history rewrite" in text.lower()
    assert "No PR is merged" in text
    assert "#2" in text and "#3" in text and "#4" in text and "#5" in text
