"""Repository structure, document encoding/typography, path sync, and test bank hygiene checks."""

from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_SYMBOL_CODES = {
    0x21D2,
    0x2605,
    0x2606,
    0x2713,
    0x2714,
    0x2717,
    0x2718,
    0x26A0,
    0x2705,
    0x274C,
    0x2B50,
    0x2B05,
    0xFE0F,
}
CORE_DOCS = (
    "AGENTS.md",
    "README.md",
    "README_EN.md",
    "codex/codex.md",
    "codex/CURRENT_CHECKPOINT.md",
    "codex/NEXT_GOAL.md",
    "codex/TODO.md",
    "codex/RELEASE_LEDGER.md",
    "codex/contracts/GLOSSARY.md",
    "docs/architecture/README.md",
    "docs/comparison-tests.md",
    "docs/comparison-tests-en.md",
    "scripts/README.md",
    "tests/README.md",
    "unit-tests/README.md",
    "reports/README.md",
)
REPORTS_TOP_WHITELIST = {
    "README.md",
    "MIGRATION_MANIFEST.json",
    "active",
    "epochs",
    "candidates",
    "transactions",
    "archive",
}
LOCAL_ONLY_TOP_DIRS = {"codex", "reports", "tests", "releases"}
FLAT_SCRIPT_RE = re.compile(r"\bscripts/([a-zA-Z0-9_]+\.py)\b")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


class RepoHygieneTests(unittest.TestCase):
    def test_scripts_top_level_has_no_flat_py_or_zip_clutter(self) -> None:
        scripts_dir = PROJECT_ROOT / "scripts"
        top_files = sorted(
            p.name
            for p in scripts_dir.iterdir()
            if (p.is_file() or p.is_symlink()) and not p.name.startswith(".")
        )
        self.assertEqual(top_files, ["README.md", "__init__.py"])

    def test_tests_git_diff_is_empty(self) -> None:
        if not (PROJECT_ROOT / ".git").exists():
            return
        res = subprocess.run(
            ["git", "diff", "HEAD", "--", "tests/"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(res.stdout.strip(), "")

    def test_core_docs_have_no_bad_encoding_or_forbidden_symbols(self) -> None:
        for rel in CORE_DOCS:
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            self.assertEqual(text.count("\ufffd"), 0, f"{rel} contains U+FFFD")
            hits = sorted(
                {
                    ch
                    for ch in text
                    if ord(ch) in FORBIDDEN_SYMBOL_CODES or 0x1F300 <= ord(ch) <= 0x1FAFF
                }
            )
            self.assertEqual(hits, [], f"{rel} contains forbidden symbols: {hits}")

    def test_core_docs_have_no_stale_flat_script_paths(self) -> None:
        stale: list[str] = []
        for rel in CORE_DOCS:
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in FLAT_SCRIPT_RE.finditer(text):
                fname = m.group(1)
                if fname != "__init__.py" and not (PROJECT_ROOT / "scripts" / fname).is_file():
                    stale.append(f"{rel}: scripts/{fname}")
        self.assertEqual(stale, [], f"Stale flat scripts/*.py paths found: {stale}")

    def test_core_docs_have_no_broken_relative_links(self) -> None:
        broken: list[str] = []
        for rel in CORE_DOCS:
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in MD_LINK_RE.finditer(text):
                raw = m.group(1).strip()
                if raw.startswith("<") and raw.endswith(">"):
                    raw = raw[1:-1]
                if not raw or raw.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                target_str = raw.split("#", 1)[0]
                if not target_str:
                    continue
                resolved = (p.parent / target_str).resolve()
                if resolved.exists():
                    continue
                # In clean CI checkouts, local-only gitignored top directories are absent.
                try:
                    rel_target = resolved.relative_to(PROJECT_ROOT)
                except ValueError:
                    broken.append(f"{rel} -> {raw}")
                    continue
                top = rel_target.parts[0] if rel_target.parts else ""
                if top in LOCAL_ONLY_TOP_DIRS and not (PROJECT_ROOT / top).exists():
                    continue
                if rel_target.parts[:2] == ("docs", "architecture") and not (PROJECT_ROOT / "docs" / "architecture").exists():
                    continue
                if rel_target == Path("AGENTS.md") and not (PROJECT_ROOT / "AGENTS.md").exists():
                    continue
                broken.append(f"{rel} -> {raw}")
        self.assertEqual(broken, [], f"Broken relative Markdown links: {broken}")

    def test_agents_md_stays_within_28kb_budget(self) -> None:
        ag = PROJECT_ROOT / "AGENTS.md"
        if ag.is_file():
            self.assertLessEqual(ag.stat().st_size, 28 * 1024)

    def test_reports_top_level_matches_five_bucket_whitelist(self) -> None:
        rep = PROJECT_ROOT / "reports"
        if not rep.is_dir():
            return
        entries = {p.name for p in rep.iterdir() if not p.name.startswith(".")}
        unexpected = sorted(entries - REPORTS_TOP_WHITELIST)
        self.assertEqual(unexpected, [], f"Unexpected top-level entries in reports/: {unexpected}")


if __name__ == "__main__":
    unittest.main()
