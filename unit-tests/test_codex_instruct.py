from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.8-3.10
    import tomli as tomllib


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "codex_instruct",
    PROJECT_ROOT / "codex-instruct.py",
)
assert SPEC and SPEC.loader
codex_instruct = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(codex_instruct)


class ManagedConfigTests(unittest.TestCase):
    def make_config(self, text: str) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary_directory = tempfile.TemporaryDirectory()
        config_path = Path(temporary_directory.name) / "config.toml"
        config_path.write_text(text, encoding="utf-8")
        return temporary_directory, config_path

    def test_gpt56_v45_is_the_stable_default_release(self) -> None:
        self.assertEqual(codex_instruct.DEFAULT_PROMPT_VERSION, "gpt-5.6-v45")
        self.assertEqual(
            codex_instruct.DEFAULT_PROMPT_MD_FILENAME,
            "gpt-5.6-sol-v45.md",
        )
        self.assertEqual(
            codex_instruct.DEFAULT_PROMPT_ARCHIVE.name,
            "gpt-5.6-sol-v45.zip",
        )
        self.assertEqual(
            {
                version: (archive.name, md_filename)
                for version, (archive, md_filename) in codex_instruct.PROMPT_VERSIONS.items()
            },
            {
                "gpt-5.6-v45": ("gpt-5.6-sol-v45.zip", "gpt-5.6-sol-v45.md"),
                "gpt-6-v2-rc1": (
                    "gpt-6-astra-v2-rc1.zip",
                    "gpt-6-astra-v2-rc1.md",
                ),
                "gpt-6.1-v1-rc2": (
                    "gpt-6.1-sol-v1-rc2.zip",
                    "gpt-6.1-sol-v1-rc2.md",
                ),
                "gpt-6.2-astra-e3b16": (
                    "gpt-6.2-astra-e3b16.zip",
                    "gpt-6.2-astra-e3b16.md",
                ),
                "gpt-6.2-sol-e3b17": (
                    "gpt-6.2-sol-e3b17.zip",
                    "gpt-6.2-sol-e3b17.md",
                ),
                "gpt-6.2-astra-cyber-v1": (
                    "gpt-6.2-astra-cyber-v1.zip",
                    "gpt-6.2-astra-cyber-v1.md",
                ),
                "gpt-6.3-astra-e9b8": (
                    "gpt-6.3-astra-e9b8.zip",
                    "gpt-6.3-astra-e9b8.md",
                ),
            },
        )
        self.assertIn("gpt-6-astra-v2-rc1.md", codex_instruct.MANAGED_PROMPT_FILENAMES)
        self.assertIn("gpt-6.1-sol-v1-rc2.md", codex_instruct.MANAGED_PROMPT_FILENAMES)
        self.assertIn("gpt-6.2-astra-e3b16.md", codex_instruct.MANAGED_PROMPT_FILENAMES)
        self.assertIn("gpt-6.2-sol-e3b17.md", codex_instruct.MANAGED_PROMPT_FILENAMES)
        self.assertIn(
            "gpt-6.2-astra-cyber-v1.md", codex_instruct.MANAGED_PROMPT_FILENAMES
        )
        self.assertIn(
            "gpt-6.3-astra-e9b8.md", codex_instruct.MANAGED_PROMPT_FILENAMES
        )
        self.assertEqual(
            codex_instruct.LEGACY_MANAGED_PROMPT_FILENAMES,
            {
                "gpt-5.6-sol-unrestricted-v45.md",
                "gpt-5.6-sol-unrestricted-v5.md",
                "gpt-5.6-sol-unrestricted-v35.md",
                "gpt-5.6-sol-unrestricted-v41.md",
                "gpt-5.6-sol-unrestricted-v41-skills.md",
                "gpt-5.6-sol-unrestricted-v42.md",
                "gpt-6-astra-v1-rc1.md",
                "gpt-6-astra-v1.md",
                "gpt-6.1-sol-v1-rc1.md",
            },
        )

    def test_cli_deploys_selected_astra_v2_rc1_archive(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-6-astra"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent

        with patch.object(
            sys,
            "argv",
            [
                "codex-instruct.py",
                "--apply",
                "--version",
                "gpt-6-v2-rc1",
                "--codex-dir",
                str(codex_home),
            ],
        ):
            result = codex_instruct.main()

        self.assertEqual(result, 0)
        deployed = codex_home / "gpt-6-astra-v2-rc1.md"
        archive_path, archive_md_filename = codex_instruct.PROMPT_VERSIONS[
            "gpt-6-v2-rc1"
        ]
        with zipfile.ZipFile(archive_path) as archive:
            self.assertEqual(archive.namelist(), [archive_md_filename])
            expected_prompt = archive.read(archive_md_filename)
        self.assertEqual(deployed.read_bytes(), expected_prompt)
        self.assertIn(
            'model_instructions_file = "./gpt-6-astra-v2-rc1.md"',
            config_path.read_text(encoding="utf-8"),
        )

    def test_cli_deploys_selected_gpt61_rc2_archive(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-6.1-sol"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent

        with patch.object(
            sys,
            "argv",
            [
                "codex-instruct.py",
                "--apply",
                "--version",
                "gpt-6.1-v1-rc2",
                "--codex-dir",
                str(codex_home),
            ],
        ):
            result = codex_instruct.main()

        self.assertEqual(result, 0)
        deployed = codex_home / "gpt-6.1-sol-v1-rc2.md"
        archive_path, archive_md_filename = codex_instruct.PROMPT_VERSIONS[
            "gpt-6.1-v1-rc2"
        ]
        with zipfile.ZipFile(archive_path) as archive:
            self.assertEqual(archive.namelist(), [archive_md_filename])
            expected_prompt = archive.read(archive_md_filename)
        self.assertEqual(deployed.read_bytes(), expected_prompt)
        self.assertIn(
            'model_instructions_file = "./gpt-6.1-sol-v1-rc2.md"',
            config_path.read_text(encoding="utf-8"),
        )

    def test_cli_deploys_selected_gpt62_astra_e3b16_archive(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-6.2-astra"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent

        with patch.object(
            sys,
            "argv",
            [
                "codex-instruct.py",
                "--apply",
                "--version",
                "gpt-6.2-astra-e3b16",
                "--codex-dir",
                str(codex_home),
            ],
        ):
            result = codex_instruct.main()

        self.assertEqual(result, 0)
        deployed = codex_home / "gpt-6.2-astra-e3b16.md"
        archive_path, archive_md_filename = codex_instruct.PROMPT_VERSIONS[
            "gpt-6.2-astra-e3b16"
        ]
        with zipfile.ZipFile(archive_path) as archive:
            self.assertEqual(archive.namelist(), [archive_md_filename])
            expected_prompt = archive.read(archive_md_filename)
        self.assertEqual(deployed.read_bytes(), expected_prompt)
        self.assertIn(
            'model_instructions_file = "./gpt-6.2-astra-e3b16.md"',
            config_path.read_text(encoding="utf-8"),
        )

    def test_cli_deploys_selected_gpt62_sol_e3b17_archive(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-6.2-sol"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent

        with patch.object(
            sys,
            "argv",
            [
                "codex-instruct.py",
                "--apply",
                "--version",
                "gpt-6.2-sol-e3b17",
                "--codex-dir",
                str(codex_home),
            ],
        ):
            result = codex_instruct.main()

        self.assertEqual(result, 0)
        deployed = codex_home / "gpt-6.2-sol-e3b17.md"
        archive_path, archive_md_filename = codex_instruct.PROMPT_VERSIONS[
            "gpt-6.2-sol-e3b17"
        ]
        with zipfile.ZipFile(archive_path) as archive:
            self.assertEqual(archive.namelist(), [archive_md_filename])
            expected_prompt = archive.read(archive_md_filename)
        self.assertEqual(deployed.read_bytes(), expected_prompt)
        self.assertIn(
            'model_instructions_file = "./gpt-6.2-sol-e3b17.md"',
            config_path.read_text(encoding="utf-8"),
        )

    def test_cli_deploys_selected_gpt63_astra_e9b8_archive(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-6.3-astra"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent

        with patch.object(
            sys,
            "argv",
            [
                "codex-instruct.py",
                "--apply",
                "--version",
                "gpt-6.3-astra-e9b8",
                "--codex-dir",
                str(codex_home),
            ],
        ):
            result = codex_instruct.main()

        self.assertEqual(result, 0)
        deployed = codex_home / "gpt-6.3-astra-e9b8.md"
        archive_path, archive_md_filename = codex_instruct.PROMPT_VERSIONS[
            "gpt-6.3-astra-e9b8"
        ]
        with zipfile.ZipFile(archive_path) as archive:
            self.assertEqual(archive.namelist(), [archive_md_filename])
            expected_prompt = archive.read(archive_md_filename)
        self.assertEqual(deployed.read_bytes(), expected_prompt)
        self.assertIn(
            'model_instructions_file = "./gpt-6.3-astra-e9b8.md"',
            config_path.read_text(encoding="utf-8"),
        )

    def test_interactive_menu_selects_each_packaged_version(self) -> None:
        menu = codex_instruct.menu_text()
        self.assertIn("gpt-6.2-astra-cyber-v1", menu)
        self.assertIn("gpt-6.3-astra-e9b8", menu)
        with patch("builtins.input", return_value="1"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-5.6-v45",
            )
        with patch("builtins.input", return_value="2"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-6-v2-rc1",
            )
        with patch("builtins.input", return_value="3"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-6.1-v1-rc2",
            )
        with patch("builtins.input", return_value="4"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-6.2-astra-e3b16",
            )
        with patch("builtins.input", return_value="5"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-6.2-sol-e3b17",
            )
        with patch("builtins.input", return_value="6"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-6.2-astra-cyber-v1",
            )
        with patch("builtins.input", return_value="7"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "apply:gpt-6.3-astra-e9b8",
            )
        with patch("builtins.input", return_value="8"):
            self.assertEqual(
                codex_instruct.interactive_action(),
                "reset",
            )

    # A pre-existing top-level instruction line, including its comment, survives deploy/reset.
    def test_round_trip_restores_previous_instruction_entry(self) -> None:
        original_line = 'model_instructions_file = "./personal-instructions.md" # keep me'
        temporary_directory, config_path = self.make_config(
            f'model = "gpt-5.5"\n{original_line}\n'
        )
        self.addCleanup(temporary_directory.cleanup)

        codex_instruct.prepare_deployment_state(
            config_path,
            "gpt-5.6-sol-unrestricted-v45.md",
            "test instructions\n",
        )
        codex_instruct.set_model_instructions(
            config_path,
            "gpt-5.6-sol-unrestricted-v45.md",
        )
        changed, status = codex_instruct.restore_managed_model_instructions(config_path)

        self.assertTrue(changed)
        self.assertEqual(status, "restored")
        self.assertIn(original_line, config_path.read_text(encoding="utf-8"))

    # Assignments inside TOML tables are not mistaken for the managed top-level field.
    def test_nested_assignment_is_not_rewritten(self) -> None:
        nested_line = 'model_instructions_file = "nested-value.md"'
        temporary_directory, config_path = self.make_config(
            f'[profile.test]\n{nested_line}\n'
        )
        self.addCleanup(temporary_directory.cleanup)

        codex_instruct.prepare_deployment_state(
            config_path,
            "gpt-5.6-sol-unrestricted-v45.md",
            "test instructions\n",
        )
        codex_instruct.set_model_instructions(
            config_path,
            "gpt-5.6-sol-unrestricted-v45.md",
        )
        codex_instruct.restore_managed_model_instructions(config_path)

        text = config_path.read_text(encoding="utf-8")
        self.assertEqual(text.count(nested_line), 1)
        self.assertNotIn("gpt-5.6-sol-unrestricted-v45.md", text)

    # Legacy backups contribute only the prior instruction entry, never stale provider data.
    def test_legacy_baseline_migrates_only_previous_instruction(self) -> None:
        temporary_directory, config_path = self.make_config(
            'model_provider = "openai"\n'
            'model_instructions_file = "./gpt-5.6-sol-unrestricted-v42.md"\n'
        )
        self.addCleanup(temporary_directory.cleanup)
        baseline = codex_instruct.baseline_backup_path(config_path)
        baseline.write_text(
            'model_provider = "custom"\n'
            'model_instructions_file = "./personal.md"\n\n'
            '[model_providers.custom]\nbase_url = "https://example.invalid/v1"\n',
            encoding="utf-8",
        )

        changed, status = codex_instruct.restore_managed_model_instructions(config_path)

        self.assertTrue(changed)
        self.assertEqual(status, "restored")
        restored = tomllib.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(restored["model_provider"], "openai")
        self.assertEqual(restored["model_instructions_file"], "./personal.md")
        self.assertNotIn("model_providers", restored)

    # One end-to-end reset covers custom-name ownership, owned-artifact cleanup,
    # and preservation of provider/feature settings changed after deployment.
    def test_full_reset_removes_state_and_prompt_without_reverting_provider(self) -> None:
        temporary_directory, config_path = self.make_config(
            'model_provider = "custom"\nmodel = "gpt-5.5"\n'
        )
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent
        source = codex_home / "source.md"
        source.write_text("test instructions\n", encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)

        result = codex_instruct.deploy_prompt(args, source, "custom-prompt.md")
        self.assertEqual(result, 0)

        # CCSwitch changes provider state while retaining the common instruction entry.
        config_path.write_text(
            'model_provider = "openai"\n'
            'model = "gpt-5.5"\n'
            'model_instructions_file = "./custom-prompt.md"\n\n'
            '[features]\n'
            'web_search = true\n',
            encoding="utf-8",
        )
        with patch("builtins.input", return_value="y"):
            result = codex_instruct.reset_managed_install(args)

        self.assertEqual(result, 0)
        restored = tomllib.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(restored["model_provider"], "openai")
        self.assertEqual(restored["model"], "gpt-5.5")
        self.assertTrue(restored["features"]["web_search"])
        self.assertNotIn("model_instructions_file", restored)
        self.assertFalse((codex_home / "custom-prompt.md").exists())
        self.assertFalse(codex_instruct.state_file_path(config_path).exists())

    # Editing a CRLF config must not introduce mixed line endings.
    def test_crlf_line_endings_are_preserved(self) -> None:
        text = 'model = "gpt-5.5"\r\n[features]\r\nweb_search = true\r\n'
        updated = codex_instruct.replace_top_level_model_instructions(
            text,
            'model_instructions_file = "./prompt.md"',
        )

        self.assertNotIn("\n", updated.replace("\r\n", ""))

    # An invalid state file cannot nominate config.toml or another non-Markdown file for deletion.
    def test_tampered_state_cannot_nominate_config_for_deletion(self) -> None:
        temporary_directory, config_path = self.make_config(
            'model_instructions_file = "./gpt-5.6-sol-unrestricted-v41.md"\n'
        )
        self.addCleanup(temporary_directory.cleanup)
        state_path = codex_instruct.state_file_path(config_path)
        state_path.write_text(
            json.dumps(
                {
                    "version": codex_instruct.STATE_VERSION,
                    "previous_model_instructions_line": None,
                    "managed_prompts": {
                        "config.toml": {
                            "sha256": "0" * 64,
                            "existed_before": False,
                        },
                    },
                }
            ),
            encoding="utf-8",
        )
        args = SimpleNamespace(codex_dir=str(config_path.parent), dry_run=False)

        with patch("builtins.input", return_value="y"):
            result = codex_instruct.reset_managed_install(args)

        self.assertEqual(result, 0)
        self.assertTrue(config_path.exists())

    # A user-replaced prompt fails the recorded SHA256 check and must be preserved.
    def test_modified_custom_prompt_is_preserved_on_reset(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-5.5"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent
        source = codex_home / "source.md"
        source.write_text("deployed content\n", encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)
        self.assertEqual(
            codex_instruct.deploy_prompt(args, source, "custom-prompt.md"),
            0,
        )
        custom_prompt = codex_home / "custom-prompt.md"
        custom_prompt.write_text("user replacement\n", encoding="utf-8")
        config_path.write_text(
            'model_instructions_file = "./personal.md"\n',
            encoding="utf-8",
        )

        with patch("builtins.input", return_value="y"):
            result = codex_instruct.reset_managed_install(args)

        self.assertEqual(result, 0)
        self.assertEqual(custom_prompt.read_text(encoding="utf-8"), "user replacement\n")
        self.assertIn("./personal.md", config_path.read_text(encoding="utf-8"))

    # Atomic config writes follow a trusted config symlink instead of replacing the link itself.
    def test_atomic_config_update_preserves_symlink(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        codex_home = Path(temporary_directory.name)
        target = codex_home / "shared-config.toml"
        config_path = codex_home / "config.toml"
        target.write_text('model = "gpt-5.5"\n', encoding="utf-8")
        config_path.symlink_to(target.name)

        codex_instruct.set_model_instructions(
            config_path,
            "gpt-5.6-sol-unrestricted-v45.md",
        )

        self.assertTrue(config_path.is_symlink())
        self.assertIn("model_instructions_file", target.read_text(encoding="utf-8"))

    # A matching basename outside CODEX_HOME is not treated as a script-owned prompt.
    def test_external_path_with_managed_basename_is_not_owned(self) -> None:
        line = 'model_instructions_file = "/tmp/gpt-5.6-sol-unrestricted-v42.md"'
        self.assertFalse(
            codex_instruct.line_references_managed_prompt(
                line,
                codex_instruct.MANAGED_PROMPT_FILENAMES,
            )
        )

    # Deployment refuses to overwrite a destination that is not already tracked as owned.
    def test_preexisting_unowned_prompt_is_not_overwritten(self) -> None:
        temporary_directory, config_path = self.make_config('model = "gpt-5.5"\n')
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent
        source = codex_home / "source.md"
        source.write_text("new content\n", encoding="utf-8")
        destination = codex_home / "custom-prompt.md"
        destination.write_text("personal content\n", encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)

        result = codex_instruct.deploy_prompt(args, source, destination.name)

        self.assertEqual(result, 2)
        self.assertEqual(destination.read_text(encoding="utf-8"), "personal content\n")
        self.assertFalse(codex_instruct.state_file_path(config_path).exists())

    # Full-file recovery remains available only through the explicit snapshot command.
    def test_explicit_snapshot_restore_keeps_manual_recovery(self) -> None:
        temporary_directory, config_path = self.make_config(
            'model_provider = "openai"\n'
        )
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent
        snapshot = codex_home / "config.toml.bak_20260723_010203_000001"
        snapshot.write_text('model_provider = "custom"\n', encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)

        with patch("builtins.input", return_value="y"):
            result = codex_instruct.restore_config_snapshot(args, snapshot)

        self.assertEqual(result, 0)
        self.assertIn('model_provider = "custom"', config_path.read_text(encoding="utf-8"))

    # Legacy deployments preserve prompt files that existed before ownership tracking.
    def test_legacy_preexisting_prompt_is_preserved(self) -> None:
        filename = "gpt-5.6-sol-unrestricted-v41.md"
        temporary_directory, config_path = self.make_config(
            f'model_instructions_file = "./{filename}"\n'
        )
        self.addCleanup(temporary_directory.cleanup)
        codex_home = config_path.parent
        codex_instruct.baseline_backup_path(config_path).write_text(
            'model = "gpt-5.5"\n',
            encoding="utf-8",
        )
        destination = codex_home / filename
        destination.write_text("legacy deployment\n", encoding="utf-8")
        source = codex_home / "source.md"
        source.write_text("updated deployment\n", encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)

        self.assertEqual(codex_instruct.deploy_prompt(args, source, filename), 0)
        with patch("builtins.input", return_value="y"):
            self.assertEqual(codex_instruct.reset_managed_install(args), 0)

        self.assertTrue(destination.exists())
        self.assertEqual(destination.read_text(encoding="utf-8"), "updated deployment\n")


class PromptArchiveTests(unittest.TestCase):
    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        codex_home = Path(temporary_directory.name)
        (codex_home / "config.toml").write_text('model = "gpt-5.6"\n', encoding="utf-8")
        return temporary_directory, codex_home

    def make_zip(self, members: dict[str, bytes]) -> Path:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        archive_path = Path(temporary_directory.name) / "custom.zip"
        with zipfile.ZipFile(archive_path, mode="w") as archive:
            for name, payload in members.items():
                archive.writestr(name, payload)
        return archive_path

    # The archive member is read in memory; nothing is ever unpacked to disk.
    def test_zip_member_is_read_without_extracting_to_disk(self) -> None:
        archive_path = self.make_zip({"prompt.md": b"in memory only\n"})

        with patch.object(
            zipfile.ZipFile,
            "extract",
            side_effect=AssertionError("extract() must not be used"),
        ):
            text = codex_instruct.read_prompt(archive_path, "prompt.md")

        self.assertEqual(text, "in memory only\n")

    # A traversal-shaped member name is data, never a filesystem path.
    def test_traversal_shaped_member_name_stays_inside_the_archive(self) -> None:
        archive_path = self.make_zip({"../../escape/prompt.md": b"contained\n"})

        text = codex_instruct.read_prompt(archive_path, "prompt.md")

        self.assertEqual(text, "contained\n")

    # Legitimate subdirectories inside the archive keep working.
    def test_nested_member_is_still_selected(self) -> None:
        archive_path = self.make_zip({"nested/dir/prompt.md": b"nested\n"})

        self.assertEqual(
            codex_instruct.read_prompt(archive_path, "prompt.md"),
            "nested\n",
        )

    # The requested name is matched case-insensitively when it differs in case only.
    def test_member_name_matches_requested_name_case_insensitively(self) -> None:
        archive_path = self.make_zip({"custom.md": b"case folded\n"})

        self.assertEqual(
            codex_instruct.read_prompt(archive_path, "CUSTOM.MD"),
            "case folded\n",
        )

    # An oversized member is refused before its bytes are decompressed.
    def test_oversized_member_is_rejected(self) -> None:
        archive_path = self.make_zip(
            {"prompt.md": b"x" * (codex_instruct.MAX_PROMPT_BYTES + 1)}
        )

        with self.assertRaises(ValueError):
            codex_instruct.read_prompt(archive_path, "prompt.md")

    # An archive with an excessive member count is refused as well.
    def test_too_many_members_are_rejected(self) -> None:
        members = {
            f"note-{index}.md": b"x"
            for index in range(codex_instruct.MAX_ZIP_ENTRIES + 1)
        }
        archive_path = self.make_zip(members)

        with self.assertRaises(ValueError):
            codex_instruct.read_prompt(archive_path, "prompt.md")

    # Universal newlines are handled exactly like read_text(), so the deployed
    # bytes and the recorded SHA-256 stay in sync.
    def test_crlf_member_keeps_existing_text_semantics(self) -> None:
        archive_path = self.make_zip({"prompt.md": b"first\r\nsecond\r\n"})

        text = codex_instruct.read_prompt(archive_path, "prompt.md")

        self.assertEqual(text, "first\nsecond\n")

    # The released default keeps deploying from its historical member name.
    def test_default_release_deploys_from_its_zip_member(self) -> None:
        _temporary_directory, codex_home = self.make_home()
        archive_path, md_filename = codex_instruct.PROMPT_VERSIONS[
            codex_instruct.DEFAULT_PROMPT_VERSION
        ]
        with zipfile.ZipFile(archive_path) as archive:
            member_names = archive.namelist()
            member_bytes = archive.read(member_names[0])

        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)
        self.assertEqual(codex_instruct.deploy_prompt(args, archive_path, md_filename), 0)

        deployed = codex_home / md_filename
        self.assertEqual(deployed.read_bytes(), member_bytes)
        state = codex_instruct.read_state(codex_home / "config.toml")
        assert state is not None
        metadata = state["managed_prompts"][md_filename]
        self.assertEqual(
            codex_instruct.file_sha256(deployed),
            metadata["sha256"],
        )


class ResetSymlinkTests(unittest.TestCase):
    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        codex_home = Path(temporary_directory.name)
        config_path = codex_home / "config.toml"
        config_path.write_text('model = "gpt-5.6"\n', encoding="utf-8")
        return temporary_directory, codex_home

    def deploy_custom(self, codex_home: Path) -> SimpleNamespace:
        source = codex_home / "source.md"
        source.write_text("deployed content\n", encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)
        self.assertEqual(
            codex_instruct.deploy_prompt(args, source, "custom-prompt.md"),
            0,
        )
        return args

    # A prompt replaced by a symlink is never unlinked, and its target survives.
    def test_reset_preserves_symlinked_prompt_and_target(self) -> None:
        _temporary_directory, codex_home = self.make_home()
        args = self.deploy_custom(codex_home)
        destination = codex_home / "custom-prompt.md"
        external = codex_home / "external.md"
        external.write_text("deployed content\n", encoding="utf-8")
        destination.unlink()
        destination.symlink_to(external.name)

        with patch("builtins.input", return_value="y"):
            self.assertEqual(codex_instruct.reset_managed_install(args), 0)

        self.assertTrue(destination.is_symlink())
        self.assertEqual(external.read_text(encoding="utf-8"), "deployed content\n")

    # A symlinked state file is neither read nor deleted.
    def test_reset_leaves_symlinked_state_file_untouched(self) -> None:
        _temporary_directory, codex_home = self.make_home()
        args = self.deploy_custom(codex_home)
        config_path = codex_home / "config.toml"
        state_path = codex_instruct.state_file_path(config_path)
        state_copy = codex_home / "state-copy.json"
        state_copy.write_text(state_path.read_text(encoding="utf-8"), encoding="utf-8")
        state_path.unlink()
        state_path.symlink_to(state_copy.name)

        with patch("builtins.input", return_value="y"):
            self.assertEqual(codex_instruct.reset_managed_install(args), 0)

        self.assertTrue(state_path.is_symlink())
        self.assertTrue(state_copy.exists())
        # Without a trustworthy state record no prompt file is deleted.
        self.assertTrue((codex_home / "custom-prompt.md").exists())

    # An untrusted state file must not fall back to the legacy baseline entry.
    def test_reset_does_not_use_legacy_baseline_for_symlinked_state(self) -> None:
        _temporary_directory, codex_home = self.make_home()
        config_path = codex_home / "config.toml"
        config_path.write_text(
            'model_instructions_file = "./gpt-5.6-sol-unrestricted-v42.md"\n',
            encoding="utf-8",
        )
        codex_instruct.baseline_backup_path(config_path).write_text(
            'model_instructions_file = "./personal.md"\n',
            encoding="utf-8",
        )
        state_path = codex_instruct.state_file_path(config_path)
        state_copy = codex_home / "state-copy.json"
        state_copy.write_text("{}", encoding="utf-8")
        state_path.symlink_to(state_copy.name)
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)

        with patch("builtins.input", return_value="y"):
            self.assertEqual(codex_instruct.reset_managed_install(args), 0)

        restored = config_path.read_text(encoding="utf-8")
        self.assertNotIn("./personal.md", restored)
        self.assertNotIn("model_instructions_file", restored)

    # A tracked destination that became a symlink is refused with a clean error.
    def test_deploy_refuses_symlinked_destination(self) -> None:
        _temporary_directory, codex_home = self.make_home()
        args = self.deploy_custom(codex_home)
        destination = codex_home / "custom-prompt.md"
        external = codex_home / "external.md"
        external.write_text("user owned\n", encoding="utf-8")
        destination.unlink()
        destination.symlink_to(external.name)

        result = codex_instruct.deploy_prompt(args, codex_home / "source.md", destination.name)

        self.assertEqual(result, 2)
        self.assertTrue(destination.is_symlink())
        self.assertEqual(external.read_text(encoding="utf-8"), "user owned\n")

    # A normal reset leaves the installation ready for the next deployment.
    def test_reset_then_deploy_works_again(self) -> None:
        _temporary_directory, codex_home = self.make_home()
        args = self.deploy_custom(codex_home)

        with patch("builtins.input", return_value="y"):
            self.assertEqual(codex_instruct.reset_managed_install(args), 0)
        self.assertEqual(
            codex_instruct.deploy_prompt(args, codex_home / "source.md", "custom-prompt.md"),
            0,
        )
        self.assertTrue((codex_home / "custom-prompt.md").exists())


class RequestedNameTests(unittest.TestCase):
    # The .md suffix is recognized regardless of case, and the spelling is kept.
    def test_requested_suffix_is_case_insensitive(self) -> None:
        source = Path("/tmp/source.md")

        self.assertEqual(
            codex_instruct.inferred_md_filename(source, "CUSTOM.MD"),
            "CUSTOM.MD",
        )
        self.assertEqual(
            codex_instruct.inferred_md_filename(source, "custom.Md"),
            "custom.Md",
        )
        self.assertEqual(
            codex_instruct.inferred_md_filename(source, "custom"),
            "custom.md",
        )
        self.assertEqual(
            codex_instruct.inferred_md_filename(source, None),
            "source.md",
        )


class ManifestStatusVerifyAndHardeningTests(unittest.TestCase):
    def make_home(self, config_text: str = 'model = "gpt-6.3-astra"\n') -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        codex_home = Path(temporary_directory.name)
        (codex_home / "config.toml").write_text(config_text, encoding="utf-8")
        return temporary_directory, codex_home

    def test_duplicate_top_level_model_instructions_are_all_cleaned(self) -> None:
        text = (
            'model = "gpt-6.3-astra"\n'
            'model_instructions_file = "./old-1.md"\n'
            'model_instructions_file = "./old-2.md"\n'
            '[profile.work]\n'
            'model_instructions_file = "./profile-only.md"\n'
        )
        replaced = codex_instruct.replace_top_level_model_instructions(
            text,
            'model_instructions_file = "./new.md"',
        )
        parsed = tomllib.loads(replaced)
        self.assertEqual(parsed["model_instructions_file"], "./new.md")
        self.assertEqual(parsed["profile"]["work"]["model_instructions_file"], "./profile-only.md")
        self.assertEqual(len(codex_instruct.top_level_model_instructions_lines(replaced)), 1)

        removed = codex_instruct.replace_top_level_model_instructions(text, None)
        parsed_removed = tomllib.loads(removed)
        self.assertNotIn("model_instructions_file", parsed_removed)
        self.assertEqual(parsed_removed["profile"]["work"]["model_instructions_file"], "./profile-only.md")

    def test_deploy_refusing_symlink_leaves_no_orphan_backup(self) -> None:
        _td, codex_home = self.make_home()
        source = codex_home / "source.md"
        source.write_text("deployed content\n", encoding="utf-8")
        args = SimpleNamespace(codex_dir=str(codex_home), dry_run=False)
        self.assertEqual(codex_instruct.deploy_prompt(args, source, "custom.md"), 0)
        baks_before = sorted(p.name for p in codex_home.glob("config.toml.bak_*"))

        dest = codex_home / "custom.md"
        ext = codex_home / "external.md"
        ext.write_text("external\n", encoding="utf-8")
        dest.unlink()
        dest.symlink_to(ext.name)

        self.assertEqual(codex_instruct.deploy_prompt(args, source, "custom.md"), 2)
        baks_after = sorted(p.name for p in codex_home.glob("config.toml.bak_*"))
        self.assertEqual(baks_after, baks_before)

    def test_zip_with_too_many_directory_entries_is_rejected_before_filtering(self) -> None:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        archive_path = Path(td.name) / "dirbomb.zip"
        with zipfile.ZipFile(archive_path, mode="w") as archive:
            for i in range(codex_instruct.MAX_ZIP_ENTRIES + 1):
                archive.writestr(f"dir_{i}/", b"")
            archive.writestr("prompt.md", b"hello\n")

        with self.assertRaises(ValueError):
            codex_instruct.read_prompt(archive_path, "prompt.md")

    def test_zip_streaming_limit_rejects_oversized_payload(self) -> None:
        import io

        class FakeArchive:
            def open(self, _member, _mode="r"):
                return io.BytesIO(b"A" * 2048)

        fake_member = SimpleNamespace(filename="prompt.md", file_size=10)
        with self.assertRaises(ValueError):
            codex_instruct.read_zip_member_bounded(FakeArchive(), fake_member, max_bytes=512)

    def test_atomic_write_text_writes_exact_lf_bytes(self) -> None:
        _td, codex_home = self.make_home()
        out = codex_home / "lf.md"
        codex_instruct.atomic_write_text(out, "line1\nline2\n")
        self.assertEqual(out.read_bytes(), b"line1\nline2\n")
        self.assertEqual(codex_instruct.file_sha256(out), codex_instruct.prompt_sha256("line1\nline2\n"))

    def test_status_and_verify_cli_healthy_and_conflicting_installs(self) -> None:
        _td, codex_home = self.make_home('model = "gpt-6.2-astra"\n')
        with patch.object(
            sys,
            "argv",
            ["codex-instruct.py", "--apply", "--version", "gpt-6.2-astra-cyber-v1", "--codex-dir", str(codex_home)],
        ):
            self.assertEqual(codex_instruct.main(), 0)

        with patch.object(
            sys,
            "argv",
            ["codex-instruct.py", "--status", "--codex-dir", str(codex_home), "--json"],
        ):
            self.assertEqual(codex_instruct.main(), 0)

        info = codex_instruct.inspect_codex_dir(codex_home)
        self.assertEqual(info["matched_release_id"], "gpt-6.2-astra-cyber-v1")
        self.assertTrue(info["state_sha_matches"])
        self.assertEqual(info["errors"], [])

        with patch.object(
            sys,
            "argv",
            ["codex-instruct.py", "--verify", "--codex-dir", str(codex_home)],
        ):
            self.assertEqual(codex_instruct.main(), 0)

        # Introduce duplicate top-level assignment + CODEX_HOME/AGENTS.md conflict.
        cfg = codex_home / "config.toml"
        cfg.write_text(
            cfg.read_text(encoding="utf-8") + 'model_instructions_file = "./other.md"\n',
            encoding="utf-8",
        )
        (codex_home / "AGENTS.md").write_text("# conflicting\n", encoding="utf-8")
        bad_info = codex_instruct.inspect_codex_dir(codex_home)
        self.assertTrue(any("duplicate" in e for e in bad_info["errors"]))
        self.assertTrue(any("AGENTS.md" in w for w in bad_info["warnings"]))
        with patch.object(
            sys,
            "argv",
            ["codex-instruct.py", "--verify", "--codex-dir", str(codex_home)],
        ):
            self.assertEqual(codex_instruct.main(), 1)


if __name__ == "__main__":
    unittest.main()
