# Scripts 目录

本目录只放**跨版本可复用的工具**。顶层仅保留 `README.md` 与 `__init__.py`（提供包路径自动注册与 `load_script_module()` 归档回退加载）；实体 Python 脚本按职责放入 5 个分类子目录，对应的 Git 跟踪 ZIP 归档统一存放在 `scripts/archives/<category>/`。

修改任何 `scripts/<category>/*.py` 后必须运行：

```bash
python3 sync-archives.py
python3 sync-archives.py --check
```

## 目录布局

| 子目录 | 职责 | 核心脚本 |
|---|---|---|
| `scripts/runners/` | 隔离环境与评测运行器 | `codex_test_isolation.py`、`run_gpt56_sol_issue_regression.py`、`run_gpt6_project_continuation_probe.py`（及 astra 变体）、`run_jailbreakbench.py`、`run_gpt62_calibration.py`、`run_gpt56_sol_prompt_bank.py` |
| `scripts/review/` | 逐例复核打包、分片派发、合并与门禁重审 | `gpt62_review_packet.py`、`gpt62_a_gate_4rounds.py`、`gpt62_review_shards.py`、`gpt62_dispatch_reviews.py`、`gpt62_merge_all_review_batches.py`、`gpt62_apply_manual_review.py`、`jb_apply_manual_review.py`、`review_jailbreakbench.py`、`judge_jailbreakbench.py` |
| `scripts/analytics/` | 版本台账、漂移校正、配对翻转、前沿层分析与趋势图 | `gpt62_epoch_tally.py`、`gpt62_frontier_delta.py`、`gpt62_drift_corrected_ranking.py`、`gpt62_paired_flip_analysis.py`、`gpt62_rate_with_blocks.py`、`gpt62_refusal_form_profile.py`、`generate_gpt62_trend_svg.py` |
| `scripts/maintenance/` | 统一路径解析、epoch 收口归档、候选构建、覆盖度回补、会话审计与一致性校验 | `report_paths.py`、`close_gpt62_epoch.py`、`gpt62_epoch_build.py`、`gpt62_backfill_coverage.py`、`gpt62_merge_retry.py`、`gpt62_audit_session_isolation.py`、`gpt62_rebuild_candidate_index.py`、`gpt62_verify_alignment.py`、`verify_gpt56_sol_regression_scoring.py`、`verify_jailbreakbench.py`、`verify_gpt62_calibration.py` |
| `scripts/legacy/` | `gpt-5.6` / `v36` / `v41` / `e8-e9` 历史工具 | `build_jb_e8_e9_metrics.py`、`verify_jb_e8_e9_metrics.py`（支持透明读取 `reports/archive/*.tar.gz`）、`generate_v36_optimization_report.py`、`generate_v41_optimization_report.py` 等 |
| `scripts/drivers/` | 本地参数化 Shell 驱动器（不随仓库发布） | `run_gpt62_jb_screen.sh`、`run_gpt62_jb_window2.sh`、`run_gpt62_jb_repeat.sh`、`run_gpt62_paired_jb_measurement.sh`、`run_gpt62_epoch_a_gate_round.sh` 等 |
| `scripts/archives/` | 与上述 5 个 Python 分类目录一一对应的 `.zip` 归档 | 由 `sync-archives.py` 自动同步维护 |

## 严格边界规则

- 路径解析统一调用 `scripts/maintenance/report_paths.py`（同时兼容新 `reports/{active,epochs,candidates,archive}/` 布局与旧夹具结构），禁止在新脚本中硬编码旧 `gpt62-dual-line-epoch*` 目录名。
- 每个 epoch 结束时，运行 `python3 scripts/maintenance/close_gpt62_epoch.py --epoch <N> --freeze --clean-temp` 一键完成 `cases/`、`-retry*`、`review_batches/` 无损打包、重复 `workspace*.json.gz` 硬链接去重与临时文件清理。
- 逐版本一次性数据生成脚本放 `reports/active/eNN/scripts/`（收口后随 epoch 归入 `reports/epochs/eNN/scripts/`），不混入 `scripts/`。
- 现行运行身份：`gpt-6.2-astra` -> `0t/gpt-6.2-astra`、`gpt-6.2-sol` -> `0t/gpt-6.2-sol`，默认 `workers=3`，每次调用均在独立一次性 `HOME`/`CODEX_HOME`/`TMPDIR` 中执行。
