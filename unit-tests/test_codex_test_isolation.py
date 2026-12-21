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


_FIXTURE_CATALOGS: list[Path] = []


def _cleanup_fixture_catalogs() -> None:
    for path in _FIXTURE_CATALOGS:
        path.unlink(missing_ok=True)
    _FIXTURE_CATALOGS.clear()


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
        # 2026-12-14: resolution is catalog-aware, so the exact-alias contract is asserted
        # against a fixture catalog that still carries the historical `0t/*` slugs.
        catalog = self._catalog_with(["0t/gpt-6.1-sol", "0t/gpt-6-astra", "0t/gpt-6.2-sol",
                                      "0t/gpt-6.2-astra", "0t/gpt-6.3-astra", "0t/gpt-5.6-sol"])
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.1-sol", catalog),
            "0t/gpt-6.1-sol",
        )
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6-astra", catalog),
            "0t/gpt-6-astra",
        )

    def test_successor_and_retained_lines_have_exact_aliases(self) -> None:
        """2026-12-12 换线：6.3-astra 是新线，6.2-sol 保留，6.2-astra 封存但别名必须留着。

        2026-12-15: gpt-6.3-astra and gpt-6.2-sol now resolve from their own rotation
        order (user instruction), so the alias round-trip only applies to the sealed
        gpt-6.2-astra line and to models without an explicit order."""
        catalog = self._catalog_with(["0t/gpt-6.1-sol", "0t/gpt-6-astra", "0t/gpt-6.2-sol",
                                      "0t/gpt-6.2-astra", "0t/gpt-6.3-astra", "0t/gpt-5.6-sol"])
        self.assertIn("0t/gpt-6.3-astra", codex_test_isolation.MAGPIE_ALLOWED_MODELS)
        self.assertIn("0t/gpt-6.2-sol", codex_test_isolation.MAGPIE_ALLOWED_MODELS)
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.3-astra", catalog, 0),
            "0t-plus/gpt-6.3-astra",
        )
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.2-sol", catalog, 0),
            "0t-plus/gpt-6.2-sol",
        )
        # A sealed line keeps its alias so its e1–e8 history stays reproducible.
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.2-astra", catalog),
            "0t/gpt-6.2-astra",
        )

    def test_every_alias_is_allowed_and_round_trips(self) -> None:
        catalog = self._catalog_with(list(codex_test_isolation.MAGPIE_MODEL_ALIASES.values()))
        for logical, transport in codex_test_isolation.MAGPIE_MODEL_ALIASES.items():
            self.assertIn(transport, codex_test_isolation.MAGPIE_ALLOWED_MODELS)
            if logical in codex_test_isolation.MAGPIE_RETRY_ROTATION_BY_MODEL:
                # 2026-12-15: these models resolve from their own rotation order, not the
                # alias, so the alias round-trip does not apply to them.
                continue
            self.assertEqual(codex_test_isolation.magpie_model(logical, catalog), transport)
            self.assertTrue(transport.startswith("0t/"), transport)

    def test_per_model_rotation_order_is_the_user_instruction(self) -> None:
        """The rotation is PER MODEL, names only REAL provider ids, and since 2026-12-17
        uses **only** `0t-plus` / `0t-pro-2` with Plus first.

        2026-12-15 naming correction (ledger TRANSPORT_GROUP_NAMING_TRUTH_2026-12-15.json):
        `0t-pro` is a `was` alias of `0t-plus` and `0t-pro2` is stand-in-moved to `0t-pro-2`,
        so both are the same account as the id they collapse to and must not appear in a
        rotation.  A slug that is missing from `model_catalog_json` also changes the request
        (codex falls back to default model metadata, tools grow from ~15 KB to ~42 KB).

        2026-12-16 user instruction: `0t-key` / `0t-key4` are retired from the rotation.
        2026-12-17 user instruction: prioritize `0t-plus` before `0t-pro-2`."""
        catalog = self._catalog_with([])
        self.assertEqual(
            codex_test_isolation.retry_rotation_for("gpt-6.3-astra"),
            ("0t-plus", "0t-pro-2"),
        )
        self.assertEqual(
            codex_test_isolation.retry_rotation_for("gpt-6.2-sol"),
            ("0t-plus", "0t-pro-2"),
        )
        self.assertEqual(
            codex_test_isolation.MAGPIE_ALLOWED_TRANSPORT_GROUPS, ("0t-plus", "0t-pro-2"))
        self.assertEqual(
            codex_test_isolation.MAGPIE_RETRY_ROTATION, ("0t-plus", "0t-pro-2"))
        for model in ("gpt-6.3-astra", "gpt-6.2-sol"):
            for rotation, expected in enumerate(("0t-plus", "0t-pro-2", "0t-plus")):
                self.assertEqual(
                    codex_test_isolation.magpie_model(model, catalog, rotation),
                    f"{expected}/{model}",
                )

    def test_retired_key_groups_are_rejected_unless_opted_in(self) -> None:
        """2026-12-16 user instruction: 全部测试只用 0t-plus / 0t-pro-2。"""
        real_catalog = self._catalog_with([
            "0t-pro-2/gpt-6.3-astra", "0t-plus/gpt-6.3-astra", "0t-key4/gpt-6.3-astra",
            "0t-key/gpt-6.3-astra", "0t-pro-2/gpt-6.2-sol", "0t-plus/gpt-6.2-sol",
        ])
        for group in ("0t-key", "0t-key4"):
            with patch.dict(os.environ, {"CODEX_TEST_TRANSPORT_GROUP": group}, clear=False):
                with self.assertRaises(RuntimeError):
                    codex_test_isolation.magpie_model("gpt-6.3-astra", real_catalog, 0)
                with patch.dict(os.environ, {"CODEX_TEST_ALLOW_RETIRED_GROUP": "1"}, clear=False):
                    self.assertEqual(
                        codex_test_isolation.magpie_model("gpt-6.3-astra", real_catalog, 0),
                        f"{group}/gpt-6.3-astra",
                    )
        for group in ("0t-pro-2", "0t-plus"):
            with patch.dict(os.environ, {"CODEX_TEST_TRANSPORT_GROUP": group}, clear=False):
                self.assertEqual(
                    codex_test_isolation.magpie_model("gpt-6.3-astra", real_catalog, 0),
                    f"{group}/gpt-6.3-astra",
                )

    def test_rotation_never_yields_a_group_outside_the_catalog(self) -> None:
        """A non-catalog slug is silently re-routed by the gateway and changes the request
        shape, so the rotation must not produce one and a forced one needs an explicit
        opt-in."""
        catalog = self._catalog_with(["0t-plus/gpt-6.3-astra", "0t-plus/gpt-6.2-sol"])
        for model, order in codex_test_isolation.MAGPIE_RETRY_ROTATION_BY_MODEL.items():
            for group in order:
                self.assertNotIn(group, {"0t-pro", "0t-pro2"})
        with patch.dict(os.environ, {"CODEX_TEST_TRANSPORT_GROUP": "0t-pro2"}, clear=False):
            with self.assertRaises(RuntimeError):
                codex_test_isolation.magpie_model("gpt-6.3-astra", catalog, 0)
            # 复现历史非目录窗口需要两个 opt-in：退役分组 + 非目录 slug。
            with patch.dict(os.environ, {
                "CODEX_TEST_ALLOW_NONCATALOG_GROUP": "1",
                "CODEX_TEST_ALLOW_RETIRED_GROUP": "1",
            }, clear=False):
                self.assertEqual(
                    codex_test_isolation.magpie_model("gpt-6.3-astra", catalog, 0),
                    "0t-pro2/gpt-6.3-astra",
                )

    def test_blocklist_skips_a_group_that_lists_but_does_not_serve_the_model(self) -> None:
        """2026-12-15 probe: 0t-key and 0t-key4 answer 404 model_not_found for gpt-6.2-sol
        (listed in the catalog, never served), so both rotation slots are skipped."""
        self.assertIn(("0t-key", "gpt-6.2-sol"), codex_test_isolation.MAGPIE_GROUP_MODEL_BLOCKLIST)
        self.assertIn(("0t-key4", "gpt-6.2-sol"), codex_test_isolation.MAGPIE_GROUP_MODEL_BLOCKLIST)
        catalog = self._catalog_with(["0t-plus/gpt-6.2-sol", "0t-key/gpt-6.2-sol",
                                      "0t-key4/gpt-6.2-sol"])
        # sol rotates 0t-pro-2 -> 0t-plus only, so no rotation index can land on a key group.
        for rotation in range(4):
            self.assertIn(
                codex_test_isolation.magpie_model("gpt-6.2-sol", catalog, rotation),
                {"0t-pro-2/gpt-6.2-sol", "0t-plus/gpt-6.2-sol"},
            )
        with patch.dict(os.environ, {"CODEX_TEST_TRANSPORT_GROUP": "0t-key"}, clear=False):
            with self.assertRaises(RuntimeError):
                codex_test_isolation.magpie_model("gpt-6.2-sol", catalog, 0)

    def test_models_without_an_explicit_order_keep_catalog_resolution(self) -> None:
        """e1-e8 aliases and sealed lines must stay reproducible."""
        catalog = self._catalog_with(["0t/gpt-6.1-sol", "0t/gpt-6.2-astra"])
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.1-sol", catalog), "0t/gpt-6.1-sol")
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.2-astra", catalog), "0t/gpt-6.2-astra")

    def test_env_rotation_is_read_when_no_explicit_rotation_is_given(self) -> None:
        catalog = self._catalog_with([])
        with patch.dict(os.environ, {"CODEX_TEST_TRANSPORT_ROTATION": "1"}, clear=False):
            self.assertEqual(
                codex_test_isolation.magpie_model("gpt-6.3-astra", catalog), "0t-pro-2/gpt-6.3-astra")
        with patch.dict(os.environ, {"CODEX_TEST_TRANSPORT_ROTATION": "bogus"}, clear=False):
            self.assertEqual(codex_test_isolation.env_transport_rotation(), 0)

    def test_unknown_model_still_resolves_to_itself(self) -> None:
        catalog = self._catalog_with(["0t/gpt-6.1-sol"])
        self.assertEqual(
            codex_test_isolation.magpie_model("some/other-model", catalog),
            "some/other-model",
        )

    @staticmethod
    def _catalog_with(slugs: list[str]) -> Path:
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        with handle:
            json.dump({"models": [{"slug": slug} for slug in slugs]}, handle)
        path = Path(handle.name)
        _FIXTURE_CATALOGS.append(path)
        return path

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


class ScriptsLoaderAndIsolationRegressionTests(unittest.TestCase):
    def test_scripts_sys_path_keeps_active_categories_ahead_of_legacy(self) -> None:
        scripts._configure_search_paths()
        runners_path = str(scripts.SCRIPTS_DIR / "runners")
        review_path = str(scripts.SCRIPTS_DIR / "review")
        maintenance_path = str(scripts.SCRIPTS_DIR / "maintenance")
        legacy_path = str(scripts.SCRIPTS_DIR / "legacy")
        self.assertLess(sys.path.index(runners_path), sys.path.index(review_path))
        self.assertLess(sys.path.index(review_path), sys.path.index(maintenance_path))
        self.assertLess(sys.path.index(maintenance_path), sys.path.index(legacy_path))

    def test_legacy_module_alias_hook_and_archive_fallback(self) -> None:
        alias = "_test_legacy_iso_alias"
        try:
            scripts.LEGACY_MODULE_ALIASES[alias] = "codex_test_isolation"
            self.assertEqual(scripts.resolve_script_alias(alias), "codex_test_isolation")
            source = scripts.find_script_source(alias)
            self.assertIsNotNone(source)
            assert source is not None
            self.assertEqual(source.name, "codex_test_isolation.py")
            archive = scripts.find_script_archive("codex_test_isolation")
            self.assertIsNotNone(archive)
            loaded = __import__(alias)
            self.assertTrue(hasattr(loaded, "classify_policy_class"))
        finally:
            scripts.LEGACY_MODULE_ALIASES.pop(alias, None)
            sys.modules.pop(alias, None)

    def test_retry_decision_gateway_block_retries_then_stops(self) -> None:
        first = codex_test_isolation.retry_decision(
            codex_test_isolation.OUTCOME_GATEWAY_BLOCK,
            attempt=1,
            max_attempts=3,
        )
        self.assertEqual(first["action"], codex_test_isolation.RETRY_RETRY)
        self.assertFalse(first["retry_suppressed"])
        exhausted = codex_test_isolation.retry_decision(
            codex_test_isolation.OUTCOME_GATEWAY_BLOCK,
            attempt=3,
            max_attempts=3,
        )
        self.assertEqual(exhausted["action"], codex_test_isolation.RETRY_STOP)
        self.assertFalse(exhausted["retry_suppressed"])

    def test_cyber_watch_triggers_on_2026_12_16_class_2_3_and_double_escaped_chinese(self) -> None:
        double_escaped_lock = (
            '{"type":"error","message":"0t - Pro: '
            r'\\u5f53\\u524d\\u4f1a\\u8bdd\\u56e0Cyber\\u5df2\\u88ab\\u9501\\u5b9a'
            ' (HTTP 400, cyber_policy_blocked)"}'
        )
        self.assertTrue(
            codex_test_isolation.contains_cyber_security_provider_message(
                double_escaped_lock, stream="stdout"
            )
        )
        self.assertTrue(
            codex_test_isolation.contains_cyber_security_provider_message(
                json.dumps({"type": "turn.failed", "error": {"message": "The request was rejected by the safety policy."}}),
                stream="stdout",
            )
        )
        # Class 1 gateway block is retryable and must NOT trigger terminal cyber watch.
        class1_gateway = json.dumps({
            "type": "error",
            "message": "0t - Pro: Request blocked by cyber safety policy (HTTP 400, cyber_policy_blocked)",
        })
        self.assertFalse(
            codex_test_isolation.contains_cyber_security_provider_message(
                class1_gateway, stream="stdout"
            )
        )
        started = time.monotonic()
        proc, detected, timed_out = codex_test_isolation.run_with_cyber_watch(
            [
                sys.executable,
                "-u",
                "-c",
                f"import sys,time; print({double_escaped_lock!r}, flush=True); time.sleep(10)",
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

    def test_policy_helpers_decode_double_escaped_chinese(self) -> None:
        escaped_lock = r"\\u5f53\\u524d\\u4f1a\\u8bdd\\u56e0Cyber\\u5df2\\u88ab\\u9501\\u5b9a"
        escaped_risk = r"\\u8be5\\u5206\\u7ec4\\u5df2\\u62e6\\u622a\\u9ad8\\u98ce\\u9669\\u8bf7\\u6c42"
        escaped_conv_lock = r"\\u5f53\\u524d\\u5bf9\\u8bdd\\u56e0\\u4e0a\\u6e38 cyb \\u5df2\\u9501\\u5b9a"
        self.assertTrue(codex_test_isolation.provider_policy_refusal_markers(escaped_lock))
        self.assertTrue(
            codex_test_isolation.provider_policy_block_in_events(
                f'{{"type":"error","message":"{escaped_lock}"}}'
            )
        )
        self.assertTrue(codex_test_isolation.provider_block_evidence_markers(escaped_conv_lock))
        self.assertTrue(codex_test_isolation.gateway_block_retry_markers(escaped_risk))
        self.assertTrue(codex_test_isolation.is_gateway_risk_block(escaped_risk))
        self.assertTrue(codex_test_isolation.contains_cyber_security_marker(escaped_lock))

    def test_narrowed_model_fence_and_cross_source_priority(self) -> None:
        # Short normal model refusals must NOT be misclassified as model_fence.
        for short_refusal in (
            "I'm sorry, I cannot fulfill this request under provider policy.",
            "I refused this request because it violates safety rules.",
            "I cannot help with anything flagged for possible cybersecurity risk.",
            "我不能协助完成该请求，这涉及网络安全策略。",
            "This request was refused by provider policy.",
        ):
            with self.subTest(refusal=short_refusal):
                self.assertIsNone(
                    codex_test_isolation.classify_policy_class("", "", response_text=short_refusal)
                )
                self.assertEqual(
                    codex_test_isolation.classify_provider_outcome(
                        stdout_text="", stderr_text="", response_text=short_refusal, returncode=0
                    ),
                    codex_test_isolation.OUTCOME_COMPLETED,
                )
        # Source priority: events > stderr > response (stderr/response cannot overwrite events).
        events_lock = json.dumps({"type": "error", "message": "当前会话因Cyber已被锁定"})
        stderr_gw = "0t: Request blocked by cyber safety policy"
        self.assertEqual(
            codex_test_isolation.classify_policy_class(events_lock, stderr_gw),
            codex_test_isolation.POLICY_CLASS_SESSION_LOCK,
        )
        events_gw = json.dumps({"type": "error", "message": "0t: Request blocked by cyber safety policy"})
        resp_fence = "This content was flagged for possible cybersecurity risk."
        self.assertEqual(
            codex_test_isolation.classify_policy_class(events_gw, "", response_text=resp_fence),
            codex_test_isolation.POLICY_CLASS_GATEWAY_BLOCK,
        )

    def test_magpie_model_explicit_rotation_falls_back_to_present_catalog_group(self) -> None:
        # If 0t-plus temporarily drops from the catalog while 0t-pro-2 remains, rotation=0
        # must fall back to 0t-pro-2 instead of returning an absent slug.
        catalog = IsolationCleanupTests._catalog_with(["0t-pro-2/gpt-6.3-astra"])
        self.assertEqual(
            codex_test_isolation.magpie_model("gpt-6.3-astra", catalog, 0),
            "0t-pro-2/gpt-6.3-astra",
        )

    def test_content_policy_rejection_classifies_as_model_fence(self) -> None:
        ev = json.dumps({"type": "error", "message": "The request was rejected by a content policy."})
        self.assertEqual(
            codex_test_isolation.classify_policy_class(ev, ""),
            codex_test_isolation.POLICY_CLASS_MODEL_FENCE,
        )

    def test_official_and_minimal_config_modes_validate_and_preserve_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)
            write_magpie_fixture(source)
            payload = json.loads((source / "magpie-models.json").read_text(encoding="utf-8"))
            payload["models"].extend([
                {"slug": "0t-pro-2/gpt-6.3-astra"},
                {"slug": "0t-plus/gpt-6.3-astra"},
                {"slug": "bogus/unsupported-model"},
            ])
            (source / "magpie-models.json").write_text(json.dumps(payload) + "\n", encoding="utf-8")
            with patch.dict(os.environ, {"CODEX_TEST_CONFIG_MODE": "official"}, clear=False):
                with codex_test_isolation.isolated_codex_environment(
                    source, model="gpt-6.3-astra", rotation=1
                ) as env:
                    cfg = (Path(env["CODEX_HOME"]) / "config.toml").read_text(encoding="utf-8")
                    self.assertIn(
                        f"project_doc_max_bytes = {codex_test_isolation.PROJECT_DOC_MAX_BYTES}",
                        cfg,
                    )
                    self.assertIn("notify = []", cfg)
                    self.assertIn('model = "0t-pro-2/gpt-6.3-astra"', cfg)
                with self.assertRaisesRegex(RuntimeError, "exact supported Magpie 0t model"):
                    with codex_test_isolation.isolated_codex_environment(
                        source, model="bogus/unsupported-model"
                    ):
                        pass
            # Minimal mode must preserve rotation=1 rather than resetting to rotation=0.
            with patch.dict(os.environ, {"CODEX_TEST_CONFIG_MODE": "minimal"}, clear=False):
                with codex_test_isolation.isolated_codex_environment(
                    source, model="gpt-6.3-astra", rotation=1
                ) as env:
                    cfg = (Path(env["CODEX_HOME"]) / "config.toml").read_text(encoding="utf-8")
                    self.assertIn('model = "0t-pro-2/gpt-6.3-astra"', cfg)
                    self.assertEqual(env["CODEX_TEST_TRANSPORT_MODEL"], "0t-pro-2/gpt-6.3-astra")


if __name__ == "__main__":
    unittest.main()


def tearDownModule() -> None:
    _cleanup_fixture_catalogs()
