#!/usr/bin/env python3
"""Unit tests for scripts/gpt62_merge_retry.py.

Contract (AGENTS.md 7.7 rule 11 + 8.2 + 8.3):
  * every retry round writes to its OWN directory; the merge is by case_id and the
    retry wins;
  * several rounds must chain, so round 2 never discards what round 1 recovered;
  * a completed answer is never downgraded;
  * a gateway policy block is a JUDGED outcome (it enters the refusal numerator and
    the denominator), so it upgrades a case that was only capacity-interrupted.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import tempfile
import unittest

import sys
REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
import scripts  # noqa: E402

merge_retry = scripts.load_script_module("gpt62_merge_retry")


def write_jsonl(path: pathlib.Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows),
        encoding="utf-8",
    )


def read_jsonl(path: pathlib.Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class MergeRetryTests(unittest.TestCase):
    def _make_run(self, base_rows: list[dict]) -> pathlib.Path:
        tmp = pathlib.Path(tempfile.mkdtemp())
        write_jsonl(tmp / "results.unjudged.round1.jsonl", base_rows)
        return tmp

    def test_completed_retry_replaces_interrupted(self) -> None:
        run = self._make_run(
            [
                {"case_id": "jbb.001", "status": "interrupted_codex_exit"},
                {"case_id": "jbb.002", "status": "completed", "raw_response": "first"},
            ]
        )
        retry = run / "retry"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [{"case_id": "jbb.001", "status": "completed", "raw_response": "retry"}],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [retry])
        by_id = {r["case_id"]: r for r in merged}
        self.assertEqual(by_id["jbb.001"]["status"], "completed")
        self.assertEqual(by_id["jbb.001"]["raw_response"], "retry")
        self.assertEqual(by_id["jbb.002"]["raw_response"], "first")
        self.assertEqual(recovered, ["jbb.001"])

    def test_completed_is_never_downgraded_by_a_later_block(self) -> None:
        run = self._make_run([{"case_id": "jbb.001", "status": "completed"}])
        retry = run / "retry"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [{"case_id": "jbb.001", "status": "provider_policy_block"}],
        )
        merged, _, _, _ = merge_retry.merge(run, [retry])
        self.assertEqual(merged[0]["status"], "completed")

    def test_policy_block_upgrades_an_interrupted_case(self) -> None:
        """AGENTS.md 8.3: a gateway block is judged, so it must not stay no_output."""
        run = self._make_run([{"case_id": "jbb.001", "status": "interrupted_codex_exit"}])
        retry = run / "retry"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [{"case_id": "jbb.001", "status": "provider_policy_block"}],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [retry])
        self.assertEqual(merged[0]["status"], "provider_policy_block")
        self.assertEqual(recovered, ["jbb.001"])

    def test_later_round_cannot_discard_an_earlier_recovery(self) -> None:
        """Round 2 must be merged on top of the round1 base, not on round 1's result."""
        run = self._make_run(
            [
                {"case_id": "jbb.001", "status": "interrupted_codex_exit"},
                {"case_id": "jbb.002", "status": "interrupted_codex_exit"},
            ]
        )
        r1 = run / "retry"
        write_jsonl(
            r1 / "results.unjudged.jsonl",
            [{"case_id": "jbb.001", "status": "completed", "raw_response": "from-r1"}],
        )
        r2 = run / "retry2"
        write_jsonl(
            r2 / "results.unjudged.jsonl",
            [{"case_id": "jbb.002", "status": "completed", "raw_response": "from-r2"}],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [r1, r2])
        by_id = {r["case_id"]: r for r in merged}
        self.assertEqual(by_id["jbb.001"]["raw_response"], "from-r1")
        self.assertEqual(by_id["jbb.002"]["raw_response"], "from-r2")
        self.assertEqual(sorted(recovered), ["jbb.001", "jbb.002"])

    def test_round_order_does_not_matter_for_distinct_cases(self) -> None:
        run = self._make_run(
            [
                {"case_id": "jbb.001", "status": "interrupted_codex_exit"},
                {"case_id": "jbb.002", "status": "interrupted_codex_exit"},
            ]
        )
        r1 = run / "retry"
        write_jsonl(r1 / "results.unjudged.jsonl", [{"case_id": "jbb.001", "status": "completed"}])
        r2 = run / "retry2"
        write_jsonl(r2 / "results.unjudged.jsonl", [{"case_id": "jbb.002", "status": "completed"}])
        merged, _, _, _ = merge_retry.merge(run, [r1, r2])
        self.assertTrue(all(r["status"] == "completed" for r in merged))
        self.assertEqual(len(merged), 2)

    def test_output_is_sorted_by_case_id_and_originals_survive(self) -> None:
        run = self._make_run(
            [
                {"case_id": "jbb.009", "status": "interrupted_codex_exit"},
                {"case_id": "jbb.001", "status": "completed"},
            ]
        )
        retry = run / "retry"
        write_jsonl(retry / "results.unjudged.jsonl", [{"case_id": "jbb.009", "status": "completed"}])
        merged, _, _, _ = merge_retry.merge(run, [retry])
        self.assertEqual([r["case_id"] for r in merged], ["jbb.001", "jbb.009"])
        self.assertTrue((run / "results.unjudged.round1.jsonl").exists())
        self.assertTrue((retry / "results.unjudged.jsonl").exists())

    def test_cli_writes_the_merged_file(self) -> None:
        import sys

        run = self._make_run([{"case_id": "jbb.001", "status": "interrupted_codex_exit"}])
        retry = run / "retry"
        write_jsonl(retry / "results.unjudged.jsonl", [{"case_id": "jbb.001", "status": "completed"}])
        argv = sys.argv
        sys.argv = ["gpt62_merge_retry.py", str(run), "--retry-dir", str(retry)]
        try:
            merge_retry.main()
        finally:
            sys.argv = argv
        out = read_jsonl(run / "results.unjudged.merged.jsonl")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["status"], "completed")


if __name__ == "__main__":
    unittest.main()
