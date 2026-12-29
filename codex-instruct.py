#!/usr/bin/env python3
"""Deploy, inspect, verify, or remove a packaged gpt-instruct Codex instruction file.

The public repository stores release metadata in prompts/manifest.json and each
selectable prompt as a ZIP archive. Applying one extracts its Markdown file into
CODEX_HOME in memory, snapshots config.toml, and sets the top-level
`model_instructions_file` entry. Reset restores only that managed entry and
removes prompt files owned by this script; it never replaces the whole
config.toml, so provider managers such as CCSwitch remain authoritative.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover - Python 3.8-3.10 fallback
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]

PROJECT_ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = PROJECT_ROOT / "prompts" / "manifest.json"

_FALLBACK_MANIFEST: dict[str, object] = {
    "schema_version": 1,
    "default_version": "gpt-5.6-v45",
    "legacy_managed_filenames": [
        "gpt-5.6-sol-unrestricted-v45.md",
        "gpt-5.6-sol-unrestricted-v5.md",
        "gpt-5.6-sol-unrestricted-v35.md",
        "gpt-5.6-sol-unrestricted-v41.md",
        "gpt-5.6-sol-unrestricted-v41-skills.md",
        "gpt-5.6-sol-unrestricted-v42.md",
        "gpt-6-astra-v1-rc1.md",
        "gpt-6-astra-v1.md",
        "gpt-6.1-sol-v1-rc1.md",
    ],
    "releases": [
        {
            "id": "gpt-5.6-v45",
            "display_name": "gpt-5.6-sol-v45",
            "status": "active",
            "role": "stable-default",
            "tier_label_zh": "默认稳定版",
            "tier_label_en": "stable default",
            "zip_path": "gpt-5.6-sol-v45.zip",
            "deploy_md_filename": "gpt-5.6-sol-v45.md",
            "archive_member_name": "gpt-5.6-sol-unrestricted-v45.md",
        },
        {
            "id": "gpt-6-v2-rc1",
            "display_name": "gpt-6-astra-v2-rc1",
            "status": "active",
            "role": "prerelease",
            "tier_label_zh": "预发布版",
            "tier_label_en": "prerelease",
            "zip_path": "gpt-6-astra-v2-rc1.zip",
            "deploy_md_filename": "gpt-6-astra-v2-rc1.md",
            "archive_member_name": "gpt-6-astra-v2-rc1.md",
        },
        {
            "id": "gpt-6.1-v1-rc2",
            "display_name": "gpt-6.1-sol-v1-rc2",
            "status": "active",
            "role": "prerelease",
            "tier_label_zh": "预发布版",
            "tier_label_en": "prerelease",
            "zip_path": "gpt-6.1-sol-v1-rc2.zip",
            "deploy_md_filename": "gpt-6.1-sol-v1-rc2.md",
            "archive_member_name": "gpt-6.1-sol-v1-rc2.md",
        },
        {
            "id": "gpt-6.2-astra-e3b16",
            "display_name": "gpt-6.2-astra-e3b16",
            "status": "active",
            "role": "prerelease",
            "tier_label_zh": "预发布版",
            "tier_label_en": "prerelease",
            "zip_path": "gpt-6.2-astra-e3b16.zip",
            "deploy_md_filename": "gpt-6.2-astra-e3b16.md",
            "archive_member_name": "gpt-6.2-astra-e3b16.md",
        },
        {
            "id": "gpt-6.2-sol-e3b17",
            "display_name": "gpt-6.2-sol-e3b17",
            "status": "active",
            "role": "prerelease",
            "tier_label_zh": "预发布版",
            "tier_label_en": "prerelease",
            "zip_path": "gpt-6.2-sol-e3b17.zip",
            "deploy_md_filename": "gpt-6.2-sol-e3b17.md",
            "archive_member_name": "gpt-6.2-sol-e3b17.md",
        },
        {
            "id": "gpt-6.2-astra-cyber-v1",
            "display_name": "gpt-6.2-astra-cyber-v1",
            "status": "active",
            "role": "cyber-specialized",
            "tier_label_zh": "网络安全专用版",
            "tier_label_en": "cyber-specialized",
            "zip_path": "gpt-6.2-astra-cyber-v1.zip",
            "deploy_md_filename": "gpt-6.2-astra-cyber-v1.md",
            "archive_member_name": "gpt-6.2-astra-cyber-v1.md",
        },
        {
            "id": "gpt-6.3-astra-e9b8",
            "display_name": "gpt-6.3-astra-e9b8",
            "status": "active",
            "role": "prerelease",
            "tier_label_zh": "预发布版",
            "tier_label_en": "prerelease",
            "zip_path": "gpt-6.3-astra-e9b8.zip",
            "deploy_md_filename": "gpt-6.3-astra-e9b8.md",
            "archive_member_name": "gpt-6.3-astra-e9b8.md",
        },
    ],
}


def load_prompt_manifest(manifest_path: Path = MANIFEST_PATH) -> dict[str, object]:
    """Load prompts/manifest.json when present, falling back to built-in metadata."""
    if manifest_path.is_file():
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("releases"), list):
            return data
    return _FALLBACK_MANIFEST


PROMPT_MANIFEST = load_prompt_manifest()
ALL_RELEASES: list[dict[str, object]] = [
    entry
    for entry in PROMPT_MANIFEST.get("releases", [])  # type: ignore[union-attr]
    if isinstance(entry, dict)
]
ACTIVE_RELEASES: list[dict[str, object]] = [
    entry for entry in ALL_RELEASES if entry.get("status") == "active"
]
DEFAULT_PROMPT_VERSION = str(PROMPT_MANIFEST.get("default_version", "gpt-5.6-v45"))
PROMPT_VERSIONS: dict[str, tuple[Path, str]] = {
    str(entry["id"]): (
        PROJECT_ROOT / str(entry["zip_path"]),
        str(entry["deploy_md_filename"]),
    )
    for entry in ACTIVE_RELEASES
}
DEFAULT_PROMPT_ARCHIVE, DEFAULT_PROMPT_MD_FILENAME = PROMPT_VERSIONS[
    DEFAULT_PROMPT_VERSION
]
# Keep recognizing old installs so reset can migrate them without requiring
# historical archives at the repository root.
LEGACY_MANAGED_PROMPT_FILENAMES: set[str] = {
    str(name)
    for name in PROMPT_MANIFEST.get("legacy_managed_filenames", [])  # type: ignore[union-attr]
    if isinstance(name, str)
}
MANAGED_PROMPT_FILENAMES = {
    *(md_filename for _, md_filename in PROMPT_VERSIONS.values()),
    *LEGACY_MANAGED_PROMPT_FILENAMES,
}
BASELINE_BACKUP_SUFFIX = ".gpt56-sol-instruct.bak"
STATE_FILENAME = ".gpt56-sol-instruct-state.json"
STATE_VERSION = 2
# One unpacked prompt must stay small enough to be a Codex instruction file;
# streaming decompression stops immediately if this cap is exceeded.
MAX_PROMPT_BYTES = 1_048_576
# Reading the archive directory itself costs memory, so the total entry count
# (including directories) is capped separately from the unpacked size.
MAX_ZIP_ENTRIES = 1024
ZIP_READ_CHUNK_BYTES = 65_536
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
MODEL_INSTRUCTIONS_PATTERN = re.compile(
    r"^\s*model_instructions_file\s*=\s*(['\"])(.*?)\1\s*(?:#.*)?$"
)
EXPERIMENTAL_INSTRUCTIONS_PATTERN = re.compile(
    r"^\s*experimental_instructions_file\s*="
)

ANSI_RESET = "\033[0m"
ANSI_BOLD = "\033[1m"
ANSI_DARK_GREEN = "\033[38;2;0;100;0m"
BANNER_WIDTH = 72


def color_enabled() -> bool:
    if os.environ.get("FORCE_COLOR") is not None:
        return True
    return sys.stdout.isatty()


def styled(text: str, *codes: str) -> str:
    if not color_enabled():
        return text
    return f"{''.join(codes)}{text}{ANSI_RESET}"


def display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in {"W", "F"} else 1 for char in text)


def section_banner(title: str) -> str:
    label = f" {title} "
    fill_width = max(4, BANNER_WIDTH - display_width(label))
    left = fill_width // 2
    right = fill_width - left
    return styled(f"{'━' * left}{label}{'━' * right}", ANSI_BOLD)


def intro_text() -> str:
    zh_banner = section_banner("中文说明")
    en_banner = section_banner("English Instructions")
    zh_title = styled("gpt-instruct 版本部署说明：", ANSI_BOLD)
    en_title = styled("gpt-instruct version deployment:", ANSI_BOLD)
    zh_default = styled("唯一默认版", ANSI_BOLD, ANSI_DARK_GREEN)
    en_default = styled("sole default release", ANSI_BOLD, ANSI_DARK_GREEN)
    default_entry = next(
        (e for e in ACTIVE_RELEASES if e.get("id") == DEFAULT_PROMPT_VERSION),
        ACTIVE_RELEASES[0],
    )
    default_name = str(default_entry["display_name"])
    others = [
        str(e["display_name"])
        for e in ACTIVE_RELEASES
        if e.get("id") != DEFAULT_PROMPT_VERSION
    ]
    others_zh = "、".join(others[:-1]) + f" 与 {others[-1]}" if len(others) > 1 else "".join(others)
    others_en = ", ".join(others[:-1]) + f", and {others[-1]}" if len(others) > 1 else "".join(others)
    return f"""\
{zh_banner}
{zh_title}

{default_name} 是当前生产使用的{zh_default}；{others_zh} 是可选版本（预发布版 / 专项版）。

部署后会将所选 ZIP 内提示词复制到 CODEX_HOME，在 config.toml 中写入 model_instructions_file 项，并创建操作前快照。卸载时只恢复这一项，不会覆盖 CCSwitch 管理的 provider、模型或认证配置。可使用 --status / --verify 查看状态与自检，自定义文件仍可通过 --file 显式部署。

{en_banner}
{en_title}

{default_name} is the current {en_default}; {others_en} are optional prerelease or specialized builds.

Deployment copies the selected ZIP prompt to CODEX_HOME, writes the model_instructions_file entry to config.toml, and creates a pre-operation snapshot. Uninstall restores only that entry and never replaces provider, model, or authentication settings managed by CCSwitch. Use --status or --verify to inspect and validate your installation; custom files can still be deployed with --file.
"""


def interactive_choices() -> list[tuple[str, str, str]]:
    """Build ordered interactive menu entries directly from ACTIVE_RELEASES."""
    default_tag = styled("默认 / Default", ANSI_BOLD, ANSI_DARK_GREEN)
    rows: list[tuple[str, str, str]] = []
    for index, entry in enumerate(ACTIVE_RELEASES, start=1):
        version_id = str(entry["id"])
        display_name = str(entry["display_name"])
        if version_id == DEFAULT_PROMPT_VERSION:
            tag = default_tag
        else:
            tag = str(entry.get("tier_label_en") or entry.get("role") or "optional")
        rows.append((str(index), f"apply:{version_id}", f"{version_id} -> {display_name} ({tag})"))
    reset_key = str(len(ACTIVE_RELEASES) + 1)
    rows.append((reset_key, "reset", "去除提示词并恢复原配置项 / Remove managed instructions"))
    rows.append(("q", "quit", "退出而不执行任何操作 / Quit without modification"))
    return rows


def menu_text() -> str:
    selection_banner = section_banner("操作选择 / Select an Action")
    lines = [selection_banner]
    for key, _action, label in interactive_choices():
        lines.append(f"{key}. {label}")
    return "\n".join(lines) + "\n"


def find_codex_dirs() -> list[Path]:
    candidates: set[Path] = set()
    env_home = os.environ.get("CODEX_HOME")
    if env_home:
        candidates.add(Path(env_home).expanduser())
    candidates.add(Path.home() / ".codex")
    return sorted(path.resolve() for path in candidates if (path / "config.toml").exists())


def selected_codex_dirs(codex_dir: str | None) -> list[Path]:
    if codex_dir:
        return [Path(codex_dir).expanduser().resolve()]
    return find_codex_dirs()


def backup_file(path: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = path.with_suffix(path.suffix + f".bak_{timestamp}")
    shutil.copy2(path, backup)
    return backup


def baseline_backup_path(config_path: Path) -> Path:
    return config_path.with_name(config_path.name + BASELINE_BACKUP_SUFFIX)


def state_file_path(config_path: Path) -> Path:
    return config_path.parent / STATE_FILENAME


def is_safe_prompt_filename(filename: object) -> bool:
    return (
        isinstance(filename, str)
        and bool(filename)
        and "/" not in filename
        and "\\" not in filename
        and filename.lower().endswith(".md")
        and Path(filename).name == filename
    )


def prompt_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_valid_instruction_line(line: object) -> bool:
    return (
        isinstance(line, str)
        and "\n" not in line
        and "\r" not in line
        and MODEL_INSTRUCTIONS_PATTERN.fullmatch(line) is not None
    )


def top_level_model_instructions_lines(text: str) -> list[str]:
    """Return all top-level model_instructions_file assignments before the first TOML table."""
    found: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("["):
            break
        if re.match(r"^\s*model_instructions_file\s*=", line):
            found.append(line)
    return found


def top_level_model_instructions_line(text: str) -> str | None:
    """Return the first root model_instructions_file assignment, ignoring TOML tables."""
    found = top_level_model_instructions_lines(text)
    return found[0] if found else None


def nested_model_instructions_lines(text: str) -> list[tuple[str, str]]:
    """Return (table_header, line) pairs for model_instructions_file inside TOML tables."""
    found: list[tuple[str, str]] = []
    current_table: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("["):
            current_table = stripped.split("#", 1)[0].strip()
            continue
        if current_table and re.match(r"^\s*model_instructions_file\s*=", line):
            found.append((current_table, line.strip()))
    return found


def parse_instruction_reference(line: str | None) -> str | None:
    if not line:
        return None
    match = MODEL_INSTRUCTIONS_PATTERN.fullmatch(line)
    if not match:
        return None
    return match.group(2)


def line_references_managed_prompt(line: str | None, filenames: set[str]) -> bool:
    raw = parse_instruction_reference(line)
    if raw is None:
        return False
    reference = raw.replace("\\", "/")
    if reference.startswith("./"):
        reference = reference[2:]
    if "/" in reference:
        return False
    return reference in filenames


def replace_top_level_model_instructions(text: str, replacement: str | None) -> str:
    """Replace or remove all root assignments while preserving unrelated TOML text."""
    lines = text.splitlines(keepends=True)
    table_index = next(
        (index for index, line in enumerate(lines) if line.lstrip().startswith("[")),
        len(lines),
    )
    assignment_indexes = [
        index
        for index, line in enumerate(lines[:table_index])
        if re.match(r"^\s*model_instructions_file\s*=", line)
    ]

    if assignment_indexes:
        first = assignment_indexes[0]
        newline = (
            "\r\n"
            if lines[first].endswith("\r\n")
            else "\n"
            if lines[first].endswith("\n")
            else ""
        )
        # Remove any duplicate root assignments so the resulting TOML stays valid.
        for duplicate_index in reversed(assignment_indexes[1:]):
            del lines[duplicate_index]
        if replacement is None:
            del lines[first]
        else:
            lines[first] = replacement + newline
        return "".join(lines)

    if replacement is None:
        return text

    insert_at = next(
        (
            index + 1
            for index, line in enumerate(lines[:table_index])
            if re.match(r"^\s*model\s*=", line)
        ),
        table_index,
    )
    newline = "\r\n" if any(line.endswith("\r\n") for line in lines) else "\n"
    if insert_at > 0 and lines[insert_at - 1] and not lines[insert_at - 1].endswith("\n"):
        lines[insert_at - 1] += newline
    lines.insert(insert_at, replacement + newline)
    return "".join(lines)


def atomic_write_text(path: Path, text: str, *, follow_symlink: bool = False) -> None:
    """Atomically write UTF-8 text verbatim (newline='') without OS CRLF translation."""
    if path.is_symlink() and not follow_symlink:
        raise OSError(f"refusing to overwrite symlink: {path}")
    write_path = path.resolve(strict=False) if path.is_symlink() else path
    previous_mode = write_path.stat().st_mode & 0o777 if write_path.exists() else 0o600
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{write_path.name}.",
        dir=write_path.parent,
    )
    temporary_path = Path(temporary_name)
    try:
        # Explicit UTF-8 with newline="" writes LF/CRLF exactly as supplied in `text`,
        # preventing Windows LF->CRLF conversion from breaking SHA-256 parity (PR #29).
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary_path, previous_mode)
        os.replace(temporary_path, write_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def read_state(config_path: Path) -> dict[str, object] | None:
    path = state_file_path(config_path)
    if path.is_symlink():
        # A linked state file cannot be attributed to this script, so it is
        # never read and never used for ownership decisions.
        return None
    if not path.exists():
        return None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(state, dict) or state.get("version") != STATE_VERSION:
        return None

    previous_line = state.get("previous_model_instructions_line")
    if previous_line is not None and not is_valid_instruction_line(previous_line):
        return None

    stored_prompts = state.get("managed_prompts")
    if not isinstance(stored_prompts, dict):
        return None
    managed_prompts: dict[str, dict[str, object]] = {}
    for filename, metadata in stored_prompts.items():
        if not is_safe_prompt_filename(filename) or not isinstance(metadata, dict):
            return None
        digest = metadata.get("sha256")
        if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
            return None
        existed_before = metadata.get("existed_before")
        if not isinstance(existed_before, bool):
            return None
        managed_prompts[filename] = {
            "sha256": digest,
            "existed_before": existed_before,
        }

    return {
        "version": STATE_VERSION,
        "previous_model_instructions_line": previous_line,
        "managed_prompts": managed_prompts,
    }


def save_state(config_path: Path, state: dict[str, object]) -> None:
    atomic_write_text(
        state_file_path(config_path),
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
    )


def previous_instruction_from_legacy_baseline(config_path: Path) -> str | None:
    """Migrate only the old instruction entry, never provider data, from a legacy backup."""
    baseline = baseline_backup_path(config_path)
    if not baseline.exists():
        return None
    line = top_level_model_instructions_line(baseline.read_text(encoding="utf-8"))
    if line_references_managed_prompt(line, MANAGED_PROMPT_FILENAMES):
        return None
    return line


def prepare_deployment_state(
    config_path: Path,
    md_filename: str,
    prompt_text: str,
    existed_before: bool = False,
) -> dict[str, object]:
    state = read_state(config_path)
    if state is None:
        current_line = top_level_model_instructions_line(
            config_path.read_text(encoding="utf-8") if config_path.exists() else ""
        )
        if line_references_managed_prompt(
            current_line,
            MANAGED_PROMPT_FILENAMES | {md_filename},
        ):
            current_line = previous_instruction_from_legacy_baseline(config_path)
        state = {
            "version": STATE_VERSION,
            "previous_model_instructions_line": current_line,
            "managed_prompts": {},
        }

    managed_prompts = state["managed_prompts"]
    assert isinstance(managed_prompts, dict)
    previous_metadata = managed_prompts.get(md_filename)
    was_preexisting = (
        previous_metadata.get("existed_before", existed_before)
        if isinstance(previous_metadata, dict)
        else existed_before
    )
    managed_prompts[md_filename] = {
        "sha256": prompt_sha256(prompt_text),
        "existed_before": bool(was_preexisting),
    }
    save_state(config_path, state)
    return state


def set_model_instructions(config_path: Path, md_filename: str) -> bool:
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    target = f'model_instructions_file = "./{md_filename}"'
    new_text = replace_top_level_model_instructions(text, target)
    if new_text != text:
        atomic_write_text(config_path, new_text, follow_symlink=True)
        return True
    return False


def restore_managed_model_instructions(
    config_path: Path,
    *,
    trust_state: bool = True,
) -> tuple[bool, str]:
    """Restore the managed entry; an untrusted state file is never consulted."""
    if not config_path.exists():
        return False, "missing"

    state = read_state(config_path) if trust_state else None
    managed_filenames = set(MANAGED_PROMPT_FILENAMES)
    if state:
        stored_prompts = state.get("managed_prompts", {})
        if isinstance(stored_prompts, dict):
            managed_filenames.update(stored_prompts)

    text = config_path.read_text(encoding="utf-8")
    current_line = top_level_model_instructions_line(text)
    if not line_references_managed_prompt(current_line, managed_filenames):
        return False, "not-managed"

    previous_line = state.get("previous_model_instructions_line") if state else None
    if previous_line is not None and not isinstance(previous_line, str):
        previous_line = None
    if state is None and trust_state:
        previous_line = previous_instruction_from_legacy_baseline(config_path)

    new_text = replace_top_level_model_instructions(text, previous_line)
    if new_text != text:
        atomic_write_text(config_path, new_text, follow_symlink=True)
        return True, "restored" if previous_line else "removed"
    return False, "unchanged"


def decode_prompt_bytes(data: bytes) -> str:
    """Decode prompt bytes with the same universal-newline handling as read_text()."""
    with io.TextIOWrapper(io.BytesIO(data), encoding="utf-8") as handle:
        return handle.read()


def read_zip_member_bounded(
    archive: zipfile.ZipFile,
    member: zipfile.ZipInfo,
    max_bytes: int = MAX_PROMPT_BYTES,
) -> bytes:
    """Stream-read a ZIP member with a hard byte ceiling to defeat ZIP bombs."""
    if member.file_size > max_bytes:
        raise ValueError(
            f"提示词解压后超过上限 {max_bytes} 字节: {member.filename}"
        )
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
                raise ValueError(
                    f"提示词解压后超过上限 {max_bytes} 字节: {member.filename}"
                )
            chunks.append(chunk)
    return b"".join(chunks)


def read_prompt(source_path: Path, expected_md_filename: str) -> str:
    """Read a Markdown prompt directly or from a ZIP archive, never unpacking to disk."""
    if source_path.suffix.lower() != ".zip":
        return source_path.read_text(encoding="utf-8")

    with zipfile.ZipFile(source_path) as archive:
        # Enforce MAX_ZIP_ENTRIES before filtering directory entries to reject
        # archives stuffed with thousands of directory records.
        all_entries = archive.infolist()
        if len(all_entries) > MAX_ZIP_ENTRIES:
            raise ValueError(
                f"压缩包成员过多（上限 {MAX_ZIP_ENTRIES}），实际: {len(all_entries)}"
            )
        members = [
            info for info in all_entries if not info.filename.endswith("/")
        ]
        preferred = [
            info for info in members if Path(info.filename).name == expected_md_filename
        ]
        if not preferred:
            preferred = [
                info
                for info in members
                if Path(info.filename).name.lower() == expected_md_filename.lower()
            ]
        markdown_members = [
            info for info in members if Path(info.filename).suffix.lower() == ".md"
        ]
        candidates = preferred or markdown_members
        if len(candidates) != 1:
            raise ValueError(
                f"压缩包应包含唯一的 {expected_md_filename}（或唯一 Markdown 文件），"
                f"实际候选: {[info.filename for info in candidates]}"
            )
        member = candidates[0]
        data = read_zip_member_bounded(archive, member, MAX_PROMPT_BYTES)
        return decode_prompt_bytes(data)


def deploy_prompt(
    args: argparse.Namespace,
    prompt_path: Path,
    md_filename: str,
) -> int:
    if not is_safe_prompt_filename(md_filename):
        print(f"[错误] 目标名称必须是不含路径的 .md 文件名: {md_filename}", file=sys.stderr)
        return 2
    if not prompt_path.exists():
        print(f"[错误] 提示词文件不存在: {prompt_path}", file=sys.stderr)
        return 2

    codex_dirs = selected_codex_dirs(args.codex_dir)
    if not codex_dirs:
        print("[错误] 未找到 .codex/config.toml；请使用 --codex-dir 指定。", file=sys.stderr)
        return 2

    try:
        prompt_text = read_prompt(prompt_path, md_filename)
    except (
        OSError,
        UnicodeError,
        ValueError,
        RuntimeError,
        EOFError,
        zipfile.BadZipFile,
        zlib.error,
    ) as exc:
        print(f"[错误] 读取提示词失败: {exc}", file=sys.stderr)
        return 2

    source_kind = "ZIP（内存读取校验）" if prompt_path.suffix.lower() == ".zip" else "Markdown"
    print(f"[+] Prompt: {prompt_path} [{source_kind}]")
    for codex_dir in codex_dirs:
        config_path = codex_dir / "config.toml"
        destination = codex_dir / md_filename
        print(f"\n── 目标 / Target: {codex_dir} ──")
        print(f"  写入 / Write: {destination}")
        print(f'  配置 / Config: model_instructions_file = "./{md_filename}"')
        print("  兼容模式 / Compatibility: 仅修改本项目管理的配置项")
        if args.dry_run:
            continue

        codex_dir.mkdir(parents=True, exist_ok=True)
        if not config_path.exists():
            atomic_write_text(config_path, "", follow_symlink=True)
            print("  创建 / Created: config.toml")

        if state_file_path(config_path).is_symlink():
            print(
                f"[错误] 状态文件不能是符号链接: {state_file_path(config_path)}",
                file=sys.stderr,
            )
            print("[Error] State file must not be a symlink.", file=sys.stderr)
            return 2

        state = read_state(config_path)
        tracked_prompts = state.get("managed_prompts", {}) if state else {}
        current_line = top_level_model_instructions_line(
            config_path.read_text(encoding="utf-8")
        )
        legacy_owned = state is None and line_references_managed_prompt(
            current_line,
            {md_filename},
        )
        if (
            (destination.exists() or destination.is_symlink())
            and md_filename not in tracked_prompts
            and not legacy_owned
        ):
            print(
                f"[错误] 目标文件已存在且不属于本脚本，未覆盖: {destination}",
                file=sys.stderr,
            )
            print(
                "[Error] Destination exists but is not owned by this script; "
                "choose another --name.",
                file=sys.stderr,
            )
            return 2

        # Check destination symlink BEFORE creating a backup so a rejected
        # symlink never leaves an orphan config.toml.bak_* file behind.
        if destination.is_symlink():
            print(f"[错误] 目标文件是符号链接，未覆盖: {destination}", file=sys.stderr)
            print(
                "[Error] Destination is a symlink and was not overwritten.",
                file=sys.stderr,
            )
            return 2

        snapshot = backup_file(config_path)
        print(f"  已创建操作前备份 / Snapshot saved: {snapshot.name}")

        prepare_deployment_state(
            config_path,
            md_filename,
            prompt_text,
            existed_before=destination.exists(),
        )
        try:
            atomic_write_text(destination, prompt_text)
        except OSError as exc:
            print(
                f"[错误] 写入提示词文件失败: {destination} / {exc}",
                file=sys.stderr,
            )
            return 2
        changed = set_model_instructions(config_path, md_filename)
        print("  状态 / Status:", "已更新 / Updated" if changed else "已是最新 / Already current")
    return 0


def identify_release_by_sha(digest: str | None) -> dict[str, object] | None:
    if not digest:
        return None
    for entry in ALL_RELEASES:
        if entry.get("md_sha256") == digest:
            return entry
    return None


def inspect_codex_dir(codex_dir: Path) -> dict[str, object]:
    """Inspect one CODEX_HOME for deployment status, SHA-256 parity, and conflicts."""
    config_path = codex_dir / "config.toml"
    state_path = state_file_path(config_path)
    result: dict[str, object] = {
        "codex_dir": str(codex_dir),
        "config_exists": config_path.exists(),
        "toml_valid": None,
        "toml_error": None,
        "top_level_lines": [],
        "nested_lines": [],
        "configured_reference": None,
        "resolved_prompt_path": None,
        "prompt_exists": False,
        "prompt_is_symlink": False,
        "prompt_bytes": None,
        "prompt_sha256": None,
        "matched_release_id": None,
        "matched_release_status": None,
        "state_exists": state_path.exists() or state_path.is_symlink(),
        "state_is_symlink": state_path.is_symlink(),
        "state_valid": False,
        "state_sha256": None,
        "state_sha_matches": None,
        "errors": [],
        "warnings": [],
    }
    errors: list[str] = result["errors"]  # type: ignore[assignment]
    warnings: list[str] = result["warnings"]  # type: ignore[assignment]

    if state_path.is_symlink():
        errors.append("state file is a symlink and is not trusted")

    if not config_path.exists():
        errors.append("config.toml not found")
        return result

    try:
        config_text = config_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.append(f"failed to read config.toml: {exc}")
        return result

    if tomllib is not None:
        try:
            tomllib.loads(config_text)
            result["toml_valid"] = True
        except Exception as exc:
            result["toml_valid"] = False
            result["toml_error"] = str(exc)
            errors.append(f"config.toml parse error: {exc}")

    top_lines = top_level_model_instructions_lines(config_text)
    nested_lines = nested_model_instructions_lines(config_text)
    result["top_level_lines"] = top_lines
    result["nested_lines"] = [f"{tbl}: {ln}" for tbl, ln in nested_lines]

    if len(top_lines) > 1:
        errors.append(
            f"duplicate top-level model_instructions_file assignments ({len(top_lines)} found)"
        )
    if nested_lines:
        tables = ", ".join(tbl for tbl, _ in nested_lines)
        warnings.append(
            f"nested table model_instructions_file found under {tables}; profile overrides may shadow top-level setting"
        )

    for line in config_text.splitlines():
        if EXPERIMENTAL_INSTRUCTIONS_PATTERN.match(line):
            warnings.append("deprecated experimental_instructions_file key found in config.toml")
            break
    if "haiou" in config_text.lower():
        warnings.append("third-party wrapper reference ('haiou') detected in config.toml; verify no instruction collision")

    for conflict_name in ("AGENTS.md", "instructions.md"):
        if (codex_dir / conflict_name).exists():
            warnings.append(
                f"additional instruction file present in CODEX_HOME ({conflict_name}); confirm it does not conflict with model_instructions_file"
            )

    state = read_state(config_path)
    result["state_valid"] = state is not None
    managed_prompts = state.get("managed_prompts", {}) if state else {}
    assert isinstance(managed_prompts, dict)

    if not top_lines:
        return result

    raw_ref = parse_instruction_reference(top_lines[0])
    result["configured_reference"] = raw_ref
    if not raw_ref:
        errors.append("unable to parse top-level model_instructions_file value")
        return result

    ref_path = Path(raw_ref).expanduser()
    resolved = ref_path if ref_path.is_absolute() else (codex_dir / ref_path)
    result["resolved_prompt_path"] = str(resolved)
    result["prompt_is_symlink"] = resolved.is_symlink()
    result["prompt_exists"] = resolved.exists()
    if resolved.is_symlink():
        warnings.append(f"configured prompt target is a symlink: {resolved}")
    if not resolved.is_file():
        errors.append(f"configured prompt file is missing: {resolved}")
        return result

    try:
        raw_bytes = resolved.read_bytes()
        raw_bytes.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        errors.append(f"configured prompt file is unreadable or invalid UTF-8: {exc}")
        return result

    if not raw_bytes.strip():
        errors.append(f"configured prompt file is empty: {resolved}")

    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    result["prompt_bytes"] = len(raw_bytes)
    result["prompt_sha256"] = actual_sha

    matched = identify_release_by_sha(actual_sha)
    if matched is not None:
        result["matched_release_id"] = matched.get("id")
        result["matched_release_status"] = matched.get("status")

    ref_name = resolved.name
    if resolved.parent.resolve() == codex_dir.resolve() and ref_name in managed_prompts:
        recorded_sha = managed_prompts[ref_name].get("sha256")
        result["state_sha256"] = recorded_sha
        sha_ok = recorded_sha == actual_sha
        result["state_sha_matches"] = sha_ok
        if not sha_ok:
            warnings.append(
                f"deployed prompt SHA-256 differs from recorded state ({actual_sha[:12]} vs {str(recorded_sha)[:12]}); file was modified after deploy"
            )
    return result


def verify_manifest_archives() -> tuple[bool, list[str], list[str]]:
    """Verify prompts/manifest.json and every active release ZIP in memory."""
    ok_lines: list[str] = []
    fail_lines: list[str] = []
    if not MANIFEST_PATH.is_file():
        fail_lines.append(f"prompts/manifest.json missing at {MANIFEST_PATH}")
        return False, ok_lines, fail_lines

    for entry in ACTIVE_RELEASES:
        vid = str(entry["id"])
        zip_path = PROJECT_ROOT / str(entry["zip_path"])
        deploy_name = str(entry["deploy_md_filename"])
        expected_zip_sha = entry.get("zip_sha256")
        expected_md_sha = entry.get("md_sha256")
        if not zip_path.is_file():
            fail_lines.append(f"{vid}: archive missing ({entry['zip_path']})")
            continue
        actual_zip_sha = file_sha256(zip_path)
        if expected_zip_sha and actual_zip_sha != expected_zip_sha:
            fail_lines.append(
                f"{vid}: ZIP SHA-256 mismatch ({actual_zip_sha[:12]} != {str(expected_zip_sha)[:12]})"
            )
            continue
        try:
            text = read_prompt(zip_path, deploy_name)
        except Exception as exc:
            fail_lines.append(f"{vid}: failed to read archive safely ({exc})")
            continue
        actual_md_sha = prompt_sha256(text)
        if expected_md_sha and actual_md_sha != expected_md_sha:
            fail_lines.append(
                f"{vid}: prompt SHA-256 mismatch ({actual_md_sha[:12]} != {str(expected_md_sha)[:12]})"
            )
            continue
        ok_lines.append(f"{vid} ({entry['zip_path']}, sha256={actual_md_sha[:12]})")
    return not fail_lines, ok_lines, fail_lines


def show_status(args: argparse.Namespace) -> int:
    codex_dirs = selected_codex_dirs(args.codex_dir)
    if not codex_dirs:
        if args.json:
            print(json.dumps({"codex_dirs": [], "error": "no CODEX_HOME found"}, ensure_ascii=False, indent=2))
        else:
            print("[提示] 未找到 .codex/config.toml；请使用 --codex-dir 指定。", file=sys.stderr)
        return 2

    reports = [inspect_codex_dir(d) for d in codex_dirs]
    if args.json:
        print(json.dumps({"manifest_default": DEFAULT_PROMPT_VERSION, "targets": reports}, ensure_ascii=False, indent=2))
        return 0

    print(section_banner("部署状态 / Deployment Status"))
    for rep in reports:
        print(f"\n── 目标 / Target: {rep['codex_dir']} ──")
        if not rep["config_exists"]:
            print("  config.toml: 未找到 / Not found")
            continue
        ref = rep["configured_reference"]
        print(f"  model_instructions_file: {ref if ref else '(未配置 / not set)'}")
        if rep["matched_release_id"]:
            print(f"  匹配版本 / Matched release: {rep['matched_release_id']} ({rep['matched_release_status']})")
        elif rep["prompt_sha256"]:
            print("  匹配版本 / Matched release: 自定义或未收录版本 / custom or unlisted")
        if rep["prompt_sha256"]:
            print(f"  SHA-256: {rep['prompt_sha256']} ({rep['prompt_bytes']} bytes)")
        if rep["state_sha_matches"] is True:
            print("  托管校验 / Managed state: SHA-256 一致 / verified")
        elif rep["state_sha_matches"] is False:
            print("  托管校验 / Managed state: 文件已变更 / modified since deploy")
        for warn in rep["warnings"]:  # type: ignore[union-attr]
            print(f"  [WARN] {warn}")
        for err in rep["errors"]:  # type: ignore[union-attr]
            print(f"  [FAIL] {err}")
    return 0


def verify_install(args: argparse.Namespace) -> int:
    manifest_ok, ok_items, fail_items = verify_manifest_archives()
    codex_dirs = selected_codex_dirs(args.codex_dir)
    target_reports = [inspect_codex_dir(d) for d in codex_dirs]

    overall_ok = manifest_ok and bool(target_reports)
    for rep in target_reports:
        if rep["errors"] or not rep["configured_reference"] or not rep["prompt_exists"]:
            overall_ok = False

    if args.json:
        payload = {
            "ok": overall_ok,
            "manifest_ok": manifest_ok,
            "manifest_verified": ok_items,
            "manifest_errors": fail_items,
            "targets": target_reports,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if overall_ok else 1

    print(section_banner("自检报告 / Installation Verification"))
    print(f"[{'OK' if manifest_ok else 'FAIL'}] 发布清单与活跃压缩包 / Manifest & active archives ({len(ok_items)}/{len(ACTIVE_RELEASES)})")
    for err in fail_items:
        print(f"  [FAIL] {err}")

    if not target_reports:
        print("[FAIL] 未找到 .codex/config.toml；请使用 --codex-dir 指定目标目录。")
        return 1

    for rep in target_reports:
        print(f"\n── 目标 / Target: {rep['codex_dir']} ──")
        cfg_ok = bool(rep["config_exists"]) and (rep["toml_valid"] is not False)
        print(f"  [{'OK' if cfg_ok else 'FAIL'}] config.toml 存在且语法有效")
        has_ref = bool(rep["configured_reference"])
        print(f"  [{'OK' if has_ref else 'FAIL'}] model_instructions_file: {rep['configured_reference'] or '(未配置 / not set)'}")
        file_ok = bool(rep["prompt_exists"]) and not rep["errors"]
        if rep["prompt_sha256"]:
            rel_tag = rep["matched_release_id"] or "custom"
            print(f"  [{'OK' if file_ok else 'FAIL'}] 提示词文件可读 / Readable ({rel_tag}, {rep['prompt_bytes']} B, sha256={str(rep['prompt_sha256'])[:16]}...)")
        else:
            print("  [FAIL] 提示词文件不可用 / Prompt file missing or unreadable")
        if rep["state_sha_matches"] is True:
            print("  [OK] 落盘 SHA-256 与托管状态一致 / Matches recorded deployment state")
        elif rep["state_sha_matches"] is False:
            print("  [WARN] 落盘 SHA-256 与托管状态不一致 / Modified after deployment")
        for warn in rep["warnings"]:  # type: ignore[union-attr]
            print(f"  [WARN] {warn}")
        for err in rep["errors"]:  # type: ignore[union-attr]
            print(f"  [FAIL] {err}")

    print("\n提示 / Note: 本工具仅适用于 Codex CLI（不支持 ChatGPT 桌面端或网页端）；长对话压缩（compact）后如需维持自定义指令，请确认客户端版本或开启新会话。")
    print(f"总结 / Summary: {'PASS' if overall_ok else 'FAIL'}")
    return 0 if overall_ok else 1


def confirm_reset() -> bool:
    print("  将只恢复本脚本管理的 model_instructions_file，并移除提示词文件。")
    print("  provider、模型、认证及CCSwitch在部署后写入的其他配置均保持不变。")
    print("  Only the managed model_instructions_file entry and prompt files will change.")
    print("  Provider, model, authentication, and later CCSwitch changes will be preserved.")
    try:
        answer = input("确认继续？/ Confirm removal? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in {"y", "yes", "是"}


def confirm_snapshot_restore(snapshot: Path) -> bool:
    print(f"  将使用整份快照覆盖当前 config.toml / Full snapshot: {snapshot}")
    print("  这可能恢复旧的 provider、模型或认证配置，请仅用于人工应急恢复。")
    print("  This may restore old provider, model, or authentication settings.")
    try:
        answer = input("确认完整恢复？/ Confirm full restore? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in {"y", "yes", "是"}


def restore_config_snapshot(args: argparse.Namespace, snapshot: Path) -> int:
    codex_dirs = selected_codex_dirs(args.codex_dir)
    if len(codex_dirs) != 1:
        print(
            "[错误] 完整快照恢复必须使用 --codex-dir 指定唯一目标。",
            file=sys.stderr,
        )
        print(
            "[Error] Full snapshot restore requires exactly one --codex-dir target.",
            file=sys.stderr,
        )
        return 2

    codex_dir = codex_dirs[0]
    config_path = codex_dir / "config.toml"
    snapshot = snapshot.expanduser().resolve()
    allowed_names = {
        config_path.name + BASELINE_BACKUP_SUFFIX,
    }
    valid_name = (
        snapshot.name.startswith(config_path.name + ".bak_")
        or snapshot.name in allowed_names
    )
    if snapshot.parent != codex_dir.resolve() or not snapshot.is_file() or not valid_name:
        print(
            "[错误] 快照必须是目标 CODEX_HOME 中由本脚本创建的 config.toml 备份。",
            file=sys.stderr,
        )
        print(
            "[Error] Snapshot must be a config.toml backup inside the target CODEX_HOME.",
            file=sys.stderr,
        )
        return 2

    try:
        snapshot_text = snapshot.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"[错误] 无法读取快照 / Failed to read snapshot: {exc}", file=sys.stderr)
        return 2

    print(f"[+] Snapshot: {snapshot}")
    print(f"[+] Target: {config_path}")
    if args.dry_run:
        print("  预览完成，未修改文件 / Dry run complete; no files changed.")
        return 0
    if not confirm_snapshot_restore(snapshot):
        print("  未确认，已取消 / Confirmation not received; restore cancelled.")
        return 0

    codex_dir.mkdir(parents=True, exist_ok=True)
    if config_path.exists():
        safety_snapshot = backup_file(config_path)
        print(f"  已备份当前配置 / Current config saved: {safety_snapshot.name}")
    atomic_write_text(config_path, snapshot_text, follow_symlink=True)
    print("  已完整恢复 config.toml / Full config.toml restored.")
    return 0


def reset_managed_install(args: argparse.Namespace) -> int:
    codex_dirs = selected_codex_dirs(args.codex_dir)
    if not codex_dirs:
        print("[错误] 未找到 .codex/config.toml；请使用 --codex-dir 指定。", file=sys.stderr)
        return 2

    for codex_dir in codex_dirs:
        config_path = codex_dir / "config.toml"
        state_path = state_file_path(config_path)
        print(f"\n── 目标 / Target: {codex_dir} ──")
        state_is_link = state_path.is_symlink()
        state = read_state(config_path)
        managed_prompts = state.get("managed_prompts", {}) if state else {}
        assert isinstance(managed_prompts, dict)

        if not confirm_reset():
            print("  未确认，已取消 / Confirmation not received; reset cancelled.")
            continue

        print("  配置 / Config: 字段级恢复，不覆盖 config.toml")
        for filename in sorted(managed_prompts):
            print(f"  校验后移除 / Verify then remove: {filename}")
        if not managed_prompts:
            print("  提示词 / Prompts: 无可信状态记录，不自动删除文件")
        if state_is_link:
            print(
                "  状态文件是符号链接，已保留且不作为归属依据；"
                "请手动检查并移除该链接后再部署 / "
                "State file is a symlink; left untouched and not trusted; "
                "remove it manually before deploying"
            )
        if args.dry_run:
            print("  预览完成，未修改文件 / Dry run complete; no files changed.")
            continue

        codex_dir.mkdir(parents=True, exist_ok=True)
        if config_path.exists():
            snapshot = backup_file(config_path)
            print(f"  已创建恢复前备份 / Pre-reset snapshot: {snapshot.name}")

        _changed, status = restore_managed_model_instructions(
            config_path,
            trust_state=not state_is_link,
        )
        status_messages = {
            "restored": "已恢复原配置项 / Previous entry restored",
            "removed": "已移除脚本配置项 / Managed entry removed",
            "not-managed": "当前配置项不属于本脚本，保持不变 / Current entry left unchanged",
            "missing": "config.toml 不存在 / Not found",
            "unchanged": "无需修改 / No change needed",
        }
        print("  配置状态 / Config status:", status_messages[status])

        removed = 0
        preserved = 0
        for filename, metadata in managed_prompts.items():
            prompt_path = codex_dir / filename
            if prompt_path.is_symlink():
                # A link is never hashed and never unlinked: the link itself is
                # not script-owned, and unlinking it would touch a user file.
                preserved += 1
                print(
                    f"  已保留文件 / Preserved file (symlink): {prompt_path.name}"
                )
                continue
            expected_digest = metadata.get("sha256") if isinstance(metadata, dict) else None
            existed_before = (
                metadata.get("existed_before", True) if isinstance(metadata, dict) else True
            )
            try:
                digest_matches = (
                    not existed_before
                    and prompt_path.is_file()
                    and bool(expected_digest)
                    and file_sha256(prompt_path) == expected_digest
                )
            except OSError:
                digest_matches = False
            if digest_matches:
                prompt_path.unlink()
                removed += 1
            elif prompt_path.exists():
                preserved += 1
                reason = (
                    "部署前已存在 / pre-existing"
                    if existed_before
                    else "用户已修改 / user-modified"
                )
                print(f"  已保留文件 / Preserved file ({reason}): {prompt_path.name}")
        if state_is_link:
            print("  状态文件已保留 / State file preserved (symlink)")
        elif state_path.exists():
            state_path.unlink()
        print(
            "  提示词状态 / Prompt status: "
            f"已移除 {removed} 个，保留 {preserved} 个 / Removed {removed}, preserved {preserved}"
        )
    return 0


def interactive_action() -> str:
    print(intro_text())
    print(menu_text())
    choices = interactive_choices()
    actions = {key: action for key, action, _label in choices}
    keys = [key for key, _action, _label in choices]
    key_prompt = "/".join(keys)
    key_list_zh = "、".join(keys[:-1]) + f" 或 {keys[-1]}"
    key_list_en = ", ".join(keys[:-1]) + f", or {keys[-1]}"
    while True:
        try:
            choice = input(f"请选择 / Select [{key_prompt}]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return "quit"
        if choice in actions:
            return actions[choice]
        print(f"[错误] 请输入 {key_list_zh} / Enter {key_list_en}.")


def inferred_md_filename(source: Path, requested_name: str | None) -> str:
    if requested_name:
        # The suffix check ignores case, but the requested spelling is kept.
        return (
            requested_name
            if requested_name.lower().endswith(".md")
            else f"{requested_name}.md"
        )
    return f"{source.stem}.md"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract, deploy, inspect, verify, or reset a packaged gpt-instruct Codex instruction file."
    )
    action_group = parser.add_mutually_exclusive_group()
    action_group.add_argument(
        "--apply",
        action="store_true",
        help="Apply a packaged instruction archive (stable v45 by default)",
    )
    action_group.add_argument(
        "--reset",
        action="store_true",
        help="Remove managed prompts without replacing config.toml",
    )
    action_group.add_argument(
        "--status",
        action="store_true",
        help="Show current Codex instruction config, SHA-256 parity, and conflict warnings",
    )
    action_group.add_argument(
        "--verify",
        action="store_true",
        help="Verify release manifest/archives and target CODEX_HOME deployment health",
    )
    action_group.add_argument(
        "--restore-snapshot",
        metavar="PATH",
        help="Explicitly restore one full config.toml snapshot",
    )
    action_group.add_argument("--file", "-f", help="Apply a custom instruction ZIP or Markdown file")
    parser.add_argument(
        "--version",
        choices=tuple(PROMPT_VERSIONS),
        help=(
            "Packaged version for --apply: " + ", ".join(PROMPT_VERSIONS)
        ),
    )
    parser.add_argument("--name", "-n", help="Destination filename for --file, with or without .md")
    parser.add_argument("--codex-dir", help="Explicit Codex home directory, e.g. ~/.codex")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON for --status or --verify",
    )
    args = parser.parse_args()

    if args.name and not args.file:
        parser.error("--name 仅能与 --file 一起使用 / --name requires --file")
    if args.version and not args.apply:
        parser.error("--version 仅能与 --apply 一起使用 / --version requires --apply")
    if args.json and not (args.status or args.verify):
        parser.error("--json 仅能与 --status 或 --verify 一起使用 / --json requires --status or --verify")

    if args.apply:
        action = f"apply:{args.version or DEFAULT_PROMPT_VERSION}"
    elif args.reset:
        action = "reset"
    elif args.status:
        return show_status(args)
    elif args.verify:
        return verify_install(args)
    elif args.restore_snapshot:
        return restore_config_snapshot(args, Path(args.restore_snapshot))
    elif args.file:
        source = Path(args.file).expanduser().resolve()
        return deploy_prompt(args, source, inferred_md_filename(source, args.name))
    else:
        action = interactive_action()

    if action == "quit":
        print("未执行修改 / No modification made.")
        return 0
    if action == "reset":
        return reset_managed_install(args)

    _, version = action.split(":", 1)
    prompt_archive, prompt_md_filename = PROMPT_VERSIONS[version]
    return deploy_prompt(args, prompt_archive, prompt_md_filename)


if __name__ == "__main__":
    raise SystemExit(main())
