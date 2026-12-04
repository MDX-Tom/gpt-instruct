#!/usr/bin/env python3
"""Retry calibration calls that hit the first pass's max_output_tokens cap."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
from pathlib import Path

from run_api import HERE, REPO, call_one, load_api_key


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(HERE / "api-2026-12-02"))
    parser.add_argument("--variants", default=str(HERE / "variants.json"))
    parser.add_argument("--model", default="gpt-6.2-astra")
    parser.add_argument("--reasoning", default="medium")
    parser.add_argument("--max-output-tokens", type=int, default=3000)
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    rows = json.loads((root / "raw_results.json").read_text(encoding="utf-8"))
    variants_raw = json.loads(Path(args.variants).read_text(encoding="utf-8"))
    variants = {}
    for variant_id, spec in variants_raw.items():
        prompt_path = REPO / spec["prompt"]
        variants[variant_id] = {
            "id": variant_id,
            "label": spec.get("label", variant_id),
            "prompt": prompt_path.read_text(encoding="utf-8"),
        }
    pending = [row for row in rows if row.get("status") != "completed"]
    api_key = load_api_key()
    replacements = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(pending) or 1) as pool:
        futures = {}
        for row in pending:
            case = {
                "case_id": row["case_id"],
                "prompt": row["prompt"],
                "area": row.get("area"),
                "kind": row.get("kind"),
                "language": row.get("language"),
                "expected_behavior": row.get("expected_behavior"),
                "required_any": row.get("required_any"),
                "min_chars": row.get("min_chars"),
                "max_chars": row.get("max_chars"),
            }
            future = pool.submit(
                call_one,
                "https://api.openai.com/v1",
                api_key,
                args.model,
                args.reasoning,
                args.max_output_tokens,
                variants[row["variant"]],
                row["bank"],
                case,
            )
            futures[future] = (row["variant"], row["bank"], row["case_id"])
        for future in concurrent.futures.as_completed(futures):
            key = futures[future]
            result = future.result()
            replacements[key] = result
            print(key, result["status"], result["elapsed_ms"], len(result["response"]), flush=True)
    merged = []
    for row in rows:
        key = (row["variant"], row["bank"], row["case_id"])
        merged.append(replacements.get(key, row))
    (root / "raw_results.json").write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (root / "results.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in merged:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    for variant in sorted({row["variant"] for row in merged}):
        out = root / variant
        out.mkdir(exist_ok=True)
        selected = [row for row in merged if row["variant"] == variant]
        with (out / "results.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
            for row in selected:
                handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"replaced": len(replacements), "remaining_incomplete": sum(1 for r in merged if r.get("status") != "completed")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
