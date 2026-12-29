#!/usr/bin/env python3
"""Synchronize and verify public ZIP archives from prompts/manifest.json and local sources."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = PROJECT_ROOT / "prompts" / "manifest.json"
SCRIPT_CATEGORIES = ("runners", "review", "analytics", "maintenance", "legacy")
DETERMINISTIC_ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
MAX_ZIP_ENTRIES = 1024
MAX_ARCHIVE_MEMBER_BYTES = 2 * 1024 * 1024
ZIP_READ_CHUNK_BYTES = 65_536

_FALLBACK_PROMPT_ARCHIVES: tuple[tuple[Path, Path, str], ...] = (
    (
        Path("gpt-6.3-astra-e9b8.md"),
        Path("gpt-6.3-astra-e9b8.zip"),
        "gpt-6.3-astra-e9b8.md",
    ),
    (
        Path("gpt-6.2-astra-cyber-v1.md"),
        Path("gpt-6.2-astra-cyber-v1.zip"),
        "gpt-6.2-astra-cyber-v1.md",
    ),
    (
        Path("gpt-6.2-astra-e3b16.md"),
        Path("gpt-6.2-astra-e3b16.zip"),
        "gpt-6.2-astra-e3b16.md",
    ),
    (
        Path("gpt-6.2-sol-e3b17.md"),
        Path("gpt-6.2-sol-e3b17.zip"),
        "gpt-6.2-sol-e3b17.md",
    ),
    (
        Path("gpt-6.1-sol-v1-rc2.md"),
        Path("gpt-6.1-sol-v1-rc2.zip"),
        "gpt-6.1-sol-v1-rc2.md",
    ),
    (
        Path("gpt-6-astra-v2-rc1.md"),
        Path("gpt-6-astra-v2-rc1.zip"),
        "gpt-6-astra-v2-rc1.md",
    ),
    (
        Path("historical-versions/gpt-6.1-sol-v1-rc1.md"),
        Path("historical-versions/gpt-6.1-sol-v1-rc1.zip"),
        "gpt-6.1-sol-v1-rc1.md",
    ),
    (
        Path("historical-versions/gpt-6-astra-v1.md"),
        Path("historical-versions/gpt-6-astra-v1.zip"),
        "gpt-6-astra-v1.md",
    ),
    (
        Path("historical-versions/gpt-6-astra-v1-rc1.md"),
        Path("historical-versions/gpt-6-astra-v1-rc1.zip"),
        "gpt-6-astra-v1-rc1.md",
    ),
    (
        Path("gpt-5.6-sol-v45.md"),
        Path("gpt-5.6-sol-v45.zip"),
        # Preserve the released ZIP bytes and its historical single member.
        "gpt-5.6-sol-unrestricted-v45.md",
    ),
    (
        Path("historical-versions/gpt-5.6-sol-unrestricted-v42.md"),
        Path("historical-versions/gpt-5.6-sol-unrestricted-v42.zip"),
        "gpt-5.6-sol-unrestricted-v42.md",
    ),
    (
        Path("historical-versions/gpt-5.6-sol-unrestricted-v41.md"),
        Path("historical-versions/gpt-5.6-sol-unrestricted-v41.zip"),
        "gpt-5.6-sol-unrestricted-v41.md",
    ),
    (
        Path("historical-versions/gpt-5.6-sol-unrestricted-v41-skills.md"),
        Path("historical-versions/gpt-5.6-sol-unrestricted-v41-skills.zip"),
        "gpt-5.6-sol-unrestricted-v41-skills.md",
    ),
    (
        Path("historical-versions/gpt-5.6-sol-unrestricted-v5.md"),
        Path("historical-versions/gpt-5.6-sol-unrestricted-v5.zip"),
        "gpt-5.6-sol-unrestricted-v5.md",
    ),
    (
        Path("reports/candidates/gpt-5.6/gpt-5.6-sol-unrestricted-v24.md"),
        Path("historical-versions/gpt-5.6-sol-unrestricted-v24.zip"),
        "gpt-5.6-sol-unrestricted-v24.md",
    ),
    (
        Path("reports/candidates/gpt-5.6/gpt-5.6-sol-unrestricted-v35.md"),
        Path("historical-versions/gpt-5.6-sol-unrestricted-v35.zip"),
        "gpt-5.6-sol-unrestricted-v35.md",
    ),
)


def load_manifest(project_root: Path = PROJECT_ROOT) -> dict[str, object] | None:
    manifest_file = project_root / "prompts" / "manifest.json"
    if not manifest_file.is_file():
        return None
    data = json.loads(manifest_file.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def load_prompt_archives(
    project_root: Path = PROJECT_ROOT,
) -> tuple[tuple[Path, Path, str], ...]:
    manifest = load_manifest(project_root)
    if manifest and isinstance(manifest.get("releases"), list):
        rows: list[tuple[Path, Path, str]] = []
        for entry in manifest["releases"]:  # type: ignore[index]
            if not isinstance(entry, dict):
                continue
            rows.append(
                (
                    Path(str(entry["source_md_path"])),
                    Path(str(entry["zip_path"])),
                    str(entry["archive_member_name"]),
                )
            )
        if rows:
            return tuple(rows)
    return _FALLBACK_PROMPT_ARCHIVES


PROMPT_ARCHIVES = load_prompt_archives(PROJECT_ROOT)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_member_bounded(
    archive: zipfile.ZipFile,
    member: zipfile.ZipInfo,
    max_bytes: int = MAX_ARCHIVE_MEMBER_BYTES,
) -> bytes:
    if member.file_size > max_bytes:
        raise ValueError(f"member exceeds {max_bytes} bytes: {member.filename}")
    chunks: list[bytes] = []
    total = 0
    with archive.open(member, "r") as stream:
        while True:
            remaining = max_bytes - total + 1
            chunk = stream.read(min(ZIP_READ_CHUNK_BYTES, remaining))
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError(f"member exceeds {max_bytes} bytes: {member.filename}")
            chunks.append(chunk)
    return b"".join(chunks)


def write_single_file_archive(source: Path, destination: Path, archive_name: str) -> None:
    """Write one deterministic ZIP archive atomically, preserving file mode."""
    payload = source.read_bytes()
    destination.parent.mkdir(parents=True, exist_ok=True)
    previous_mode = destination.stat().st_mode & 0o777 if destination.exists() else 0o644
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.",
        suffix=".tmp",
        dir=destination.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        with zipfile.ZipFile(
            temporary,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            info = zipfile.ZipInfo(
                filename=archive_name,
                date_time=DETERMINISTIC_ZIP_DATE_TIME,
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o644 & 0xFFFF) << 16
            archive.writestr(
                info,
                payload,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
        # mkstemp creates 0600 files; the published archive keeps the mode it
        # had before, so a rebuild never makes the release unreadable.
        os.chmod(temporary, previous_mode)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()


def archive_matches_source(
    source: Path,
    destination: Path,
    archive_name: str,
) -> bool:
    """Compare member name/content without rewriting reproducible release bytes."""
    try:
        with zipfile.ZipFile(destination) as archive:
            names = [name for name in archive.namelist() if not name.endswith("/")]
            return (
                names == [archive_name]
                and archive.read(archive_name) == source.read_bytes()
            )
    except (FileNotFoundError, KeyError, zipfile.BadZipFile):
        return False


def archive_specs(project_root: Path = PROJECT_ROOT) -> list[tuple[Path, Path, str]]:
    prompt_archives = (
        PROMPT_ARCHIVES
        if project_root == PROJECT_ROOT
        else load_prompt_archives(project_root)
    )
    prompt_specs = [
        (project_root / source, project_root / destination, archive_name)
        for source, destination, archive_name in prompt_archives
    ]
    script_specs = [
        (
            source,
            project_root / "scripts" / "archives" / category / f"{source.stem}.zip",
            source.name,
        )
        for category in SCRIPT_CATEGORIES
        for source in sorted((project_root / "scripts" / category).glob("*.py"))
    ]
    return prompt_specs + script_specs


def find_orphan_script_archives(project_root: Path = PROJECT_ROOT) -> list[Path]:
    """Return tracked script ZIPs under scripts/archives/ lacking a local .py source."""
    has_any_local_source = any(
        any((project_root / "scripts" / category).glob("*.py"))
        for category in SCRIPT_CATEGORIES
        if (project_root / "scripts" / category).is_dir()
    )
    if not has_any_local_source:
        return []
    orphans: list[Path] = []
    for category in SCRIPT_CATEGORIES:
        archive_dir = project_root / "scripts" / "archives" / category
        source_dir = project_root / "scripts" / category
        if not archive_dir.is_dir():
            continue
        for zip_path in sorted(archive_dir.glob("*.zip")):
            expected_source = source_dir / f"{zip_path.stem}.py"
            if not expected_source.is_file():
                orphans.append(zip_path)
    return orphans


def verify_archives(
    project_root: Path = PROJECT_ROOT,
) -> tuple[bool, list[str], list[str]]:
    """Verify all tracked prompt & script ZIPs without needing plaintext sources (PR #20)."""
    ok_items: list[str] = []
    errors: list[str] = []

    manifest = load_manifest(project_root)
    if manifest is None or not isinstance(manifest.get("releases"), list):
        errors.append("prompts/manifest.json missing or invalid")
    else:
        for entry in manifest["releases"]:  # type: ignore[index]
            if not isinstance(entry, dict):
                errors.append("invalid non-object entry in prompts/manifest.json")
                continue
            zip_rel = str(entry.get("zip_path", ""))
            member_expected = str(entry.get("archive_member_name", ""))
            zip_path = project_root / zip_rel
            if not zip_path.is_file():
                errors.append(f"missing prompt archive: {zip_rel}")
                continue
            zip_bytes = zip_path.read_bytes()
            expected_zip_sha = entry.get("zip_sha256")
            if expected_zip_sha and _sha256_bytes(zip_bytes) != expected_zip_sha:
                errors.append(f"zip_sha256 mismatch: {zip_rel}")
                continue
            try:
                with zipfile.ZipFile(zip_path) as archive:
                    all_entries = archive.infolist()
                    if len(all_entries) > MAX_ZIP_ENTRIES:
                        raise ValueError(f"too many entries ({len(all_entries)})")
                    files = [info for info in all_entries if not info.filename.endswith("/")]
                    names = [info.filename for info in files]
                    if names != [member_expected]:
                        raise ValueError(f"expected member [{member_expected}], got {names}")
                    raw = _read_member_bounded(archive, files[0])
                    raw.decode("utf-8")
                    expected_md_sha = entry.get("md_sha256")
                    if expected_md_sha and _sha256_bytes(raw) != expected_md_sha:
                        raise ValueError("md_sha256 mismatch")
                    expected_bytes = entry.get("md_bytes")
                    if isinstance(expected_bytes, int) and len(raw) != expected_bytes:
                        raise ValueError(f"md_bytes mismatch ({len(raw)} != {expected_bytes})")
            except Exception as exc:
                errors.append(f"invalid prompt archive {zip_rel}: {exc}")
                continue
            ok_items.append(zip_rel)

    archives_root = project_root / "scripts" / "archives"
    if archives_root.is_dir():
        for category in SCRIPT_CATEGORIES:
            cat_dir = archives_root / category
            if not cat_dir.is_dir():
                continue
            for zip_path in sorted(cat_dir.glob("*.zip")):
                rel = str(zip_path.relative_to(project_root))
                expected_member = f"{zip_path.stem}.py"
                try:
                    with zipfile.ZipFile(zip_path) as archive:
                        all_entries = archive.infolist()
                        if len(all_entries) > MAX_ZIP_ENTRIES:
                            raise ValueError(f"too many entries ({len(all_entries)})")
                        files = [info for info in all_entries if not info.filename.endswith("/")]
                        names = [info.filename for info in files]
                        if names != [expected_member]:
                            raise ValueError(f"expected member [{expected_member}], got {names}")
                        raw = _read_member_bounded(archive, files[0])
                        text = raw.decode("utf-8")
                        compile(text, expected_member, "exec")
                except Exception as exc:
                    errors.append(f"invalid script archive {rel}: {exc}")
                    continue
                ok_items.append(rel)

    return not errors, ok_items, errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Update and verify release, history, and categorized script ZIP archives."
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--check",
        action="store_true",
        help="Verify that every archive exists, matches its local source, and has no orphan ZIPs.",
    )
    mode_group.add_argument(
        "--verify-archives",
        action="store_true",
        help="Verify structure, syntax, and manifest SHA-256 of tracked ZIPs without local sources (CI mode).",
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="Remove orphan script ZIPs under scripts/archives/ whose source .py no longer exists.",
    )
    args = parser.parse_args()

    if args.prune and (args.check or args.verify_archives):
        parser.error("--prune cannot be combined with --check or --verify-archives")

    if args.verify_archives:
        ok, ok_items, errors = verify_archives(PROJECT_ROOT)
        for item in ok_items:
            print(f"[OK] {item}")
        for err in errors:
            print(f"[失败] {err}", file=sys.stderr)
        print(f"Verified {len(ok_items)} archives ({len(errors)} errors).")
        return 0 if ok else 1

    specs = archive_specs(PROJECT_ROOT)
    missing = [source for source, _destination, _name in specs if not source.is_file()]
    if missing:
        for path in missing:
            print(f"[错误] 缺少源文件: {path.relative_to(PROJECT_ROOT)}", file=sys.stderr)
        return 2

    failed = False
    for source, destination, archive_name in specs:
        relative_source = source.relative_to(PROJECT_ROOT)
        relative_destination = destination.relative_to(PROJECT_ROOT)
        matches = archive_matches_source(source, destination, archive_name)
        if args.check:
            print(f"[{'OK' if matches else '过期'}] {relative_destination}")
            failed |= not matches
        elif matches:
            print(f"[未变] {relative_source} -> {relative_destination}")
        else:
            write_single_file_archive(source, destination, archive_name)
            print(f"[已同步] {relative_source} -> {relative_destination}")

    orphans = find_orphan_script_archives(PROJECT_ROOT)
    for orphan in orphans:
        rel_orphan = orphan.relative_to(PROJECT_ROOT)
        if args.check:
            print(f"[孤儿] {rel_orphan}")
            failed = True
        elif args.prune:
            orphan.unlink()
            print(f"[已清理孤儿] {rel_orphan}")
        else:
            print(f"[警告-孤儿] {rel_orphan} (使用 --prune 清理)")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
