"""Tests that the working manuscript stays honest and traceable.

Three properties are enforced:

1. Every evidence tag used in the text is registered in the traceability appendix.
2. Every citation key exists in the verified bibliography.
3. The manuscript contains no claim of physical results.

The third is a text check, not a semantic one: it catches the specific phrases that would constitute an
overclaim about a device that has never been measured. It cannot catch a subtle rewording, so it is a
guard against regression rather than a proof of honesty.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

MANUSCRIPT = Path("manuscript")
SECTIONS = MANUSCRIPT / "sections"
BIBLIOGRAPHY = Path("research/literature/references.bib")

EVID_TAG = re.compile(r"\\evid\{([^}]+)\}")
CITE = re.compile(r"\\cite[pt]?\{([^}]+)\}")
BIB_KEY = re.compile(r"^@[a-z]+\{([^,]+),", re.MULTILINE)
REGISTER_ROW = re.compile(r"^E(\d+)\s*&", re.MULTILINE)


def _tex_files(root: Path) -> list[Path]:
    return sorted(root.glob("*.tex"))


def _used_tags(repo_root: Path) -> set[str]:
    tags: set[str] = set()
    for path in _tex_files(repo_root / SECTIONS) + [repo_root / "manuscript/main.tex"]:
        for group in EVID_TAG.findall(path.read_text(encoding="utf-8")):
            for tag in group.split(","):
                tags.add(tag.strip())
    return tags


def _registered_tags(repo_root: Path) -> set[str]:
    appendix = repo_root / SECTIONS / "appendix-traceability.tex"
    return {f"E{number}" for number in REGISTER_ROW.findall(appendix.read_text(encoding="utf-8"))}


def test_every_evidence_tag_is_registered(repo_root: Path):
    used = _used_tags(repo_root)
    registered = _registered_tags(repo_root)
    assert used, "no evidence tags found; the tag mechanism may have been removed"
    missing = used - registered
    assert not missing, f"evidence tags used but not registered in the appendix: {sorted(missing)}"


def test_every_registered_tag_is_used(repo_root: Path):
    """A register entry nobody cites is dead weight and invites drift."""

    unused = _registered_tags(repo_root) - _used_tags(repo_root)
    assert not unused, f"tags registered but never used: {sorted(unused)}"


def test_every_citation_exists_in_the_bibliography(repo_root: Path):
    bib_keys = set(BIB_KEY.findall((repo_root / BIBLIOGRAPHY).read_text(encoding="utf-8")))
    assert len(bib_keys) > 50, "bibliography looks truncated"
    used: set[str] = set()
    for path in _tex_files(repo_root / SECTIONS):
        for group in CITE.findall(path.read_text(encoding="utf-8")):
            for key in group.split(","):
                used.add(key.strip())
    missing = used - bib_keys
    assert not missing, f"cited but absent from the bibliography: {sorted(missing)}"


def test_manuscript_does_not_claim_physical_results(repo_root: Path):
    """Guard the boundary: no sentence may report a measurement on the real device."""

    forbidden = [
        "we measured the er-x",
        "our measurements of the er-x",
        "the er-x achieved",
        "we measured the mt7621",
        "on the production router we observed",
        "our er-x measurements show",
    ]
    text = "\n".join(
        path.read_text(encoding="utf-8").lower()
        for path in _tex_files(repo_root / SECTIONS) + [repo_root / "manuscript/main.tex"]
    )
    for phrase in forbidden:
        assert phrase not in text, f"manuscript contains a physical-result claim: {phrase!r}"


def test_manuscript_states_the_absence_of_physical_evidence(repo_root: Path):
    text = (repo_root / MANUSCRIPT / "main.tex").read_text(encoding="utf-8")
    assert "No physical experiment has been performed" in text
    assert "never been contacted" in text


def test_manuscript_makes_no_novelty_claim(repo_root: Path):
    text = "\n".join(
        path.read_text(encoding="utf-8").lower()
        for path in _tex_files(repo_root / SECTIONS) + [repo_root / "manuscript/main.tex"]
    )
    for phrase in ("to our knowledge", "for the first time", "novel approach", "we are the first"):
        assert phrase not in text, f"manuscript makes a novelty claim: {phrase!r}"


@pytest.mark.parametrize("section", ["01-problem", "05-identifiability", "07-synthetic", "09-physical"])
def test_required_sections_exist(repo_root: Path, section: str):
    assert (repo_root / SECTIONS / f"{section}.tex").exists()


def test_manuscript_declares_synthetic_scope(repo_root: Path):
    text = (repo_root / MANUSCRIPT / "main.tex").read_text(encoding="utf-8").lower()
    assert "synthetic and off-device evidence only" in text
