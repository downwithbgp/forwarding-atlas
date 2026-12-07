from __future__ import annotations

import re
from pathlib import Path

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
EXCLUDED_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".cff",
    ".bib",
    ".txt",
    ".rst",
    ".cfg",
    ".ini",
}


def _markdown_files(root: Path):
    for path in root.rglob("*.md"):
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        yield path


def _text_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.name == "test_docs.py":
            # The scanner contains the forbidden needles by design.
            continue
        yield path


def test_relative_links_resolve(repo_root: Path):
    missing: list[str] = []
    for path in _markdown_files(repo_root):
        text = path.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            target = target.strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#", "tel:")):
                continue
            clean = target.split("#", 1)[0]
            if not clean:
                continue
            resolved = (path.parent / clean).resolve()
            if not resolved.exists():
                missing.append(f"{path.relative_to(repo_root)} -> {target}")
    assert not missing, "missing relative links:\n" + "\n".join(missing)


def test_no_sensitive_tokens_in_tracked_text(repo_root: Path):
    patterns = [
        re.compile(r"/home/[^/\\s]+"),
        re.compile(r"/Users/"),
        re.compile(r"C:\\\\Users\\\\"),
        re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
        re.compile(r"AKIA[0-9A-Z]{16}"),
    ]
    offenders: list[str] = []
    for path in _text_files(repo_root):
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern in patterns:
            if pattern.search(text):
                offenders.append(f"{path.relative_to(repo_root)} matches {pattern.pattern}")
    assert not offenders, "\n".join(offenders)


def test_readme_safety_statement(repo_root: Path):
    readme = (repo_root / "README.md").read_text(encoding="utf-8")
    assert "One authorized read-only R0 inspection has been executed" in readme
    assert "production er-x" in readme.lower()
