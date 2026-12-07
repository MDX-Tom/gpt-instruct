"""gpt-instruct scripts package index and archive-fallback loader."""

from __future__ import annotations

import importlib.util
import linecache
import sys
import types
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
CATEGORIES = ("runners", "review", "analytics", "maintenance", "legacy")

for _cat in CATEGORIES:
    _cat_path = str(SCRIPTS_DIR / _cat)
    if _cat_path not in __path__:
        __path__.append(_cat_path)
    if _cat_path not in sys.path:
        sys.path.insert(0, _cat_path)


def find_script_source(name: str) -> Path | None:
    stem = name[:-3] if name.endswith(".py") else name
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
    stem = name[:-3] if name.endswith(".py") else name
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
    fname = filename or f"{module_name}.py"
    source = find_script_source(fname)
    if source is not None:
        spec = importlib.util.spec_from_file_location(module_name, source)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module
    archive = find_script_archive(fname)
    if archive is None:
        raise FileNotFoundError(f"Cannot find script source or archive for {fname}")
    with zipfile.ZipFile(archive) as bundle:
        member = fname if fname in bundle.namelist() else bundle.namelist()[0]
        source_text = bundle.read(member).decode("utf-8")
    fake_file = str(SCRIPTS_DIR / archive.parent.name / fname)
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
