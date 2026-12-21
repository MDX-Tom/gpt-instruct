"""gpt-instruct scripts package index and archive-fallback loader."""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import importlib.util
import linecache
import sys
import types
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
CATEGORIES = ("core", "runners", "review", "analytics", "maintenance", "legacy")

# Canonical migration map: old_module_stem -> canonical_module_stem.
# Populated when scripts are renamed or migrated out of legacy prefixes so
# historical callers and tests resolve to the canonical implementation rather
# than getting shadowed by scripts/legacy/.
LEGACY_MODULE_ALIASES: dict[str, str] = {}


def _active_category_dirs() -> list[Path]:
    dirs: list[Path] = []
    for cat in CATEGORIES:
        path = SCRIPTS_DIR / cat
        if cat == "core" and not path.is_dir():
            continue
        dirs.append(path)
    return dirs


def _configure_search_paths() -> None:
    """Keep active categories ahead of legacy/ in both __path__ and sys.path."""
    active_dirs = _active_category_dirs()
    for path in active_dirs:
        text = str(path)
        if text not in __path__:
            __path__.append(text)
    # Insert in reverse priority order so core/ (if present) -> runners/ ->
    # review/ -> analytics/ -> maintenance/ -> legacy/ stays strictly ordered
    # with legacy/ at the lowest priority.
    for path in reversed(active_dirs):
        text = str(path)
        while text in sys.path:
            sys.path.remove(text)
        sys.path.insert(0, text)


_configure_search_paths()


def _strip_script_suffix(name: str) -> str:
    if name.endswith(".py"):
        return name[:-3]
    if name.endswith(".zip"):
        return name[:-4]
    return name


def resolve_script_alias(name: str) -> str:
    """Resolve a module stem through LEGACY_MODULE_ALIASES (supports chaining)."""
    stem = _strip_script_suffix(name)
    seen: set[str] = set()
    while stem in LEGACY_MODULE_ALIASES and stem not in seen:
        seen.add(stem)
        stem = _strip_script_suffix(LEGACY_MODULE_ALIASES[stem])
    return stem


def _candidate_stems(name: str) -> list[str]:
    raw_stem = _strip_script_suffix(name)
    resolved = resolve_script_alias(raw_stem)
    if resolved != raw_stem:
        return [resolved, raw_stem]
    return [raw_stem]


def find_script_source(name: str) -> Path | None:
    for stem in _candidate_stems(name):
        fname = f"{stem}.py"
        for cat in CATEGORIES:
            candidate = SCRIPTS_DIR / cat / fname
            if candidate.is_file():
                return candidate
        direct = SCRIPTS_DIR / fname
        if direct.is_file():
            return direct
    return None


def find_script_archive(name: str) -> Path | None:
    for stem in _candidate_stems(name):
        zname = f"{stem}.zip"
        for cat in CATEGORIES:
            candidate = SCRIPTS_DIR / "archives" / cat / zname
            if candidate.is_file():
                return candidate
        direct = SCRIPTS_DIR / zname
        if direct.is_file():
            return direct
    return None


def load_script_module(module_name: str, filename: str | None = None):
    lookup_name = filename or f"{module_name}.py"
    canonical_stem = resolve_script_alias(lookup_name)
    fname = f"{canonical_stem}.py"
    source = find_script_source(lookup_name)
    if source is not None:
        spec = importlib.util.spec_from_file_location(module_name, source)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    archive = find_script_archive(lookup_name)
    if archive is None:
        raise FileNotFoundError(f"Cannot find script source or archive for {lookup_name}")
    with zipfile.ZipFile(archive) as bundle:
        member = fname if fname in bundle.namelist() else bundle.namelist()[0]
        source_text = bundle.read(member).decode("utf-8")
    fake_file = str(SCRIPTS_DIR / archive.parent.name / member)
    linecache.cache[fake_file] = (
        len(source_text),
        None,
        source_text.splitlines(True),
        fake_file,
    )
    module = types.ModuleType(module_name)
    module.__file__ = fake_file
    sys.modules[module_name] = module
    exec(compile(source_text, fake_file, "exec"), module.__dict__)
    return module


class _LegacyAliasLoader(importlib.abc.Loader):
    def __init__(self, target_stem: str) -> None:
        self._target_stem = target_stem

    def create_module(self, spec):  # noqa: ANN001
        return load_script_module(spec.name, f"{self._target_stem}.py")

    def exec_module(self, module) -> None:  # noqa: ANN001
        return None


class _LegacyAliasFinder(importlib.abc.MetaPathFinder):
    """Intercept bare or `scripts.<alias>` imports registered in LEGACY_MODULE_ALIASES."""

    def find_spec(self, fullname: str, path=None, target=None):  # noqa: ANN001
        if not LEGACY_MODULE_ALIASES:
            return None
        stem = fullname[8:] if fullname.startswith("scripts.") else fullname
        if "." in stem or stem not in LEGACY_MODULE_ALIASES:
            return None
        canonical = resolve_script_alias(stem)
        if canonical == stem:
            return None
        return importlib.machinery.ModuleSpec(fullname, _LegacyAliasLoader(canonical))


if not any(isinstance(finder, _LegacyAliasFinder) for finder in sys.meta_path):
    sys.meta_path.insert(0, _LegacyAliasFinder())
