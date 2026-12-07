"""Repository structure, document encoding/typography, and read-only test bank hygiene checks."""

from __future__ import annotations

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
    "scripts/README.md",
    "tests/README.md",
    "unit-tests/README.md",
    "reports/README.md",
)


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


if __name__ == "__main__":
    unittest.main()
