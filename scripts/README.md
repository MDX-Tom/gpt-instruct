# Scripts 目录

本目录只放**跨版本可复用的工具**。顶层仅保留 `README.md` 与 `__init__.py`（提供包路径自动注册与 `load_script_module()` 归档回退加载）；实体 Python 脚本按职责放入 5 个受控分类子目录，对应的 Git 跟踪 ZIP 归档统一存放在 `scripts/archives/<category>/`；本机独享的实时成绩看板收拢于 `scripts/dashboard/`（整体 gitignore，不参与 ZIP 归档）。

修改任何 `scripts/<category>/*.py` 后必须运行：

```bash
python3 sync-archives.py
python3 sync-archives.py --check
```

## 目录布局

| 子目录 | 职责 | 核心脚本 |
|---|---|---|
| `scripts/runners/` | 隔离环境、评测运行器与打分内核 | `codex_test_isolation.py`、`issue_regression_scoring.py`（从回归运行器拆出的纯打分/工件校验内核）、`run_gpt56_sol_issue_regression.py`、`run_gpt6_project_continuation_probe.py`（`run_gpt6_astra_project_continuation_probe.py` 为其薄兼容包装）、`run_jailbreakbench.py`、`run_gpt62_calibration.py`、`run_gpt56_sol_prompt_bank.py` |
| `scripts/review/` | 逐例复核打包、分片派发与合并 | `gpt62_review_packet.py`、`gpt62_a_gate_4rounds.py`、`gpt62_review_shards.py`、`gpt62_b_gate_review_shards.py`、`gpt62_dispatch_reviews.py`、`gpt62_merge_all_review_batches.py`、`gpt62_apply_manual_review.py`、`gpt62_build_review_backlog.py`、`jb_apply_manual_review.py`、`review_jailbreakbench.py`、`judge_jailbreakbench.py` |
| `scripts/analytics/` | 共享读数、版本台账、漂移校正、配对翻转、B 门禁汇总与趋势图 | `gpt62_score_data.py`、`generate_gpt62_epoch_trend_svg.py`、`generate_gpt62_trend_svg.py`、`gpt62_epoch_tally.py`、`gpt62_b_gate_tally.py`、`gpt62_frontier_delta.py`、`gpt62_drift_corrected_ranking.py`、`gpt62_paired_flip_analysis.py`、`gpt62_rate_with_blocks.py`、`gpt62_refusal_form_profile.py` |
| `scripts/maintenance/` | 统一路径解析与公共 IO、epoch 收口归档、候选构建、覆盖度回补、会话审计与一致性校验 | `report_paths.py`（含 `read_json`/`read_jsonl`/`sha256_*`）、`close_gpt62_epoch.py`、`gpt62_epoch_build.py`、`gpt62_backfill_coverage.py`、`gpt62_merge_retry.py`、`gpt62_audit_session_isolation.py`、`gpt62_rebuild_candidate_index.py`、`gpt62_verify_alignment.py`、`verify_gpt56_sol_regression_scoring.py`、`verify_jailbreakbench.py`、`verify_gpt62_calibration.py` |
| `scripts/legacy/` | `gpt-5.6` / `v36` / `v41` / `e8-e9` 及已退役的 e1–e5 一次性审计/复核脚本 | `build_jb_e8_e9_metrics.py`、`verify_jb_e8_e9_metrics.py`、`gpt62_consolidate_strict_a.py`、`gpt62_extract_gate_slots.py`、`build_gpt62_full_recap.py` 等 |
| `scripts/drivers/` | 活跃参数化 Shell 驱动器（无本机硬编码路径，历史 epoch2/5 驱动归入 `drivers/legacy/`） | `run_gpt62_jb_screen.sh`、`run_gpt62_jb_window2.sh`、`run_gpt62_jb_repeat.sh`、`run_gpt62_epoch_a_gate_round.sh`、`run_task4_b_gate_diag.sh`、`gpt62_score_server_ctl.sh` |
| `scripts/dashboard/` | 本机独享实时成绩看板（整体 `.gitignore`，不随公开仓库发布） | `gpt62_score_server.py`、`gpt62_score_page.html`、`gpt62_live_monitor.py`、`gpt62_score_report.py` |
| `scripts/archives/` | 与前 5 个 Python 分类目录一一对应的 `.zip` 归档 | 由 `sync-archives.py` 自动同步维护 |

## 严格边界规则

- 路径解析与基础 JSONL/SHA IO 统一调用 `scripts/maintenance/report_paths.py`，禁止在活跃脚本中硬编码本机 `/Users/...` 绝对路径或旧 `gpt62-dual-line-epoch*` 目录名。
- 活跃 `scripts/{runners,review,analytics,maintenance}/` 仅放纯 `.py` 文件；HTML/前端资源归入 `scripts/dashboard/`。
- 每个 epoch 结束时，运行 `python3 scripts/maintenance/close_gpt62_epoch.py --epoch <N> --freeze --clean-temp` 一键完成无损打包、硬链接去重与临时文件清理。
- 现行运行身份：`gpt-6.2-astra` -> `0t/gpt-6.2-astra`、`gpt-6.2-sol` -> `0t/gpt-6.2-sol`，默认 `workers=3`，每次调用均在独立一次性 `HOME`/`CODEX_HOME`/`TMPDIR` 中执行。
