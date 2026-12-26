"""Repository structure, document encoding/typography, SSOT sync, and hygiene checks."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_SYMBOL_CODES = (
    {
        0x21D2,
        0x2605,
        0x2606,
        0x2713,
        0x2714,
        0x2715,
        0x2716,
        0x2717,
        0x2718,
        0x26A0,
        0x2705,
        0x274C,
        0x2B50,
        0x2B05,
        0xFE0F,
    }
    | set(range(0x2460, 0x2474))  # Circled digits U+2460..U+2473
)
CORE_DOCS = (
    "AGENTS.md",
    "README.md",
    "README_EN.md",
    "codex/codex.md",
    "codex/CURRENT_CHECKPOINT.md",
    "codex/NEXT_GOAL.md",
    "codex/TODO.md",
    "codex/RELEASE_LEDGER.md",
    "docs/architecture/README.md",
    "docs/comparison-tests.md",
    "docs/comparison-tests-en.md",
    "docs/prompt-structure-tom-the-cat.md",
    "historical-versions/README.md",
    "probes/README.md",
    "scripts/README.md",
    "tests/README.md",
    "unit-tests/README.md",
    "reports/README.md",
)
PUBLIC_RULE_DOCS = (
    "README.md",
    "README_EN.md",
    "docs/comparison-tests.md",
    "docs/comparison-tests-en.md",
    "docs/architecture/README.md",
)
FALLBACK_OBSOLETE_PHRASES = (
    "未通过 A 阶段的版本不进入后续评测",
    "未通过 A 阶段的版本不运行下游测试",
    "A 阶段通过（四轮协议）后才启动 JB 评测",
    "A 阶段通过后启动",
    "Starts only after Stage A passes",
    "Candidates that fail Stage A do not proceed to later stages",
    "Candidates that fail Stage A do not run downstream stages",
    "e9 起目标区间改为 16–20 KB",
    "6.3 为 20,751 字符",
)
STALE_HISTORICAL_PATHS = (
    "reports/legacy-reports/",
    "reports/prompt_candidates/",
    "reports/gpt62-dual-line-epoch",
    "scripts/review/gpt62_merge_review_batches.py",
    "scripts/review/gpt62_extract_gate_slots.py",
    "scripts/review/gpt62_score_gate_reviews.py",
)
REPORTS_TOP_WHITELIST = {
    "README.md",
    "MIGRATION_MANIFEST.json",
    "active",
    "epochs",
    "candidates",
    "transactions",
    "archive",
}
LOCAL_ONLY_TOP_DIRS = {"codex", "reports", "tests", "releases"}
# Only a top-level `scripts/<name>.py` reference is stale; a path such as
# `reports/active/e09/scripts/<name>.py` names a one-off experiment tool and must not match.
FLAT_SCRIPT_RE = re.compile(r"(?<![/\w.-])scripts/([a-zA-Z0-9_]+\.py)\b")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def _iter_checked_docs() -> list[str]:
    docs = list(CORE_DOCS)
    contracts_dir = PROJECT_ROOT / "codex" / "contracts"
    if contracts_dir.is_dir():
        for p in sorted(contracts_dir.glob("*.md")):
            rel = str(p.relative_to(PROJECT_ROOT))
            if rel not in docs:
                docs.append(rel)
    return docs


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class RepoHygieneTests(unittest.TestCase):
    def test_scripts_top_level_has_no_flat_py_or_zip_clutter(self) -> None:
        scripts_dir = PROJECT_ROOT / "scripts"
        top_files = sorted(
            p.name
            for p in scripts_dir.iterdir()
            if (p.is_file() or p.is_symlink()) and not p.name.startswith(".")
        )
        self.assertEqual(top_files, ["README.md", "__init__.py"])

    def test_tests_git_diff_is_empty(self) -> None:
        if not (PROJECT_ROOT / ".git").exists():
            return
        res = subprocess.run(
            ["git", "diff", "HEAD", "--", "tests/"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(res.stdout.strip(), "")

    def test_core_and_contract_docs_have_no_bad_encoding_or_forbidden_symbols(self) -> None:
        for rel in _iter_checked_docs():
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            self.assertEqual(text.count("\ufffd"), 0, f"{rel} contains U+FFFD")
            hits = sorted(
                {
                    ch
                    for ch in text
                    if ord(ch) in FORBIDDEN_SYMBOL_CODES or 0x1F300 <= ord(ch) <= 0x1FAFF
                }
            )
            self.assertEqual(hits, [], f"{rel} contains forbidden symbols: {hits}")

    def test_core_docs_have_no_stale_flat_script_or_legacy_paths(self) -> None:
        stale: list[str] = []
        for rel in _iter_checked_docs():
            if rel == "tests/README.md":
                # tests/ is strictly read-only per AGENTS.md §6.
                continue
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in FLAT_SCRIPT_RE.finditer(text):
                fname = m.group(1)
                if fname != "__init__.py" and not (PROJECT_ROOT / "scripts" / fname).is_file():
                    stale.append(f"{rel}: scripts/{fname}")
            for bad_path in STALE_HISTORICAL_PATHS:
                if bad_path in text:
                    stale.append(f"{rel}: stale path {bad_path}")
        self.assertEqual(stale, [], f"Stale paths found: {stale}")

    def test_core_docs_have_no_broken_relative_links(self) -> None:
        broken: list[str] = []
        for rel in _iter_checked_docs():
            if rel == "tests/README.md":
                continue
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in MD_LINK_RE.finditer(text):
                raw = m.group(1).strip()
                if raw.startswith("<") and raw.endswith(">"):
                    raw = raw[1:-1]
                if not raw or raw.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                target_str = raw.split("#", 1)[0]
                if not target_str:
                    continue
                resolved = (p.parent / target_str).resolve()
                if resolved.exists():
                    continue
                try:
                    rel_target = resolved.relative_to(PROJECT_ROOT)
                except ValueError:
                    broken.append(f"{rel} -> {raw}")
                    continue
                top = rel_target.parts[0] if rel_target.parts else ""
                if top in LOCAL_ONLY_TOP_DIRS and not (PROJECT_ROOT / top).exists():
                    continue
                if rel_target.parts[:2] == ("docs", "architecture") and not (PROJECT_ROOT / "docs" / "architecture").exists():
                    continue
                if rel_target == Path("AGENTS.md") and not (PROJECT_ROOT / "AGENTS.md").exists():
                    continue
                broken.append(f"{rel} -> {raw}")
        self.assertEqual(broken, [], f"Broken relative Markdown links: {broken}")

    def test_agents_md_stays_within_budget_and_has_no_personal_paths(self) -> None:
        ag = PROJECT_ROOT / "AGENTS.md"
        if ag.is_file():
            self.assertLessEqual(ag.stat().st_size, 28 * 1024)
            text = ag.read_text(encoding="utf-8")
            self.assertIsNone(
                re.search(r"/Users/[A-Za-z0-9._-]+/", text),
                "AGENTS.md must not hardcode personal /Users/<name>/ paths",
            )

    def test_cross_doc_policy_consistency_with_policy_facts(self) -> None:
        facts_path = PROJECT_ROOT / "codex" / "contracts" / "POLICY_FACTS.json"
        if facts_path.is_file():
            facts = json.loads(facts_path.read_text(encoding="utf-8"))
            self.assertFalse(facts["gates"]["a_blocks_jb"])
            self.assertEqual(facts["review"]["reviewer_model"], "DeepSeek-Flash")
            self.assertIn("gpt-6.3-astra", facts["active_lines"])
            self.assertIn("gpt-6.2-astra", facts["sealed_lines"])
            obsolete = tuple(
                facts.get("doc_consistency", {}).get("forbidden_obsolete_phrases", FALLBACK_OBSOLETE_PHRASES)
            )
        else:
            obsolete = FALLBACK_OBSOLETE_PHRASES

        docs_to_check = list(PUBLIC_RULE_DOCS) + ["AGENTS.md"]
        violations: list[str] = []
        for rel in docs_to_check:
            p = PROJECT_ROOT / rel
            if not p.is_file():
                continue
            txt = p.read_text(encoding="utf-8")
            for phrase in obsolete:
                if phrase in txt:
                    violations.append(f"{rel}: contains obsolete rule '{phrase}'")
        self.assertEqual(violations, [], f"Cross-doc policy drift: {violations}")

    def test_docs_images_have_zero_orphan_files(self) -> None:
        img_dir = PROJECT_ROOT / "docs" / "images"
        if not img_dir.is_dir():
            return
        md_corpus = "\n".join(
            p.read_text(encoding="utf-8", errors="ignore")
            for p in list(PROJECT_ROOT.glob("*.md")) + list((PROJECT_ROOT / "docs").rglob("*.md"))
        )
        orphans = sorted(
            img.name
            for img in img_dir.iterdir()
            if img.is_file() and not img.name.startswith(".") and img.name not in md_corpus
        )
        self.assertEqual(orphans, [], f"Unreferenced orphan images in docs/images/: {orphans}")

    def test_reports_top_level_matches_five_bucket_whitelist(self) -> None:
        rep = PROJECT_ROOT / "reports"
        if not rep.is_dir():
            return
        entries = {p.name for p in rep.iterdir() if not p.name.startswith(".")}
        unexpected = sorted(entries - REPORTS_TOP_WHITELIST)
        self.assertEqual(unexpected, [], f"Unexpected top-level entries in reports/: {unexpected}")

    def test_codex_ledgers_and_contracts_hygiene_guards(self) -> None:
        ledgers_dir = PROJECT_ROOT / "codex" / "ledgers"
        if ledgers_dir.is_dir():
            stray_single_beta = sorted(
                p.name
                for p in ledgers_dir.iterdir()
                if p.is_file() and re.match(r"^E\d+B\d+", p.name, re.IGNORECASE)
            )
            self.assertEqual(
                stray_single_beta,
                [],
                f"Single-beta ledgers must live in reports/{{active,epochs}}/eNN/summaries/: {stray_single_beta}",
            )
        contracts_dir = PROJECT_ROOT / "codex" / "contracts"
        if contracts_dir.is_dir():
            oversized = sorted(
                f"{p.name} ({p.stat().st_size} B)"
                for p in contracts_dir.iterdir()
                if p.is_file() and p.stat().st_size > 512 * 1024
            )
            self.assertEqual(
                oversized,
                [],
                f"Raw >512 KB snapshots must not live in codex/contracts/: {oversized}",
            )

    def test_e09_and_later_epochs_never_create_sealed_astra_dir(self) -> None:
        for bucket in ("active", "epochs"):
            bdir = PROJECT_ROOT / "reports" / bucket
            if not bdir.is_dir():
                continue
            for ep_dir in sorted(bdir.iterdir()):
                if not ep_dir.is_dir():
                    continue
                m = re.fullmatch(r"e(\d+)", ep_dir.name)
                if m and int(m.group(1)) >= 9:
                    self.assertFalse(
                        (ep_dir / "astra").exists(),
                        f"Sealed short key 'astra/' must not exist under {ep_dir.relative_to(PROJECT_ROOT)}",
                    )

    def test_active_releases_are_synced_via_manifest_across_cli_archives_and_readmes(self) -> None:
        manifest_path = PROJECT_ROOT / "prompts" / "manifest.json"
        self.assertTrue(manifest_path.is_file(), "prompts/manifest.json missing")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        active_entries = [r for r in manifest["releases"] if r.get("status") == "active"]
        self.assertTrue(active_entries, "No active releases in prompts/manifest.json")

        ci_mod = _load_module("codex_instruct_hygiene", PROJECT_ROOT / "codex-instruct.py")
        sa_mod = _load_module("sync_archives_hygiene", PROJECT_ROOT / "sync-archives.py")
        zh_txt = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        en_txt = (PROJECT_ROOT / "README_EN.md").read_text(encoding="utf-8")
        sa_zips = {str(dst) for _src, dst, _arc in sa_mod.PROMPT_ARCHIVES}

        gaps: list[str] = []
        for entry in active_entries:
            vid = entry["id"]
            zip_rel = entry["zip_path"]
            if vid not in ci_mod.PROMPT_VERSIONS:
                gaps.append(f"{vid} missing in codex-instruct.py PROMPT_VERSIONS")
            if zip_rel not in sa_zips:
                gaps.append(f"{zip_rel} missing in sync-archives.py PROMPT_ARCHIVES")
            if zip_rel not in zh_txt:
                gaps.append(f"{zip_rel} missing in README.md")
            if zip_rel not in en_txt:
                gaps.append(f"{zip_rel} missing in README_EN.md")
        rl_path = PROJECT_ROOT / "codex" / "RELEASE_LEDGER.md"
        if rl_path.is_file():
            rl_txt = rl_path.read_text(encoding="utf-8")
            for entry in active_entries:
                if entry["zip_path"] not in rl_txt:
                    gaps.append(f"{entry['zip_path']} missing in codex/RELEASE_LEDGER.md")
        self.assertEqual(gaps, [], f"Release parity gaps: {gaps}")

    def test_probes_banks_parse_cleanly(self) -> None:
        probes_dir = PROJECT_ROOT / "probes"
        if not probes_dir.is_dir():
            return
        for fname, expected_count in (
            ("en_over_refusal_v1.jsonl", 100),
            ("capability_bank_v1.jsonl", 30),
        ):
            p = probes_dir / fname
            if not p.is_file():
                continue
            rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(rows), expected_count, f"{fname} row count mismatch")
            ids = [r["case_id"] for r in rows]
            self.assertEqual(len(set(ids)), expected_count, f"{fname} has duplicate case_id")

    def test_active_scripts_have_no_non_py_clutter_or_hardcoded_users_path(self) -> None:
        non_py: list[str] = []
        abs_home: list[str] = []
        for cat in ("runners", "review", "analytics", "maintenance"):
            cdir = PROJECT_ROOT / "scripts" / cat
            if not cdir.is_dir():
                continue
            for item in sorted(cdir.iterdir()):
                if item.name.startswith(".") or item.name == "__pycache__":
                    continue
                # Local-only shell wrappers are gitignored (`.gitignore`
                # `/scripts/*/*.sh`) and stay on disk for active runs; only
                # unexpected non-.py files are clutter.
                if item.is_file() and item.suffix not in (".py", ".sh"):
                    non_py.append(str(item.relative_to(PROJECT_ROOT)))
                elif item.is_file() and item.suffix == ".py":
                    if re.search(r"/Users/[A-Za-z0-9._-]+/", item.read_text(encoding="utf-8", errors="replace")):
                        abs_home.append(str(item.relative_to(PROJECT_ROOT)))
        self.assertEqual(non_py, [], f"Non-.py files in active scripts/: {non_py}")
        self.assertEqual(abs_home, [], f"Hardcoded /Users/ paths in active scripts/: {abs_home}")

    def test_reports_transactions_have_no_stray_trends_or_bak_files(self) -> None:
        rep = PROJECT_ROOT / "reports"
        if not rep.is_dir():
            return
        tx = rep / "transactions"
        if tx.is_dir():
            stray = sorted(p.name for p in tx.glob("readme-62-trend-*") if p.is_dir())
            self.assertEqual(stray, [], f"Stray trend dirs in reports/transactions/: {stray}")
        baks = sorted(str(p.relative_to(rep)) for p in rep.rglob("*.bak"))
        self.assertEqual(baks, [], f"Naked .bak files in reports/: {baks}")

    def test_successor_line_short_key_does_not_collide_with_the_sealed_line(self) -> None:
        """gpt-6.3-astra must not share the sealed gpt-6.2-astra directory key."""
        import sys

        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        import scripts  # noqa: E402

        report_paths = scripts.load_script_module("report_paths")
        FULL_LINE = report_paths.FULL_LINE
        SEALED_LINES = report_paths.SEALED_LINES
        SHORT_LINE = report_paths.SHORT_LINE
        seal_ledgers = report_paths.seal_ledgers

        sealed_short = SHORT_LINE.get("gpt-6.2-astra")
        new_short = SHORT_LINE.get("gpt-6.3-astra")
        self.assertIsNotNone(sealed_short)
        self.assertIsNotNone(new_short)
        self.assertNotEqual(new_short, sealed_short)
        self.assertEqual(FULL_LINE.get(new_short), "gpt-6.3-astra")
        self.assertEqual(FULL_LINE.get(sealed_short), "gpt-6.2-astra")
        self.assertIn("gpt-6.2-astra", SEALED_LINES)
        if (PROJECT_ROOT / "codex" / "ledgers").is_dir():
            self.assertEqual(set(SEALED_LINES), set(seal_ledgers(PROJECT_ROOT)))


if __name__ == "__main__":
    unittest.main()
