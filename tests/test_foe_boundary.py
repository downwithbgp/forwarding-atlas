from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import foe_boundary  # noqa: E402


def test_entry_115_is_the_missing_boundary_crossing():
    report = foe_boundary.build_report()
    assert report.computed_per_block == (12, 25, 38, 51, 76, 89, 102, 115)
    assert report.source_per_block == (12, 25, 38, 51, 76, 89, 102)
    assert report.missing_per_block == (115,)
    assert report.extra_per_block == ()


def test_entry_115_byte_range_and_crossing():
    assert foe_boundary.entry_byte_range(115) == (9200, 9279)
    assert foe_boundary.crosses_boundary(115)
    assert foe_boundary.entry_byte_range(114) == (9120, 9199)
    assert not foe_boundary.crosses_boundary(114)


def test_source_list_entries_all_cross_a_boundary():
    for index in foe_boundary.SOURCE_SKIP_LIST:
        assert foe_boundary.crosses_boundary(index), index


def test_reserved_counts_and_usable_arithmetic():
    report = foe_boundary.build_report()
    assert report.computed_reserved == 1024
    assert report.source_reserved == 896
    assert report.usable_if_computed == 15360
    assert report.usable_if_source == 15488


def test_no_fixed_base_offset_reproduces_the_source_list():
    assert foe_boundary.base_offsets_reproducing_source() == ()


def test_maintainer_question_is_not_a_bug_assertion():
    question = foe_boundary.maintainer_question()
    assert "115" in question
    assert "9200-9279" in question
    assert "not asserting a bug" in question


def test_report_is_serialisable():
    report = foe_boundary.build_report().as_dict()
    assert report["entry_115_range"] == (9200, 9279)
    assert report["entry_115_crosses"] is True
    assert report["offsets_reproducing_source"] == ()


def test_vendor_64_byte_layout_has_no_crossings():
    assert foe_boundary.per_block_crossings(128, stride=64) == ()
    assert foe_boundary.entry_byte_range(115, stride=64) == (7360, 7423)
