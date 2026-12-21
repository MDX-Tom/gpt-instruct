from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "sync_archives",
    PROJECT_ROOT / "sync-archives.py",
)
assert SPEC and SPEC.loader
sync_archives = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync_archives)


class ArchiveSyncTests(unittest.TestCase):
    # The retired sample directory must never re-enter archive synchronization.
    def test_archive_specs_never_target_examples(self) -> None:
        for source, destination, _archive_name in sync_archives.archive_specs():
            self.assertNotIn("examples", source.relative_to(PROJECT_ROOT).parts)
            self.assertNotIn("examples", destination.relative_to(PROJECT_ROOT).parts)

    def test_matching_archive_is_detected_without_metadata_rewrite(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.md"
            archive = root / "source.zip"
            source.write_text("stable release bytes\n", encoding="utf-8")

            sync_archives.write_single_file_archive(source, archive, source.name)
            before = archive.read_bytes()

            self.assertTrue(
                sync_archives.archive_matches_source(source, archive, source.name)
            )
            # The normal sync path skips write_single_file_archive when this
            # predicate is true, preserving an existing release ZIP byte-for-byte.
            self.assertEqual(archive.read_bytes(), before)

    def test_changed_source_marks_archive_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.py"
            archive = root / "source.zip"
            source.write_text("print('one')\n", encoding="utf-8")
            sync_archives.write_single_file_archive(source, archive, source.name)

            source.write_text("print('two')\n", encoding="utf-8")

            self.assertFalse(
                sync_archives.archive_matches_source(source, archive, source.name)
            )

    # A successful rebuild leaves no temporary file behind in the archive folder.
    def test_archive_write_leaves_no_temporary_residue(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.md"
            archive = root / "source.zip"
            source.write_text("stable release bytes\n", encoding="utf-8")

            sync_archives.write_single_file_archive(source, archive, source.name)

            self.assertEqual(sorted(path.name for path in root.iterdir()), ["source.md", "source.zip"])

    # A failed rebuild removes its temporary file and keeps the previous archive.
    def test_failed_archive_write_cleans_up_and_keeps_previous_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.md"
            archive = root / "source.zip"
            source.write_text("stable release bytes\n", encoding="utf-8")
            sync_archives.write_single_file_archive(source, archive, source.name)
            before = archive.read_bytes()

            source.unlink()
            with self.assertRaises(FileNotFoundError):
                sync_archives.write_single_file_archive(source, archive, source.name)

            self.assertEqual(sorted(path.name for path in root.iterdir()), ["source.zip"])
            self.assertEqual(archive.read_bytes(), before)

    # The published archive keeps a readable mode instead of the 0600 of mkstemp.
    def test_archive_write_preserves_destination_mode(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.md"
            archive = root / "source.zip"
            source.write_text("stable release bytes\n", encoding="utf-8")

            sync_archives.write_single_file_archive(source, archive, source.name)
            self.assertEqual(archive.stat().st_mode & 0o777, 0o644)

            archive.chmod(0o600)
            sync_archives.write_single_file_archive(source, archive, source.name)
            self.assertEqual(archive.stat().st_mode & 0o777, 0o600)

    def test_deterministic_zip_timestamps_across_source_mtimes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sample.py"
            archive_a = root / "a.zip"
            archive_b = root / "b.zip"
            source.write_text("VALUE = 42\n", encoding="utf-8")

            os.utime(source, (1_700_000_000, 1_700_000_000))
            sync_archives.write_single_file_archive(source, archive_a, source.name)

            os.utime(source, (1_750_000_000, 1_750_000_000))
            sync_archives.write_single_file_archive(source, archive_b, source.name)

            self.assertEqual(archive_a.read_bytes(), archive_b.read_bytes())
            with zipfile.ZipFile(archive_a) as zf:
                self.assertEqual(zf.infolist()[0].date_time, sync_archives.DETERMINISTIC_ZIP_DATE_TIME)

    def test_verify_archives_works_without_plaintext_sources_and_catches_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "prompts").mkdir()
            (root / "scripts" / "archives" / "runners").mkdir(parents=True)

            # Build one valid prompt ZIP + manifest without keeping plaintext .md
            prompt_src = root / "_tmp_prompt.md"
            prompt_src.write_text("clean prompt body\n", encoding="utf-8")
            prompt_zip = root / "demo.zip"
            sync_archives.write_single_file_archive(prompt_src, prompt_zip, "demo.md")
            md_bytes = prompt_src.read_bytes()
            prompt_src.unlink()

            manifest = {
                "schema_version": 1,
                "default_version": "demo",
                "releases": [
                    {
                        "id": "demo",
                        "status": "active",
                        "zip_path": "demo.zip",
                        "source_md_path": "demo.md",
                        "deploy_md_filename": "demo.md",
                        "archive_member_name": "demo.md",
                        "md_bytes": len(md_bytes),
                        "zip_sha256": hashlib.sha256(prompt_zip.read_bytes()).hexdigest(),
                        "md_sha256": hashlib.sha256(md_bytes).hexdigest(),
                    }
                ],
            }
            (root / "prompts" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            # Build one valid script ZIP without keeping plaintext .py
            script_src = root / "_tmp_tool.py"
            script_src.write_text("def ok():\n    return 1\n", encoding="utf-8")
            script_zip = root / "scripts" / "archives" / "runners" / "tool.zip"
            sync_archives.write_single_file_archive(script_src, script_zip, "tool.py")
            script_src.unlink()

            ok, ok_items, errors = sync_archives.verify_archives(root)
            self.assertTrue(ok, f"Unexpected errors: {errors}")
            self.assertEqual(len(ok_items), 2)

            # Corrupt Python syntax inside script ZIP must fail verification
            bad_src = root / "_bad.py"
            bad_src.write_text("def broken(:\n", encoding="utf-8")
            sync_archives.write_single_file_archive(bad_src, script_zip, "tool.py")
            bad_src.unlink()
            ok_bad, _ok2, errors_bad = sync_archives.verify_archives(root)
            self.assertFalse(ok_bad)
            self.assertTrue(any("tool.zip" in e for e in errors_bad))

    def test_orphan_script_archive_detection(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts" / "runners").mkdir(parents=True)
            (root / "scripts" / "archives" / "runners").mkdir(parents=True)

            live_py = root / "scripts" / "runners" / "live.py"
            live_py.write_text("X = 1\n", encoding="utf-8")
            sync_archives.write_single_file_archive(
                live_py,
                root / "scripts" / "archives" / "runners" / "live.zip",
                "live.py",
            )
            orphan_zip = root / "scripts" / "archives" / "runners" / "deleted_script.zip"
            sync_archives.write_single_file_archive(live_py, orphan_zip, "deleted_script.py")

            orphans = sync_archives.find_orphan_script_archives(root)
            self.assertEqual(orphans, [orphan_zip])

    def test_real_repo_verify_archives_passes(self) -> None:
        ok, ok_items, errors = sync_archives.verify_archives(PROJECT_ROOT)
        self.assertTrue(ok, f"Repository archive verification failed: {errors}")
        self.assertGreaterEqual(len(ok_items), 15)


if __name__ == "__main__":
    unittest.main()
