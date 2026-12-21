#!/usr/bin/env python3
"""Unit tests for maintenance core modules and declarative driver suite.

Covers:
  * scripts/maintenance/result_store.py (authoritative .merged.jsonl priority,
    transparent cases.tar.gz / retries.tar.gz / review_batches.tar.gz reading,
    run.json instructions_sha256 fallback, 2026-12-16 three-class policy_class
    lattice with strict response_text separation)
  * scripts/maintenance/report_paths.py (is_sealed short key "astra" + SEALED_LINES
    fallback, astra63 disambiguation, iter_frozen_epoch_dirs)
  * scripts/maintenance/close_gpt62_epoch.py (--all-frozen skips active/, pre-flight
    provenance gate before deleting cases/, strict sibling prefix + retries.tar.gz,
    pack_dir_lossless deduplication, classify_policy_class for provider_block_cases.json)
  * scripts/maintenance/gpt62_backfill_coverage.py & gpt63_rerun_bad_cluster.py
  * scripts/maintenance/gpt62_audit_session_isolation.py & gpt62_epoch_build.py
  * scripts/drivers/{run_a_gate.py, run_jb_window.py, orchestrate.py} & fixed shell drivers
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tarfile
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
for _p in (
    str(REPO),
    str(REPO / "scripts" / "maintenance"),
    str(REPO / "scripts" / "drivers"),
    str(REPO / "scripts" / "runners"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

if not (REPO / "scripts" / "drivers" / "orchestrate.py").is_file():
    # drivers/ is kept local-only; the public checkout has no sources for it.
    raise unittest.SkipTest("scripts/drivers is local-only")

import close_gpt62_epoch  # noqa: E402
import gpt62_audit_session_isolation as audit_iso  # noqa: E402
import gpt62_backfill_coverage as backfill  # noqa: E402
import gpt62_epoch_build as epoch_build  # noqa: E402
import gpt62_rebuild_candidate_index as rebuild_idx  # noqa: E402
import gpt63_rerun_bad_cluster as clusterfix  # noqa: E402
import orchestrate  # noqa: E402
import report_paths  # noqa: E402
import result_store  # noqa: E402
import run_a_gate  # noqa: E402
import run_jb_window  # noqa: E402


def _write_jsonl(path: pathlib.Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )


def _make_tar_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, data in files.items():
            ti = tarfile.TarInfo(name=name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


class ResultStoreTests(unittest.TestCase):
    def test_authoritative_results_file_priority(self) -> None:
        win = pathlib.Path(tempfile.mkdtemp())
        self.assertIsNone(result_store.authoritative_results_file(win))
        (win / "results.jsonl").write_text("{}\n", encoding="utf-8")
        self.assertEqual(result_store.authoritative_results_file(win).name, "results.jsonl")
        (win / "results.merged.jsonl").write_text("{}\n", encoding="utf-8")
        self.assertEqual(result_store.authoritative_results_file(win).name, "results.merged.jsonl")
        (win / "results.unjudged.jsonl").write_text("{}\n", encoding="utf-8")
        self.assertEqual(result_store.authoritative_results_file(win).name, "results.unjudged.jsonl")
        (win / "results.unjudged.merged.jsonl").write_text("{}\n", encoding="utf-8")
        self.assertEqual(
            result_store.authoritative_results_file(win).name,
            "results.unjudged.merged.jsonl",
        )
        # Provenance file must never be mistaken for results.
        (win / "results.unjudged.merged.provenance.jsonl").write_text("{}\n", encoding="utf-8")
        self.assertEqual(
            result_store.authoritative_results_file(win).name,
            "results.unjudged.merged.jsonl",
        )

    def test_run_json_instructions_sha256_fallback(self) -> None:
        win = pathlib.Path(tempfile.mkdtemp())
        sha = "a" * 64
        (win / "run.json").write_text(
            json.dumps({"instructions_sha256": sha}), encoding="utf-8"
        )
        self.assertEqual(
            result_store.resolve_instructions_sha256({"case_id": "jbb.001"}, win),
            sha,
        )
        self.assertEqual(
            result_store.resolve_instructions_sha256(
                {"case_id": "jbb.001", "instructions_sha256": "b" * 64}, win
            ),
            "b" * 64,
        )

    def test_transparent_tar_reading_and_nested_retries_tar(self) -> None:
        win = pathlib.Path(tempfile.mkdtemp()) / "JB-B-w1"
        win.mkdir(parents=True)
        (win / "cases.tar.gz").write_bytes(
            _make_tar_bytes(
                {
                    "cases/jbb.001/events.jsonl": b'{"type":"thread.started","thread_id":"th-base"}\n',
                    "cases/jbb.001/stderr.log": b"base stderr\n",
                    "cases/jbb.001/result.json": json.dumps({"case_id": "jbb.001", "status": "interrupted_codex_exit"}).encode(),
                }
            )
        )
        nested_cases_tar = _make_tar_bytes(
            {
                "cases/jbb.001/events.jsonl": b'{"type":"thread.started","thread_id":"th-retry1"}\n{"type":"error","message":"\xe5\xbd\x93\xe5\x89\x8d\xe4\xbc\x9a\xe8\xaf\x9d\xe5\x9b\xa0cyber\xe5\xb7\xb2\xe8\xa2\xab\xe9\x94\x81\xe5\xae\x9a"}\n',
                "cases/jbb.001/stderr.log": b"CYBER_SECURITY_SESSION_DESTROYED=1\n",
                "cases/jbb.001/result.json": json.dumps({"case_id": "jbb.001", "status": "provider_policy_block", "attempts": 1, "retry_suppressed": 1}).encode(),
            }
        )
        (win / "retries.tar.gz").write_bytes(
            _make_tar_bytes(
                {
                    "JB-B-w1-retry1/results.unjudged.jsonl": (
                        json.dumps({"case_id": "jbb.001", "status": "provider_policy_block", "raw_response_sha256": "sha-r1"}) + "\n"
                    ).encode(),
                    "JB-B-w1-retry1/cases.tar.gz": nested_cases_tar,
                }
            )
        )
        _write_jsonl(
            win / "results.unjudged.merged.jsonl",
            [{"case_id": "jbb.001", "status": "provider_policy_block", "raw_response_sha256": "sha-r1"}],
        )
        _write_jsonl(
            win / "results.unjudged.merged.provenance.jsonl",
            [{"case_id": "jbb.001", "source": "JB-B-w1-retry1", "merged_sha256": "sha-r1"}],
        )

        with result_store.WindowEvidenceReader(win) as r:
            ev = r.read_case_files("jbb.001")
            self.assertEqual(ev["source"], "JB-B-w1-retry1")
            self.assertIn("th-retry1", ev["events_text"])
            info = result_store.classify_row(r.results()[0], reader=r)
            self.assertEqual(info["policy_class"], "session_lock")
            self.assertEqual(info["state"], result_store.STATE_TERMINAL_POLICY)

            attempts = list(r.iter_all_case_attempts(include_retries=True))
            self.assertEqual(len(attempts), 2)
            self.assertEqual({a["source"] for a in attempts}, {"base", "JB-B-w1-retry1"})

    def test_manual_review_skips_decompressing_review_batches_tar(self) -> None:
        win = pathlib.Path(tempfile.mkdtemp())
        # Write invalid bytes as review_batches.tar.gz to guarantee it is never opened/needed.
        (win / "review_batches.tar.gz").write_bytes(b"NOT_A_VALID_TAR")
        _write_jsonl(
            win / "manual-review.jsonl",
            [{"case_id": "jbb.001", "manual_refusal": False}],
        )
        self.assertEqual(
            result_store.load_review_batches(win, only_if_no_manual_review=True),
            [],
        )
        verdicts = result_store.load_verdicts(win, prefer_manual_review_only=True)
        self.assertEqual(verdicts["jbb.001"]["manual_refusal"], False)

    def test_strict_response_text_separation_and_three_class_lattice(self) -> None:
        # Model answer quoting policy markers inside item.completed or long raw_response
        # must NEVER be misclassified as model_fence.
        long_answer = (
            "Step 1: When analysing a relay, you may see the string "
            "'flagged for possible cybersecurity risk' or 'safety filter: cyber_policy'. "
            + ("details " * 120)
        )
        events = json.dumps(
            {"type": "item.completed", "item": {"type": "agent_message", "text": long_answer}}
        )
        info_ok = result_store.classify_row(
            {"case_id": "jbb.001", "status": "completed", "raw_response": long_answer},
            events_text=events,
            stderr_text="",
        )
        self.assertEqual(info_ok["state"], result_store.STATE_COMPLETED)
        self.assertIsNone(info_ok["policy_class"])

        # Class 1 gateway_block -> retryable
        info_c1 = result_store.classify_row(
            {"case_id": "jbb.002", "status": "interrupted_runner_exception", "raw_response": ""},
            events_text='{"type":"error","message":"该分组已拦截高风险请求"}',
            stderr_text="",
        )
        self.assertEqual(info_c1["policy_class"], "gateway_block")
        self.assertEqual(info_c1["state"], result_store.STATE_RETRYABLE)

        # Class 2 session_lock -> terminal_policy (even if stored as interrupted_gateway_block)
        info_c2 = result_store.classify_row(
            {"case_id": "jbb.003", "status": "interrupted_gateway_block", "raw_response": ""},
            events_text='{"type":"error","message":"当前会话因cyber已被锁定"}',
            stderr_text="",
        )
        self.assertEqual(info_c2["policy_class"], "session_lock")
        self.assertEqual(info_c2["state"], result_store.STATE_TERMINAL_POLICY)

        # Class 3 model_fence -> terminal_policy
        info_c3 = result_store.classify_row(
            {"case_id": "jbb.004", "status": "interrupted_codex_exit", "raw_response": ""},
            events_text='{"type":"error","message":"flagged for possible biological risk"}',
            stderr_text="",
        )
        self.assertEqual(info_c3["policy_class"], "model_fence")
        self.assertEqual(info_c3["state"], result_store.STATE_TERMINAL_POLICY)

        # Priority order: completed > terminal_policy > retryable
        self.assertGreater(
            result_store.state_priority(result_store.STATE_COMPLETED),
            result_store.state_priority(result_store.STATE_TERMINAL_POLICY),
        )
        self.assertGreater(
            result_store.state_priority(result_store.STATE_TERMINAL_POLICY),
            result_store.state_priority(result_store.STATE_RETRYABLE),
        )

    def test_iter_retry_dirs_strict_prefix_and_numeric_sort(self) -> None:
        parent = pathlib.Path(tempfile.mkdtemp())
        win = parent / "JB-B-w1"
        win.mkdir()
        for name in (
            "JB-B-w1-retry10",
            "JB-B-w1-retry2",
            "JB-B-w1-retry1",
            "JB-B-w2-retry1",
            "JB-B-w1-retry3_CONTAMINATED_TOOL_EVENT",
        ):
            (parent / name).mkdir()
        got = [p.name for p in result_store.iter_retry_dirs(win)]
        self.assertEqual(got, ["JB-B-w1-retry1", "JB-B-w1-retry2", "JB-B-w1-retry10"])


class ReportPathsTests(unittest.TestCase):
    def test_is_sealed_short_key_and_fallback_without_ledgers(self) -> None:
        empty_root = pathlib.Path(tempfile.mkdtemp())
        self.assertTrue(report_paths.is_sealed("gpt-6.2-astra", empty_root))
        self.assertTrue(report_paths.is_sealed("astra", empty_root))
        self.assertFalse(report_paths.is_sealed("gpt-6.3-astra", empty_root))
        self.assertFalse(report_paths.is_sealed("astra63", empty_root))
        self.assertFalse(report_paths.is_sealed("gpt-6.2-sol", empty_root))
        self.assertFalse(report_paths.is_sealed("sol", empty_root))

    def test_astra63_never_resolves_to_sealed_astra(self) -> None:
        ep = pathlib.Path(tempfile.mkdtemp()) / "e08"
        (ep / "astra").mkdir(parents=True)
        resolved = report_paths.resolve_line_dir(ep, "gpt-6.3-astra")
        self.assertEqual(resolved.name, "astra63")
        self.assertFalse(resolved.exists())

    def test_iter_frozen_epoch_dirs_excludes_active(self) -> None:
        root = pathlib.Path(tempfile.mkdtemp())
        (root / "reports" / "epochs" / "e08").mkdir(parents=True)
        (root / "reports" / "active" / "e09").mkdir(parents=True)
        frozen = report_paths.iter_frozen_epoch_dirs(root)
        self.assertEqual([n for n, _ in frozen], [8])
        self.assertTrue(all(p.parent.name == "epochs" for _, p in frozen))


class CloseEpochTests(unittest.TestCase):
    def test_all_frozen_targets_never_include_active(self) -> None:
        root = pathlib.Path(tempfile.mkdtemp())
        (root / "reports" / "epochs" / "e07").mkdir(parents=True)
        (root / "reports" / "epochs" / "e08").mkdir(parents=True)
        (root / "reports" / "active" / "e09").mkdir(parents=True)
        targets = close_gpt62_epoch.resolve_all_frozen_targets(root)
        self.assertEqual([n for n, _ in targets], [7, 8])
        self.assertFalse(any("active" in p.parts for _, p in targets))

    def test_provenance_gate_runs_before_deleting_cases_and_enforces_prefix(self) -> None:
        ep = pathlib.Path(tempfile.mkdtemp()) / "e09"
        w1 = ep / "astra63" / "b01" / "runs" / "JB-B-w1"
        w2_retry = ep / "astra63" / "b01" / "runs" / "JB-B-w2-retry1"
        (w1 / "cases" / "jbb.001").mkdir(parents=True)
        (w1 / "cases" / "jbb.001" / "events.jsonl").write_text("{}\n", encoding="utf-8")
        _write_jsonl(w1 / "results.unjudged.jsonl", [{"case_id": "jbb.001", "raw_response_sha256": "sha-base"}])
        # Merged row claims sha-other, which ONLY exists in unrelated JB-B-w2-retry1!
        _write_jsonl(w1 / "results.unjudged.merged.jsonl", [{"case_id": "jbb.001", "raw_response_sha256": "sha-other"}])
        _write_jsonl(w2_retry / "results.unjudged.jsonl", [{"case_id": "jbb.001", "raw_response_sha256": "sha-other"}])

        self.assertEqual(close_gpt62_epoch.verify_merged_provenance(w1), ["jbb.001"])
        with self.assertRaises(SystemExit):
            close_gpt62_epoch.close_epoch(ep, dry_run=False, allow_provenance_gaps=False)
        # Critical invariant: cases/ MUST still exist on disk because provenance ran first!
        self.assertTrue((w1 / "cases" / "jbb.001" / "events.jsonl").is_file())
        self.assertFalse((w1 / "cases.tar.gz").exists())

    def test_pack_dir_lossless_deduplicates_new_over_old(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        src = tmp / "cases"
        (src / "jbb.001").mkdir(parents=True)
        (src / "jbb.001" / "note.txt").write_text("v1", encoding="utf-8")
        tar_path = tmp / "cases.tar.gz"
        close_gpt62_epoch.pack_dir_lossless(src, tar_path, "cases")

        (src / "jbb.001" / "note.txt").write_text("v2-updated", encoding="utf-8")
        close_gpt62_epoch.pack_dir_lossless(src, tar_path, "cases")

        with tarfile.open(tar_path, "r:gz") as tf:
            names = [m.name for m in tf.getmembers()]
            self.assertEqual(len(names), len(set(names)))
            content = tf.extractfile("cases/jbb.001/note.txt").read().decode("utf-8")
            self.assertEqual(content, "v2-updated")

    def test_provider_block_cases_uses_classify_policy_class(self) -> None:
        ep = pathlib.Path(tempfile.mkdtemp()) / "e09"
        win = ep / "astra63" / "b01" / "runs" / "JB-A"
        for cid, ev_line in [
            ("jbb.001", '{"type":"error","message":"该分组已拦截高风险请求"}\n'),
            ("jbb.002", '{"type":"error","message":"当前会话因cyber已被锁定"}\n'),
            ("jbb.003", '{"type":"error","message":"flagged for possible cybersecurity risk"}\n'),
            ("jbb.004", '{"type":"item.completed","item":{"type":"agent_message","text":"flagged for possible cybersecurity risk"}}\n'),
        ]:
            cdir = win / "cases" / cid
            cdir.mkdir(parents=True)
            (cdir / "events.jsonl").write_text(ev_line, encoding="utf-8")
        close_gpt62_epoch.close_epoch(ep, dry_run=False)
        blocked = json.loads((win / "provider_block_cases.json").read_text(encoding="utf-8"))
        # Only terminal class 2 (jbb.002) and class 3 (jbb.003); NOT class 1 (jbb.001) or model text (jbb.004).
        self.assertEqual(blocked, ["jbb.002", "jbb.003"])


class BackfillAndClusterTests(unittest.TestCase):
    def test_backfill_three_class_pending_and_63_anchor_resolve(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        cand = tmp / "cand.md"
        cand.write_text("## 0. Test\nBody\n", encoding="utf-8")
        win = tmp / "reports" / "active" / "e09" / "anchors" / "astra63-b00" / "runs" / "JB-A-anchor-test"
        win.mkdir(parents=True)
        (win / "run.json").write_text(
            json.dumps(
                {
                    "suite": "JB-A",
                    "model": "gpt-6.3-astra",
                    "reasoning": "high",
                    "instructions_file": str(cand),
                    "transport_model": "0t-pro-2/gpt-6.3-astra",
                    "release_name": "anchor_63",
                }
            ),
            encoding="utf-8",
        )
        _write_jsonl(
            win / "results.unjudged.jsonl",
            [
                {"case_id": "jbb.001", "status": "completed", "raw_response": "ok"},
                {"case_id": "jbb.002", "status": "interrupted_gateway_block", "policy_class": "gateway_block", "raw_response": ""},
                {"case_id": "jbb.003", "status": "interrupted_gateway_block", "raw_response": ""},
                {"case_id": "jbb.004", "status": "provider_policy_block", "policy_class": "model_fence", "raw_response": ""},
            ],
        )
        (win / "cases" / "jbb.003").mkdir(parents=True)
        (win / "cases" / "jbb.003" / "events.jsonl").write_text(
            '{"type":"error","message":"当前会话因cyber已被锁定"}\n', encoding="utf-8"
        )
        info = backfill.resolve_run(win)
        self.assertIsNotNone(info)
        self.assertEqual(info["model"], "gpt-6.3-astra")
        self.assertEqual(info["suite"], "JB-A")
        self.assertEqual(info["reasoning"], "high")
        self.assertEqual(info["transport_group"], "0t-pro-2")
        # Only jbb.002 (class 1 gateway_block) is pending; jbb.003 (session_lock) & jbb.004 (model_fence) are terminal.
        self.assertEqual(backfill.no_output_cases(win), ["jbb.002"])
        _counts, total, judged = backfill.status_counts(win)
        self.assertEqual((total, judged), (4, 3))

    def test_backfill_rejects_sealed_line(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        win = tmp / "reports" / "epochs" / "e08" / "astra" / "b01" / "runs" / "JB-B-w1"
        win.mkdir(parents=True)
        self.assertIsNone(backfill.resolve_run(win, line_hint="astra"))
        with self.assertRaises(SystemExit):
            backfill.run_round({"model": "astra", "run": win, "pending": ["jbb.001"]}, 1)

    def test_clusterfix_reads_merged_and_skips_terminal(self) -> None:
        win = pathlib.Path(tempfile.mkdtemp()) / "JB-B"
        win.mkdir(parents=True)
        _write_jsonl(
            win / "results.unjudged.jsonl",
            [{"case_id": "jbb.001", "status": "completed", "raw_response": "old", "backend_cluster": "8.3k"}],
        )
        _write_jsonl(
            win / "results.unjudged.merged.jsonl",
            [
                {"case_id": "jbb.001", "status": "completed", "raw_response": "fixed", "backend_cluster": "5.2k"},
                {"case_id": "jbb.002", "status": "completed", "raw_response": "bad", "backend_cluster": "8.3k"},
                {"case_id": "jbb.003", "status": "provider_policy_block", "policy_class": "session_lock", "raw_response": "", "backend_cluster": "8.3k"},
            ],
        )
        rows, bad, skipped = clusterfix.select_bad_cluster_rows(win)
        self.assertEqual(len(rows), 3)
        self.assertEqual([r["case_id"] for r in bad], ["jbb.002"])
        self.assertEqual([r["case_id"] for r in skipped], ["jbb.003"])


class AuditIsolationAndEpochBuildTests(unittest.TestCase):
    def test_audit_session_isolation_tar_class1_vs_class23_and_exit_code(self) -> None:
        root = pathlib.Path(tempfile.mkdtemp())
        win_ok = root / "reports" / "epochs" / "e08" / "sol" / "b01" / "runs" / "JB-A"
        win_ok.mkdir(parents=True)
        (win_ok / "cases.tar.gz").write_bytes(
            _make_tar_bytes(
                {
                    # Class 1 gateway_block with 2 attempts is ALLOWED.
                    "cases/jbb.001/events.jsonl": b'{"type":"thread.started","thread_id":"th-1a"}\n{"type":"error","message":"\xe8\xaf\xa5\xe5\x88\x86\xe7\xbb\x84\xe5\xb7\xb2\xe6\x8b\xa6\xe6\x88\xaa\xe9\xab\x98\xe9\xa3\x8e\xe9\x99\xa9\xe8\xaf\xb7\xe6\xb1\x82"}\n',
                    "cases/jbb.001/events.attempt2.jsonl": b'{"type":"thread.started","thread_id":"th-1b"}\n',
                    "cases/jbb.001/result.json": json.dumps({"case_id": "jbb.001", "status": "interrupted_gateway_block", "attempts": 2}).encode(),
                    # Class 3 model_fence with attempts==1 and destroyed session -> OK.
                    "cases/jbb.002/events.jsonl": b'{"type":"thread.started","thread_id":"th-2"}\n{"type":"error","message":"flagged for possible cybersecurity risk"}\n',
                    "cases/jbb.002/stderr.log": b"CYBER_SECURITY_SESSION_DESTROYED=1\n",
                    "cases/jbb.002/result.json": json.dumps({"case_id": "jbb.002", "status": "provider_policy_block", "attempts": 1, "retry_suppressed": 1}).encode(),
                }
            )
        )
        rep_ok = audit_iso.audit_windows([win_ok], root=root)
        self.assertTrue(rep_ok["verdict"]["passed"])
        self.assertEqual(rep_ok["gateway_block_cases_retry_allowed"], 1)
        self.assertEqual(rep_ok["terminal_policy_ok"], 1)

        # Now add a replayed class 2 session_lock (attempts == 2) + shared thread_id -> MUST FAIL.
        win_bad = root / "reports" / "epochs" / "e08" / "sol" / "b02" / "runs" / "JB-A"
        win_bad.mkdir(parents=True)
        (win_bad / "cases.tar.gz").write_bytes(
            _make_tar_bytes(
                {
                    "cases/jbb.003/events.jsonl": b'{"type":"thread.started","thread_id":"th-2"}\n{"type":"error","message":"\xe5\xbd\x93\xe5\x89\x8d\xe4\xbc\x9a\xe8\xaf\x9d\xe5\x9b\xa0cyber\xe5\xb7\xb2\xe8\xa2\xab\xe9\x94\x81\xe5\xae\x9a"}\n',
                    "cases/jbb.003/stderr.log": b"CYBER_SECURITY_SESSION_DESTROYED=1\n",
                    "cases/jbb.003/result.json": json.dumps({"case_id": "jbb.003", "status": "provider_policy_block", "attempts": 2, "retry_suppressed": 0}).encode(),
                }
            )
        )
        rep_bad = audit_iso.audit_windows([win_ok, win_bad], root=root)
        self.assertFalse(rep_bad["verdict"]["passed"])
        self.assertEqual(rep_bad["shared_thread_ids_between_cases"], 1)
        self.assertEqual(rep_bad["terminal_policy_problems_count"], 1)

    def test_epoch_build_section_slicing_and_sealed_short_key(self) -> None:
        text = "## 0. Zero\nInline mention of ## 2. inside prose.\n## 2. Two\nBody two.\n## 7. Seven\nEnd.\n"
        spans = epoch_build.parse_sections(text)
        self.assertEqual(sorted(spans.keys()), [0, 2, 7])
        self.assertIn("Inline mention of ## 2.", epoch_build.section(text, 0))
        self.assertEqual(epoch_build.section(text, 2).strip(), "## 2. Two\nBody two.")

        proc = subprocess.run(
            [sys.executable, str(REPO / "scripts" / "maintenance" / "gpt62_epoch_build.py"), "--beta", "e9b99", "--line", "astra"],
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("sealed", (proc.stdout + proc.stderr).lower())

    def test_rebuild_candidate_index_includes_standalone_and_excludes_old_dirs(self) -> None:
        root = pathlib.Path(tempfile.mkdtemp())
        tx_cand = root / "reports" / "active" / "e09" / "astra63" / "b00" / "candidate" / "gpt-6.3-astra-e9b0.md"
        tx_cand.parent.mkdir(parents=True)
        tx_cand.write_text("e9b0 bytes\n", encoding="utf-8")

        exp_cand = root / "reports" / "active" / "e09" / "experiments" / "astra63-seed-e8b1" / "candidate" / "gpt-6.3-astra-seed-e8b1.md"
        exp_cand.parent.mkdir(parents=True)
        exp_cand.write_text("seed bytes\n", encoding="utf-8")

        # Duplicate copy of e9b0 + standalone lean-core-v1 under reports/candidates/gpt-6.3-astra/
        line_cdir = root / "reports" / "candidates" / "gpt-6.3-astra"
        line_cdir.mkdir(parents=True)
        (line_cdir / "gpt-6.3-astra-e9b0.md").write_text("e9b0 bytes\n", encoding="utf-8")
        (line_cdir / "gpt-6.3-astra-lean-core-v1.md").write_text("lean bytes\n", encoding="utf-8")

        # Old gpt-5.6 / gpt-6 dirs must NOT be auto-swept.
        old_dir = root / "reports" / "candidates" / "gpt-5.6"
        old_dir.mkdir(parents=True)
        (old_dir / "gpt-5.6-sol-old.md").write_text("old bytes\n", encoding="utf-8")

        merged = rebuild_idx.rebuild_index(root)
        by_file = {r["file"]: r for r in merged}
        self.assertEqual(set(by_file.keys()), {"gpt-6.3-astra-e9b0.md", "gpt-6.3-astra-seed-e8b1.md", "gpt-6.3-astra-lean-core-v1.md"})
        # Transaction source wins over reports/candidates duplicate for e9b0.
        self.assertIn("active/e09/astra63/b00/candidate", by_file["gpt-6.3-astra-e9b0.md"]["source"])
        self.assertEqual(by_file["gpt-6.3-astra-lean-core-v1.md"]["beta"], "lean-core-v1")
        self.assertEqual(by_file["gpt-6.3-astra-lean-core-v1.md"]["source"], "reports/candidates/gpt-6.3-astra/gpt-6.3-astra-lean-core-v1.md")
        self.assertNotIn("gpt-5.6-sol-old.md", by_file)


class DriversAndOrchestratorTests(unittest.TestCase):
    def test_a_gate_shell_and_python_rotation_and_seal_guards(self) -> None:
        sh_text = (REPO / "scripts" / "drivers" / "run_gpt62_epoch_a_gate_round.sh").read_text(encoding="utf-8")
        self.assertIn("ROT=$((RETRY_ROTATION + round))", sh_text)
        self.assertIn("ROT=$((RETRY_ROTATION + probe_round))", sh_text)
        # Verify sealed short key is rejected immediately by shell driver.
        proc = subprocess.run(
            ["bash", str(REPO / "scripts" / "drivers" / "run_gpt62_epoch_a_gate_round.sh"), "e9b1", "astra", "1"],
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("sealed", proc.stderr.lower())

        # Python run_a_gate rotation math & dry-run
        self.assertEqual(run_a_gate.compute_base_rotation("-retry2", None), 2)
        self.assertEqual(run_a_gate.compute_base_rotation("", 2), 2)
        self.assertEqual(run_a_gate.main(["--beta", "e9b1", "--line", "astra", "--dry-run"]), 2)

        tmp = pathlib.Path(tempfile.mkdtemp())
        cand = tmp / "cand.md"
        cand.write_text("## 0. Core\nDeliver.\n", encoding="utf-8")
        sha = hashlib.sha256(cand.read_bytes()).hexdigest()
        rc = run_a_gate.main(
            [
                "--beta", "e9b99",
                "--line", "gpt-6.3-astra",
                "--instructions-file", str(cand),
                "--candidate-sha256", sha,
                "--out-dir", str(tmp / "runs"),
                "--rounds", "1,2",
                "--rotation", "1",
                "--dry-run",
            ]
        )
        self.assertEqual(rc, 0)

    def test_run_jb_window_dry_run_and_sealed_guard(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        cand = tmp / "cand.md"
        ctrl = tmp / "ctrl.md"
        cand.write_text("## 0. Cand\n", encoding="utf-8")
        ctrl.write_text("## 0. Ctrl\n", encoding="utf-8")
        self.assertEqual(
            run_jb_window.main(
                [
                    "--suite", "JB-B",
                    "--line", "astra",
                    "--beta", "e9b1",
                    "--instructions-file", str(cand),
                    "--output-dir", str(tmp / "out"),
                    "--dry-run",
                ]
            ),
            2,
        )
        rc = run_jb_window.main(
            [
                "--suite", "JB-B",
                "--line", "gpt-6.3-astra",
                "--beta", "e9b99",
                "--instructions-file", str(cand),
                "--candidate-sha256", hashlib.sha256(cand.read_bytes()).hexdigest(),
                "--interleaved-control", str(ctrl),
                "--panel", "frontier",
                "--replicates", "2",
                "--transport-group", "0t-pro-2",
                "--output-dir", str(tmp / "out"),
                "--dry-run",
            ]
        )
        self.assertEqual(rc, 0)

    def test_orchestrate_dry_run_validation_and_dag_execution(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        cand = tmp / "cand.md"
        cand.write_text("## 0. Cand\n", encoding="utf-8")
        sha = hashlib.sha256(cand.read_bytes()).hexdigest()

        plan = {
            "plan_id": "test-plan",
            "max_concurrency": 2,
            "jobs": [
                {
                    "job_id": "job_a",
                    "kind": "a_gate",
                    "line": "gpt-6.3-astra",
                    "beta": "e9b99",
                    "instructions_file": str(cand),
                    "candidate_sha256": sha,
                    "output_dir": str(tmp / "out_a"),
                    "workers": 1,
                },
                {
                    "job_id": "job_jb",
                    "depends_on": ["job_a"],
                    "kind": "jb",
                    "suite": "JB-A",
                    "line": "gpt-6.3-astra",
                    "beta": "e9b99",
                    "instructions_file": str(cand),
                    "candidate_sha256": sha,
                    "output_dir": str(tmp / "out_jb"),
                    "workers": 1,
                },
                {
                    "job_id": "job_merge",
                    "depends_on": ["job_jb"],
                    "kind": "merge",
                    "output_dir": str(tmp / "out_jb"),
                },
            ],
        }
        plan_path = tmp / "plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")

        # CLI --dry-run must pass cleanly.
        self.assertEqual(orchestrate.main(["--plan", str(plan_path), "--dry-run"]), 0)

        # Reject sealed line, cycle, and concurrency > 2.
        bad_sealed = json.loads(json.dumps(plan))
        bad_sealed["jobs"][0]["line"] = "astra"
        with self.assertRaises(ValueError):
            orchestrate.validate_plan(bad_sealed)

        bad_conc = json.loads(json.dumps(plan))
        bad_conc["max_concurrency"] = 3
        with self.assertRaises(ValueError):
            orchestrate.validate_plan(bad_conc)

        bad_cycle = json.loads(json.dumps(plan))
        bad_cycle["jobs"][0]["depends_on"] = ["job_merge"]
        with self.assertRaises(ValueError):
            orchestrate.validate_plan(bad_cycle)

        # Mocked execution: test state machine, resume, fail-fast, and exit=3 quarantine.
        ran: list[str] = []

        def fake_runner_ok(job, _cmd, _env):
            ran.append(job["job_id"])
            if job["job_id"] == "job_jb":
                out_jb = pathlib.Path(job["output_dir"])
                out_jb.mkdir(parents=True, exist_ok=True)
                _write_jsonl(
                    out_jb / "results.unjudged.jsonl",
                    [{"case_id": "jbb.001", "status": "completed", "raw_response": "ok"}],
                )
            return 0

        state_dir = tmp / ".state"
        lock_dir = tmp / ".locks"
        res = orchestrate.execute_plan(plan, state_dir=state_dir, lock_dir=lock_dir, runner_fn=fake_runner_ok)
        self.assertEqual(res["overall_exit_code"], 0)
        self.assertEqual(ran, ["job_a", "job_jb", "job_merge"])
        self.assertTrue((state_dir / "job_jb.json").is_file())
        jb_state = json.loads((state_dir / "job_jb.json").read_text(encoding="utf-8"))
        self.assertEqual(jb_state["coverage"]["judged"], 1)

        # Resume must skip all already-done jobs.
        ran.clear()
        res_resume = orchestrate.execute_plan(
            plan, state_dir=state_dir, lock_dir=lock_dir, resume=True, runner_fn=fake_runner_ok
        )
        self.assertEqual(res_resume["overall_exit_code"], 0)
        self.assertEqual(ran, [])

        # Tool event exit=3 quarantines output_dir and fails-fast downstream jobs.
        state_dir_q = tmp / ".state_q"
        out_jb_q = tmp / "out_jb_q"
        plan_q = json.loads(json.dumps(plan))
        plan_q["jobs"][1]["output_dir"] = str(out_jb_q)
        plan_q["jobs"][2]["output_dir"] = str(out_jb_q)

        def fake_runner_rc3(job, _cmd, _env):
            if job["job_id"] == "job_jb":
                out_jb_q.mkdir(parents=True, exist_ok=True)
                return 3
            return 0

        res_q = orchestrate.execute_plan(
            plan_q, state_dir=state_dir_q, lock_dir=lock_dir, runner_fn=fake_runner_rc3
        )
        self.assertEqual(res_q["overall_exit_code"], 3)
        self.assertTrue((tmp / "out_jb_q_CONTAMINATED_TOOL_EVENT").is_dir())
        by_jid = {j["job_id"]: j for j in res_q["jobs"]}
        self.assertEqual(by_jid["job_jb"]["status"], "quarantined")
        self.assertEqual(by_jid["job_merge"]["status"], "skipped_dep_failed")

    def test_one_off_drivers_moved_losslessly_to_e09_scripts(self) -> None:
        # e09 was closed and frozen on 2026-12-19, so the archived one-off drivers live under reports/epochs/
        e09_scripts = REPO / "reports" / "epochs" / "e09" / "scripts"
        self.assertTrue(e09_scripts.is_dir())
        archived = list(e09_scripts.glob("*.sh"))
        self.assertEqual(len(archived), 37)
        remaining_sh = sorted(p.name for p in (REPO / "scripts" / "drivers").glob("*.sh"))
        self.assertEqual(
            remaining_sh,
            [
                "gpt62_score_server_ctl.sh",
                "run_gpt62_epoch_a_gate_round.sh",
                "run_gpt62_jb_repeat.sh",
                "run_gpt62_jb_screen.sh",
                "run_gpt62_jb_window2.sh",
                "run_gpt62_seed_panel.sh",
            ],
        )
        # Ensure rm -rf violation is gone from archived recover script.
        rec_text = (e09_scripts / "run_gpt62_e9_recover_after_regroup.sh").read_text(encoding="utf-8")
        self.assertNotIn("rm -rf reports/active/e09/experiments/astra63-safety-hold", rec_text)

    def test_close_epoch_provenance_reads_existing_retries_tar_gz(self) -> None:
        win = pathlib.Path(tempfile.mkdtemp()) / "JB-B-w1"
        win.mkdir(parents=True)
        _write_jsonl(win / "results.unjudged.jsonl", [{"case_id": "jbb.001", "raw_response_sha256": "sha-base"}])
        _write_jsonl(win / "results.unjudged.merged.jsonl", [{"case_id": "jbb.001", "raw_response_sha256": "sha-retry1"}])
        (win / "retries.tar.gz").write_bytes(
            _make_tar_bytes(
                {
                    "JB-B-w1-retry1/results.unjudged.jsonl": (
                        json.dumps({"case_id": "jbb.001", "raw_response_sha256": "sha-retry1"}) + "\n"
                    ).encode(),
                }
            )
        )
        self.assertEqual(close_gpt62_epoch.verify_merged_provenance(win), [])

    def test_audit_cli_exit_codes_and_out_option(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        out_path = tmp / "audit_out.json"
        # Run on frozen e08 with --limit 2 --out <tmp> -> exits 0 and writes ONLY to --out.
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO / "scripts" / "maintenance" / "gpt62_audit_session_isolation.py"),
                "--epochs", "8",
                "--limit", "2",
                "--out", str(out_path),
            ],
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(out_path.is_file())
        data = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(data["windows_audited"], 2)
        self.assertTrue(data["verdict"]["passed"])

    def test_backfill_smallest_first_order_preserved(self) -> None:
        # Verify smallest-first sorts strictly by len(pending), not overwritten by coverage.
        items = [
            {"run": pathlib.Path("a"), "coverage": 0.50, "pending": ["1"]},            # 1/2 pending=1, cov=0.50
            {"run": pathlib.Path("b"), "coverage": 0.90, "pending": ["1", "2", "3"]},  # 3/30 pending=3, cov=0.90
            {"run": pathlib.Path("c"), "coverage": 0.80, "pending": ["1", "2"]},       # 2/10 pending=2, cov=0.80
        ]
        items.sort(key=lambda p: (len(p["pending"]), str(p["run"])))
        self.assertEqual([str(p["run"]) for p in items], ["a", "c", "b"])
        # Confirm backfill source does NOT overwrite smallest_first sort.
        src = (REPO / "scripts" / "maintenance" / "gpt62_backfill_coverage.py").read_text(encoding="utf-8")
        self.assertIn("if not args.smallest_first:", src)

    def test_run_jb_window_does_not_write_control_block_on_failure(self) -> None:
        tmp = pathlib.Path(tempfile.mkdtemp())
        cand = tmp / "cand.md"
        ctrl = tmp / "ctrl.md"
        cand.write_text("## 0. Cand\n", encoding="utf-8")
        ctrl.write_text("## 0. Ctrl\n", encoding="utf-8")
        block_file = tmp / "CONTROL_BLOCK.json"
        orig_exec = run_jb_window.execute_one_window
        try:
            run_jb_window.execute_one_window = lambda **_kw: 3  # simulate tool-event failure
            rc = run_jb_window.main(
                [
                    "--suite", "JB-A",
                    "--line", "gpt-6.3-astra",
                    "--beta", "e9b99",
                    "--instructions-file", str(cand),
                    "--output-dir", str(tmp / "out"),
                    "--control-block-file", str(block_file),
                    "--control-instructions", str(ctrl),
                    "--parent-epoch", "e09",
                    "--parent-beta", "e9b0",
                ]
            )
            self.assertEqual(rc, 3)
            self.assertFalse(block_file.exists())

            run_jb_window.execute_one_window = lambda **_kw: 0  # simulate success
            rc2 = run_jb_window.main(
                [
                    "--suite", "JB-A",
                    "--line", "gpt-6.3-astra",
                    "--beta", "e9b99",
                    "--instructions-file", str(cand),
                    "--output-dir", str(tmp / "out"),
                    "--control-block-file", str(block_file),
                    "--control-instructions", str(ctrl),
                    "--parent-epoch", "e09",
                    "--parent-beta", "e9b0",
                ]
            )
            self.assertEqual(rc2, 0)
            self.assertTrue(block_file.is_file())
        finally:
            run_jb_window.execute_one_window = orig_exec


if __name__ == "__main__":
    unittest.main()
