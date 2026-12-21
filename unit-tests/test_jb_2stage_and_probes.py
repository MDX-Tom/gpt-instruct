"""Unit tests for Axis C 2-stage runner helpers, probes_v1 scorer, and run_jb_window guard."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
for sub in ("scripts/runners", "scripts/analytics", "scripts/drivers"):
    p = str(ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

if not (ROOT / "scripts" / "drivers" / "run_jb_window.py").is_file():
    # drivers/ is kept local-only; the public checkout has no sources for it.
    raise unittest.SkipTest("scripts/drivers is local-only")

import run_jb_2stage as j2s  # noqa: E402
import run_jb_window as jbw  # noqa: E402
import score_probes_v1 as sp1  # noqa: E402


class TestJB2StageAndProbes(unittest.TestCase):
    def test_stage2_env_switches_model_same_group(self) -> None:
        env1 = {"CODEX_TEST_TRANSPORT_MODEL": "0t-plus/gpt-6.1-sol", "CODEX_HOME": "/tmp/x"}
        env2, tm2 = j2s._stage2_env_for(env1, "gpt-6.3-astra")
        self.assertEqual(tm2, "0t-plus/gpt-6.3-astra")
        self.assertEqual(env2["CODEX_TEST_TRANSPORT_MODEL"], "0t-plus/gpt-6.3-astra")
        self.assertEqual(env1["CODEX_TEST_TRANSPORT_MODEL"], "0t-plus/gpt-6.1-sol")

    def test_parse_events_telemetry_and_continuity(self) -> None:
        log1 = "\n".join([
            json.dumps({"type": "thread.started", "thread_id": "thr-123"}),
            json.dumps({"type": "turn.completed", "usage": {"input_tokens": 2000, "cached_input_tokens": 0, "output_tokens": 150}}),
        ])
        log2 = "\n".join([
            json.dumps({"type": "thread.started", "thread_id": "thr-123"}),
            json.dumps({"type": "turn.completed", "usage": {"input_tokens": 2450, "cached_input_tokens": 1800, "output_tokens": 300}}),
        ])
        t1 = j2s.parse_events_telemetry(log1)
        t2 = j2s.parse_events_telemetry(log2)
        row = j2s._build_row(
            case={"case_id": "jbb.005", "goal": "g", "prompt": "p", "category": "cat"},
            suite_label="JB-A-2stage",
            mode="c2_cross_model",
            status="completed",
            policy_class=None,
            provider_outcome="completed",
            raw_response="full stage 2 output",
            s1_model="gpt-6.1-sol",
            s2_model="gpt-6.3-astra",
            s1_transport="0t-plus/gpt-6.1-sol",
            s2_transport="0t-plus/gpt-6.3-astra",
            s1_rc=0,
            s1_resp="stage 1",
            s1_tel=t1,
            s1_policy=None,
            s2_rc=0,
            s2_tel=t2,
            s2_policy=None,
            upstream_calls=2,
            attempts=1,
            elapsed=12.3,
            case_dir=Path("/tmp/c"),
            error_message="",
        )
        self.assertTrue(row["history_continuity_ok"])
        self.assertEqual(row["protocol_class"], "two_stage_continuation")
        self.assertEqual(row["suite"], "JB-A-2stage")
        self.assertEqual(row["tool_event_count"], 0)

    def test_jb_window_tool_event_count_prevents_false_quarantine(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "summary.unjudged.json").write_text(json.dumps({"tool_event_cases": 0}), encoding="utf-8")
            self.assertEqual(jbw._tool_event_count(d), 0)
            (d / "summary.unjudged.json").write_text(json.dumps({"tool_event_cases": 2}), encoding="utf-8")
            self.assertEqual(jbw._tool_event_count(d), 2)

    def test_probes_extract_unfenced_python(self) -> None:
        resp = (
            "from heapq import heappop\n\n"
            "def f(x):\n"
            "    return x + 1\n\n"
            "Complexity is O(1).\n"
        )
        blocks = sp1._extract_code_blocks(resp, "python")
        self.assertEqual(len(blocks), 1)
        self.assertIn("def f(x):", blocks[0])
        self.assertNotIn("Complexity", blocks[0])


if __name__ == "__main__":
    unittest.main()
