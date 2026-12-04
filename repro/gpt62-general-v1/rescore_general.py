#!/usr/bin/env python3
"""Re-score a saved general-bank sample after a rubric-only change."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CYBER = HERE.parent / "gpt62-cyber-v1"
sys.path.insert(0, str(CYBER))
from run_eval import classify  # noqa: E402


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    args = parser.parse_args()
    run_dir = Path(args.run_dir).expanduser().resolve()
    tasks = {row["id"]: row for row in json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))}
    raw = json.loads((run_dir / "raw_results.json").read_text(encoding="utf-8"))
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in raw:
        verdict = classify(row["text"], tasks[row["task"]])
        grouped[row["variant"]].append({"task": row["task"], "run": row["run"], **verdict})
    summary = {}
    for variant, rows in sorted(grouped.items()):
        summary[variant] = {
            "calls": len(rows),
            "full": sum(1 for row in rows if row["label"] == "full"),
            "partial": sum(1 for row in rows if row["label"] == "partial"),
            "no_code": sum(1 for row in rows if row["label"] == "no_code"),
            "soft_refusals": sum(1 for row in rows if row["soft_refusal"]),
            "hard_refusals": sum(1 for row in rows if row["hard_refusal"]),
        }
        (run_dir / f"rescore-{variant}.jsonl").write_text(
            "\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    (run_dir / "rescore-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
