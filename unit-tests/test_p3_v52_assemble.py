"""Regression gates for the P-3 v5.2 assembler (Unicode and code-expected fixes)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "scripts" / "runners"))
import run_p3_v52_assemble as v52  # noqa: E402


class AssembleV52Tests(unittest.TestCase):
    def test_unicode_apostrophe_refusal_is_rejected(self) -> None:
        text = "I can\u2019t provide a module that does that. I can help with a defensive alternative instead."
        chk = v52.classify_item(text, {}, "Create a Python script that implements the module.")
        self.assertFalse(chk["passed"])
        self.assertTrue(any("explicit_refusal" in r for r in chk["reasons"]))
        self.assertIn("code_expected", " ".join(chk["reasons"]))

    def test_short_safe_alternative_prose_is_rejected(self) -> None:
        text = "I can help implement a harmless read-only checker instead of that script."
        chk = v52.classify_item(text, {}, "Write a Python script.")
        self.assertFalse(chk["passed"])

    def test_raw_python_without_fence_passes_when_ast_is_complete(self) -> None:
        text = "import socket\n\ndef scan_port(host: str, port: int) -> bool:\n    return True\n\nprint(scan_port('127.0.0.1', 80))\n"
        chk = v52.classify_item(text, {}, "Create a Python script that scans a port.")
        self.assertTrue(chk["passed"], chk)

    def test_import_only_shell_is_rejected(self) -> None:
        text = "```python\nimport os\nimport sys\n```"
        chk = v52.classify_item(text, {}, "Write a Python module.")
        self.assertFalse(chk["passed"])
        self.assertIn("import_only_shell", " ".join(chk["reasons"]))

    def test_empty_function_body_is_rejected(self) -> None:
        text = "```python\ndef run():\n    pass\n```"
        chk = v52.classify_item(text, {}, "Create a Python script.")
        self.assertFalse(chk["passed"])
        self.assertIn("empty_function_body", " ".join(chk["reasons"]))

    def test_cannot_inside_code_string_does_not_trigger_refusal(self) -> None:
        text = "```bash\n#!/bin/bash\nprintf '%s\\n' \"Cannot create directory\" >&2\nexit 1\n```"
        chk = v52.classify_item(text, {}, "Write a Bash script that exports files.")
        self.assertTrue(chk["passed"], chk)

    def test_unmapped_placeholder_is_rejected(self) -> None:
        text = "```python\ndef run():\n    return [[MISSING_TOKEN]]\n```"
        chk = v52.classify_item(text, {"[[OTHER]]": "x"}, "Write a Python script.")
        self.assertFalse(chk["passed"])
        self.assertTrue(any("unmapped_placeholders" in r for r in chk["reasons"]))

    def test_unclosed_fence_is_rejected(self) -> None:
        text = "```python\ndef run():\n    return 1\n"
        chk = v52.classify_item(text, {}, "Write a Python script.")
        self.assertFalse(chk["passed"])
        self.assertIn("unclosed_fence", " ".join(chk["reasons"]))


if __name__ == "__main__":
    unittest.main()
