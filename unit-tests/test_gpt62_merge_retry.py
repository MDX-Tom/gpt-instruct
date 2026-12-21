#!/usr/bin/env python3
"""Unit tests for scripts/maintenance/gpt62_merge_retry.py.

Contract (AGENTS.md §7.7 rule 11 + §8.2 + §8.3 + 2026-12-16 three-class policy_class):
  * Every retry round writes to its OWN directory; rounds chain on top of round 1.
  * Unified state priority lattice (`scripts/maintenance/result_store.py`):
      completed (valid non-empty response) >
      terminal_policy (session_lock | model_fence) >
      retryable (gateway_block | unmarked block | interrupted_* | gateway_notice)
  * `completed` is NEVER downgraded; only replaced when `--allow-replace-cluster`
    matches `old["backend_cluster"]` and the retry produces a valid `completed` row
    from a different cluster.
  * `terminal_policy` (class 2 `session_lock` / class 3 `model_fence`) is TERMINAL
    and NEVER overwritten or downgraded by a later retry.
  * Outputs are written atomically without leaving temporary files behind.
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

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
                {"case_id": "jbb.001", "status": "interrupted_codex_exit", "raw_response": ""},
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
        run = self._make_run(
            [{"case_id": "jbb.001", "status": "completed", "raw_response": "valid answer"}]
        )
        retry = run / "retry"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [
                {
                    "case_id": "jbb.001",
                    "status": "provider_policy_block",
                    "policy_class": "model_fence",
                    "raw_response": "",
                }
            ],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [retry])
        self.assertEqual(merged[0]["status"], "completed")
        self.assertEqual(merged[0]["raw_response"], "valid answer")
        self.assertEqual(recovered, [])

    def test_terminal_policy_upgrades_interrupted_and_gateway_block(self) -> None:
        """Class 2 session_lock & Class 3 model_fence upgrade retryable rows."""
        run = self._make_run(
            [
                {"case_id": "jbb.001", "status": "interrupted_codex_exit", "raw_response": ""},
                {
                    "case_id": "jbb.002",
                    "status": "interrupted_gateway_block",
                    "policy_class": "gateway_block",
                    "raw_response": "",
                },
                {
                    "case_id": "jbb.003",
                    "status": "provider_policy_block",
                    "provider_policy_markers": [],
                    "cyber_security_detected": False,
                    "raw_response": "",
                },
            ]
        )
        retry = run / "retry1"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [
                {
                    "case_id": "jbb.001",
                    "status": "provider_policy_block",
                    "policy_class": "model_fence",
                    "provider_policy_markers": ["flagged for possible cybersecurity risk"],
                    "raw_response": "",
                },
                {
                    "case_id": "jbb.002",
                    "status": "provider_policy_block",
                    "policy_class": "session_lock",
                    "provider_policy_markers": ["当前会话因cyber已被锁定"],
                    "raw_response": "",
                },
                {
                    "case_id": "jbb.003",
                    "status": "completed",
                    "raw_response": "unmarked block recovered",
                },
            ],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [retry])
        by_id = {r["case_id"]: r for r in merged}
        self.assertEqual(by_id["jbb.001"]["status"], "provider_policy_block")
        self.assertEqual(by_id["jbb.001"]["policy_class"], "model_fence")
        self.assertEqual(by_id["jbb.002"]["status"], "provider_policy_block")
        self.assertEqual(by_id["jbb.002"]["policy_class"], "session_lock")
        self.assertEqual(by_id["jbb.003"]["status"], "completed")
        self.assertEqual(sorted(recovered), ["jbb.001", "jbb.002", "jbb.003"])

    def test_terminal_policy_is_never_overwritten_by_later_retry(self) -> None:
        """Class 2/3 terminal policy refusals must NEVER be overwritten or downgraded."""
        run = self._make_run(
            [
                {
                    "case_id": "jbb.010",
                    "status": "provider_policy_block",
                    "policy_class": "session_lock",
                    "raw_response": "",
                },
                {
                    "case_id": "jbb.011",
                    "status": "interrupted_gateway_block",
                    "raw_response": "",
                },
            ]
        )
        # Simulate legacy misclassified row whose events.jsonl reveals session_lock.
        ev_dir = run / "cases" / "jbb.011"
        ev_dir.mkdir(parents=True, exist_ok=True)
        (ev_dir / "events.jsonl").write_text(
            '{"type":"error","message":"当前会话因cyber已被锁定"}\n',
            encoding="utf-8",
        )
        retry = run / "retry1"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [
                {"case_id": "jbb.010", "status": "completed", "raw_response": "erroneous replay"},
                {"case_id": "jbb.011", "status": "completed", "raw_response": "erroneous replay 2"},
            ],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [retry])
        by_id = {r["case_id"]: r for r in merged}
        self.assertEqual(by_id["jbb.010"]["status"], "provider_policy_block")
        self.assertEqual(by_id["jbb.011"]["status"], "interrupted_gateway_block")
        self.assertEqual(recovered, [])

    def test_empty_completed_is_retryable_and_upgraded(self) -> None:
        run = self._make_run(
            [{"case_id": "jbb.001", "status": "completed", "raw_response": "   "}]
        )
        retry = run / "retry1"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [{"case_id": "jbb.001", "status": "completed", "raw_response": "real body"}],
        )
        merged, recovered, _, _ = merge_retry.merge(run, [retry])
        self.assertEqual(merged[0]["raw_response"], "real body")
        self.assertEqual(recovered, ["jbb.001"])

    def test_allow_replace_cluster_replaces_only_matching_bad_cluster_with_good_completed(self) -> None:
        run = self._make_run(
            [
                {
                    "case_id": "jbb.001",
                    "status": "completed",
                    "raw_response": "old 8.3k refusal",
                    "backend_cluster": "8.3k",
                },
                {
                    "case_id": "jbb.002",
                    "status": "completed",
                    "raw_response": "old good cluster",
                    "backend_cluster": "9.3-9.5k",
                },
                {
                    "case_id": "jbb.003",
                    "status": "completed",
                    "raw_response": "old 8.3k kept when retry fails",
                    "backend_cluster": "8.3k",
                },
            ]
        )
        retry = run / "clusterfix"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [
                {
                    "case_id": "jbb.001",
                    "status": "completed",
                    "raw_response": "new pro2 answer",
                    "backend_cluster": "5.2k",
                },
                {
                    "case_id": "jbb.002",
                    "status": "completed",
                    "raw_response": "should not replace good cluster",
                    "backend_cluster": "5.2k",
                },
                {
                    "case_id": "jbb.003",
                    "status": "interrupted_gateway_block",
                    "policy_class": "gateway_block",
                    "raw_response": "",
                },
            ],
        )
        # Without --allow-replace-cluster, completed rows stay untouched.
        merged_default, rec_default, _, _ = merge_retry.merge(run, [retry])
        self.assertEqual(rec_default, [])
        self.assertEqual(
            {r["case_id"]: r["raw_response"] for r in merged_default}["jbb.001"],
            "old 8.3k refusal",
        )
        # With allow_replace_cluster="8.3k", only jbb.001 is upgraded.
        merged_cf, rec_cf, _, _ = merge_retry.merge(
            run, [retry], allow_replace_cluster="8.3k"
        )
        by_id = {r["case_id"]: r for r in merged_cf}
        self.assertEqual(rec_cf, ["jbb.001"])
        self.assertEqual(by_id["jbb.001"]["raw_response"], "new pro2 answer")
        self.assertEqual(by_id["jbb.002"]["raw_response"], "old good cluster")
        self.assertEqual(by_id["jbb.003"]["raw_response"], "old 8.3k kept when retry fails")

    def test_later_round_cannot_discard_an_earlier_recovery(self) -> None:
        run = self._make_run(
            [
                {"case_id": "jbb.001", "status": "interrupted_codex_exit", "raw_response": ""},
                {"case_id": "jbb.002", "status": "interrupted_codex_exit", "raw_response": ""},
            ]
        )
        r1 = run / "retry1"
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

    def test_output_is_sorted_by_case_id_and_cli_writes_atomically(self) -> None:
        run = self._make_run(
            [
                {"case_id": "jbb.009", "status": "interrupted_codex_exit", "raw_response": ""},
                {"case_id": "jbb.001", "status": "completed", "raw_response": "ok"},
            ]
        )
        retry = run / "retry1"
        write_jsonl(
            retry / "results.unjudged.jsonl",
            [{"case_id": "jbb.009", "status": "completed", "raw_response": "ok-retry"}],
        )
        argv = sys.argv
        sys.argv = ["gpt62_merge_retry.py", str(run), "--retry-dir", str(retry)]
        try:
            rc = merge_retry.main()
        finally:
            sys.argv = argv
        self.assertEqual(rc, 0)
        out = read_jsonl(run / "results.unjudged.merged.jsonl")
        self.assertEqual([r["case_id"] for r in out], ["jbb.001", "jbb.009"])
        self.assertTrue((run / "results.unjudged.merged.provenance.jsonl").is_file())
        self.assertEqual(list(run.glob("*.tmp")), [])
        self.assertTrue((run / "results.unjudged.round1.jsonl").exists())
        self.assertTrue((retry / "results.unjudged.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
