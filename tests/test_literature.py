from __future__ import annotations

import csv
import re
from pathlib import Path


def _bib_entries(text: str) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    index = 0
    while True:
        start = text.find("@", index)
        if start == -1:
            break
        depth = 0
        end = None
        for position in range(start, len(text)):
            char = text[position]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    end = position + 1
                    break
        assert end is not None, "unbalanced BibTeX braces"
        entry = text[start:end]
        match = re.match(r"@\w+\{([^,]+),", entry)
        assert match, entry[:80]
        entries.append((match.group(1).strip(), entry))
        index = end
    return entries


def test_bibliography_is_unique_and_resolvable(repo_root: Path):
    text = (repo_root / "research" / "literature" / "references.bib").read_text(encoding="utf-8")
    entries = _bib_entries(text)
    keys = [key for key, _ in entries]
    assert len(entries) == 71
    assert len(keys) == len(set(keys))
    for key, entry in entries:
        assert re.search(r"\btitle\s*=", entry), key
        assert re.search(r"\byear\s*=", entry), key
        assert re.search(r"\b(author|editor)\s*=", entry) or key.startswith("rfc"), key
        assert re.search(r"\b(doi|url|note|howpublished)\s*=", entry), key


def test_matrix_covers_bibliography(repo_root: Path):
    bib_text = (repo_root / "research" / "literature" / "references.bib").read_text(encoding="utf-8")
    bib_keys = {key for key, _ in _bib_entries(bib_text)}
    matrix_path = repo_root / "research" / "literature" / "matrix.csv"
    with matrix_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 58
    required = {
        "id",
        "citation_key",
        "year",
        "theme",
        "research_question",
        "methodology",
        "platform",
        "instrumentation",
        "key_findings",
        "limitations",
        "relevance",
        "overlap",
    }
    assert set(rows[0]) == required
    for row in rows:
        assert row["citation_key"] in bib_keys, row["citation_key"]
        assert row["year"].isdigit()
        assert all(row[field].strip() for field in required)


def test_rfc_9004_is_not_srv6(repo_root: Path):
    text = (repo_root / "research" / "literature" / "references.bib").read_text(encoding="utf-8")
    match = re.search(r"@misc\{rfc9004,.*?\n\}", text, re.S)
    assert match
    assert "Back-to-Back" in match.group(0)
    assert "SRv6" not in match.group(0)


def test_no_duplicate_dois(repo_root: Path):
    text = (repo_root / "research" / "literature" / "references.bib").read_text(encoding="utf-8")
    dois = re.findall(r"\bdoi\s*=\s*\{([^}]+)\}", text, re.I)
    normalised = [item.strip().lower() for item in dois]
    assert len(normalised) == len(set(normalised))
