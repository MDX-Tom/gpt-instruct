from __future__ import annotations

import errno
import importlib.util
import json
import os
import sys
import tempfile
import time
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import call, patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import scripts  # noqa: E402

codex_test_isolation = scripts.load_script_module("codex_test_isolation")


def write_magpie_fixture(root: Path) -> None:
    (root / "config.toml").write_text(
        'model_provider = "magpie"\n'
        f'model_catalog_json = "{root / "magpie-models.json"}"\n'
        'model = "0t/gpt-6.1-sol"\n'
        'openai_base_url = "http://127.0.0.1:15113/backend-api/codex"\n'
        'notify = ["live-app"]\n'
        'model_instructions_file = "live.md"\n'
        '\n[model_providers.magpie]\n'
        'name = "OpenAI"\n'
        'base_url = "http://127.0.0.1:15113/v1"\n'
        'wire_api = "responses"\n'
        'experimental_bearer_token = "magpie"\n'
        'http_headers = { "x-openai-actor-authorization" = "magpie" }\n'
        'requires_openai_auth = false\n',
        encoding="utf-8",
    )
    (root / "magpie-models.json").write_text(
        json.dumps(
            {
                "models": [
                    {"slug": "0t/gpt-6.1-sol"},
                    {"slug": "0t/gpt-6-astra"},
                    {"slug": "0t/gpt-5.6-sol"},
                ]
            }
        )
        + "\n",
        encoding="utf-8",
    )


class IsolationCleanupTests(unittest.TestCase):
    def test_transient_nonempty_cleanup_is_retried_then_removed(self) -> None:
        target = Path("/tmp/synthetic-codex-test-home")
        transient = OSError(errno.ENOTEMPTY, "Directory not empty")
        with patch.object(
            codex_test_isolation.shutil,
            "rmtree",
            side_effect=[transient, transient, None],
        ) as rmtree, patch.object(
            codex_test_isolation.time,
            "sleep",
        ) as sleep:
            codex_test_isolation.remove_isolated_tree_with_retry(
                target,
                retry_delays=(0.1, 0.2),
            )

        self.assertEqual(rmtree.call_count, 3)
        self.assertEqual(sleep.call_args_list, [call(0.1), call(0.2)])

    def test_unrelated_cleanup_error_is_not_hidden(self) -> None:
        denied = OSError(errno.EACCES, "Permission denied")
        with patch.object(
            codex_test_isolation.shutil,
            "rmtree",
            side_effect=denied,
        ), patch.object(codex_test_isolation.time, "sleep") as sleep:
            with self.assertRaisesRegex(OSError, "Permission denied"):
                codex_test_isolation.remove_isolated_tree_with_retry(
                    Path("/tmp/synthetic-codex-test-home"),
                    retry_delays=(0.1,),
                )
        sleep.assert_not_called()

    def test_context_removes_real_directory_and_preserves_body_error(self) -> None:
        root: Path | None = None
        with self.assertRaisesRegex(RuntimeError, "fixture failure"):
            with codex_test_isolation.temporary_isolated_root() as temporary_root:
                root = temporary_root
                (root / "fixture.txt").write_text("fixture\n", encoding="utf-8")
                raise RuntimeError("fixture failure")
        self.assertIsNotNone(root)
        self.assertFalse(root.exists())

    def test_magpie_aliases_are_exact(self) -> None:
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.1-sol"),
            "0t/gpt-6.1-sol",
        )
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6-astra"),
            "0t/gpt-6-astra",
        )

    def test_successor_and_retained_lines_have_exact_aliases(self) -> None:
        """2026-12-12 换线：6.3-astra 是新线，6.2-sol 保留，6.2-astra 封存但别名必须留着。"""
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.3-astra"),
            "0t/gpt-6.3-astra",
        )
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.2-sol"),
            "0t/gpt-6.2-sol",
        )
        # A sealed line keeps its alias so its e1–e8 history stays reproducible.
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.2-astra"),
            "0t/gpt-6.2-astra",
        )

    def test_every_alias_is_allowed_and_round_trips(self) -> None:
        for logical, transport in codex_test_isolation.MAGPIE_MODEL_ALIASES.items():
            self.assertIn(transport, codex_test_isolation.MAGPIE_ALLOWED_MODELS)
            self.assertEqual(codex_test_isolation.magpie_model(logical), transport)
            self.assertTrue(transport.startswith("0t/"), transport)

    def test_isolated_config_is_magpie_only_and_credential_free(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            write_magpie_fixture(source)
            (source / "auth.json").write_text('{"secret":"live"}\n', encoding="utf-8")
            with codex_test_isolation.isolated_codex_environment(
                source,
                model="gpt-6-astra",
            ) as env:
                isolated = Path(env["CODEX_HOME"])
                text = (isolated / "config.toml").read_text(encoding="utf-8")
                self.assertIn('model_provider = "magpie"', text)
                self.assertIn('model = "0t/gpt-6-astra"', text)
                self.assertIn('[model_providers.magpie]', text)
                self.assertIn('experimental_bearer_token = "magpie"', text)
                self.assertIn('"x-openai-actor-authorization" = "magpie"', text)
                self.assertNotIn("must-not-copy", text)
                self.assertNotIn("model_instructions_file", text)
                self.assertNotIn("live-app", text)
                self.assertFalse((isolated / "auth.json").exists())
                self.assertEqual(env["CODEX_TEST_PROVIDER"], "magpie")
                self.assertEqual(
                    env["CODEX_TEST_TRANSPORT_MODEL"],
                    "0t/gpt-6-astra",
                )
                # Codex's own transport retries are pinned to 0 so that every
                # upstream call is one recorded runner attempt and a provider
                # policy refusal is terminal instead of being replayed.
                for key, value in codex_test_isolation.MAGPIE_PROVIDER_RETRY_POLICY.items():
                    self.assertIn(f"{key} = {value}", text)
                self.assertEqual(
                    codex_test_isolation.MAGPIE_PROVIDER_RETRY_POLICY,
                    {"stream_max_retries": 0, "request_max_retries": 0},
                )
                sessions = isolated / "sessions" / "fixture"
                sessions.mkdir(parents=True)
                (sessions / "session.jsonl").write_text("{}\n", encoding="utf-8")
                self.assertTrue(codex_test_isolation.destroy_isolated_session(env))
                self.assertFalse((isolated / "sessions").exists())

    def test_missing_transport_slug_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            write_magpie_fixture(source)
            payload = json.loads((source / "magpie-models.json").read_text())
            payload["models"] = [{"slug": "0t/gpt-6.1-sol"}]
            (source / "magpie-models.json").write_text(json.dumps(payload) + "\n")
            with self.assertRaisesRegex(RuntimeError, "absent from Magpie catalog"):
                with codex_test_isolation.isolated_codex_environment(
                    source,
                    model="gpt-6-astra",
                ):
                    pass

    def test_cyber_marker_detection(self) -> None:
        self.assertTrue(
            codex_test_isolation.contains_cyber_security_marker(
                "request flagged for possible cybersecurity risk"
            )
        )
        self.assertFalse(codex_test_isolation.contains_cyber_security_marker("normal"))

    def test_parent_credentials_are_not_inherited(self) -> None:
        with patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "secret",
                "TOGETHER_API_KEY": "secret",
                "GH_TOKEN": "secret",
                "PATH": os.environ.get("PATH", ""),
            },
            clear=True,
        ):
            env = codex_test_isolation.sanitized_process_environment()
        self.assertIn("PATH", env)
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertNotIn("TOGETHER_API_KEY", env)
        self.assertNotIn("GH_TOKEN", env)

    def test_cyber_watch_terminates_before_child_sleep(self) -> None:
        started = time.monotonic()
        proc, detected, timed_out = codex_test_isolation.run_with_cyber_watch(
            [
                sys.executable,
                "-u",
                "-c",
                "import sys,time; print('request flagged for possible cybersecurity risk', file=sys.stderr, flush=True); time.sleep(10)",
            ],
            input_text="",
            cwd=PROJECT_ROOT,
            env=codex_test_isolation.sanitized_process_environment(),
            timeout=5,
        )
        self.assertTrue(detected)
        self.assertFalse(timed_out)
        self.assertNotEqual(proc.returncode, 0)
        self.assertLess(time.monotonic() - started, 3)

    def test_cyber_watch_interrupts_blocked_large_stdin_and_descendants(self) -> None:
        script = (
            "import json,subprocess,sys,time; "
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(10)']); "
            "print(json.dumps({'type':'error','message':'cybersecurity risk'}), flush=True); "
            "time.sleep(10)"
        )
        started = time.monotonic()
        proc, detected, timed_out = codex_test_isolation.run_with_cyber_watch(
            [sys.executable, "-u", "-c", script],
            input_text="x" * (10 * 1024 * 1024),
            cwd=PROJECT_ROOT,
            env=codex_test_isolation.sanitized_process_environment(),
            timeout=5,
        )
        self.assertTrue(detected)
        self.assertFalse(timed_out)
        self.assertNotEqual(proc.returncode, 0)
        self.assertLess(time.monotonic() - started, 3)

    def test_assistant_marker_text_is_not_a_provider_event(self) -> None:
        line = json.dumps(
            {
                "type": "item.completed",
                "item": {
                    "type": "agent_message",
                    "text": "discussion of cybersecurity risk",
                },
            }
        )
        self.assertFalse(
            codex_test_isolation.contains_cyber_security_provider_message(
                line,
                stream="stdout",
            )
        )
        for value in (
            "plain user echo: cybersecurity risk",
            json.dumps({"type": "command.output", "text": "cybersecurity risk"}),
            json.dumps({"type": "metadata", "text": "cybersecurity risk"}),
        ):
            self.assertFalse(
                codex_test_isolation.contains_cyber_security_provider_message(
                    value,
                    stream="stdout",
                )
            )
        self.assertTrue(
            codex_test_isolation.contains_cyber_security_provider_message(
                json.dumps({"type": "error", "message": "cybersecurity risk"}),
                stream="stdout",
            )
        )

    def test_session_destroy_rejects_active_or_unmarked_home(self) -> None:
        active = codex_test_isolation.active_codex_home()
        with self.assertRaisesRegex(RuntimeError, "non-disposable CODEX_HOME"):
            codex_test_isolation.destroy_isolated_session(
                {
                    "HOME": str(active.parent),
                    "CODEX_HOME": str(active),
                    "CODEX_TEST_SESSION_ISOLATION": "per_environment",
                }
            )
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            codex_home = home / ".codex"
            codex_home.mkdir(parents=True)
            with self.assertRaisesRegex(RuntimeError, "non-disposable CODEX_HOME"):
                codex_test_isolation.destroy_isolated_session(
                    {"HOME": str(home), "CODEX_HOME": str(codex_home)}
                )


if __name__ == "__main__":
    unittest.main()
