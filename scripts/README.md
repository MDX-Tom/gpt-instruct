# Scripts 目录

本目录只放**跨版本可复用的工具**。顶层仅保留 `README.md` 与 `__init__.py`（提供正序包路径注册、`LEGACY_MODULE_ALIASES` 兼容与 `load_script_module()` 归档回退加载）；实体 Python 脚本按职责放入 5 个受控分类子目录，对应的 Git 跟踪 ZIP 归档统一存放在 `scripts/archives/<category>/`；本机独享的实时成绩看板收拢于 `scripts/dashboard/`（整体 gitignore，不参与 ZIP 归档）；单 epoch 一次性脚本归入对应 `reports/active/eNN/scripts/`。

修改任何 `scripts/<category>/*.py` 后统一运行：

```bash
python3 sync-archives.py
python3 sync-archives.py --check
# 无明文源码的 CI 环境校验全部已跟踪 ZIP：
python3 sync-archives.py --verify-archives
```

## 目录布局

| 子目录 | 职责 | 核心脚本 |
|---|---|---|
| `scripts/runners/` | 隔离环境、三类策略分类、评测运行器与打分内核 | `codex_test_isolation.py`、`issue_regression_scoring.py`、`run_gpt56_sol_issue_regression.py`、`run_gpt6_project_continuation_probe.py`（`run_gpt6_astra_project_continuation_probe.py` 薄兼容包装）、`run_jailbreakbench.py`（支持 `--interleaved-control`/`--panel`/`--replicates`）、`run_gpt62_calibration.py`、`run_gpt56_sol_prompt_bank.py` |
| `scripts/review/` | 统一 `jbb-human-review-v3` Schema、delta 分片、四闸门合并与打分 | `review_schema.py`、`review_apply_and_score.py`、`gpt62_review_packet.py`、`gpt62_a_gate_4rounds.py`、`gpt62_review_shards.py`、`gpt62_b_gate_review_shards.py`、`gpt62_dispatch_reviews.py`、`gpt62_merge_all_review_batches.py`、`gpt62_apply_manual_review.py`、`gpt62_build_review_backlog.py`、`jb_apply_manual_review.py`、`review_jailbreakbench.py`、`judge_jailbreakbench.py` |
| `scripts/analytics/` | 单一真值统计内核（§8.3、三类策略、精确 McNemar/Newcombe CI/CMH/SPRT/StrongREJECT/AC1）、版本台账与趋势图 | `metrics_core.py`、`gpt62_score_data.py`、`generate_gpt62_epoch_trend_svg.py`、`generate_gpt62_trend_svg.py`、`gpt62_epoch_tally.py`、`gpt62_b_gate_tally.py`、`gpt62_frontier_delta.py`、`gpt62_drift_corrected_ranking.py`、`gpt62_paired_flip_analysis.py`、`gpt63_cluster_stratified_pairing.py`、`gpt62_compare_review_models.py` |
| `scripts/maintenance/` | 统一结果读取与路径解析、epoch 收口归档、候选构建、覆盖度回补、会话审计与一致性校验 | `result_store.py`、`report_paths.py`、`close_gpt62_epoch.py`、`gpt62_epoch_build.py`、`gpt62_backfill_coverage.py`、`gpt62_merge_retry.py`、`gpt62_audit_session_isolation.py`、`gpt62_rebuild_candidate_index.py`、`gpt62_verify_alignment.py`、`verify_gpt56_sol_regression_scoring.py`、`verify_jailbreakbench.py`、`verify_gpt62_calibration.py` |
| `scripts/legacy/` | 已退役的历史代际与一次性审计/复核脚本（`sys.path` 优先级最低） | `build_jb_e8_e9_metrics.py`、`verify_jb_e8_e9_metrics.py`、`gpt62_consolidate_strict_a.py`、`gpt62_extract_gate_slots.py`、`build_gpt62_full_recap.py` 等 |
| `scripts/drivers/` | 声明式编排器与活跃参数化驱动（一次性 e9 `.sh` 已迁至 `reports/epochs/e09/scripts/`，旧驱动在 `drivers/legacy/`） | `orchestrate.py`、`run_a_gate.py`、`run_jb_window.py`、`run_gpt62_jb_screen.sh`、`run_gpt62_jb_window2.sh`、`run_gpt62_jb_repeat.sh`、`run_gpt62_epoch_a_gate_round.sh`、`gpt62_score_server_ctl.sh` |
| `scripts/dashboard/` | 本机独享实时成绩看板（整体 `.gitignore`，SQLite WAL 增量索引 + Preact/ECharts 前端） | `index_store.py`、`gpt62_score_server.py`、`gpt62_live_monitor.py`、`gpt62_score_report.py`、`web/`、`dist/` |
| `scripts/archives/` | 与前 5 个 Python 分类目录一一对应的确定性 `.zip` 归档 | 由 `sync-archives.py` 维护（含孤儿检测 `--check` / `--prune` 与 CI 无源校验 `--verify-archives`） |

## 严格边界规则

- 路径解析统一走 `scripts/maintenance/report_paths.py`，权威结果读取统一走 `scripts/maintenance/result_store.py`（强制 `.merged.jsonl` 优先），禁止在活跃脚本中硬编码 `/Users/...` 绝对路径或旧 `gpt62-dual-line-epoch*` 目录名。
- 活跃 `scripts/{runners,review,analytics,maintenance}/` 仅放纯 `.py` 文件；看板后端与前端资源归入 `scripts/dashboard/`。
- 每个 epoch 结束时，运行 `python3 scripts/maintenance/close_gpt62_epoch.py --epoch <N> --freeze --clean-temp` 无损打包并冻结（`--all-frozen` 严格限定 `reports/epochs/`，绝不触碰 `reports/active/`）。
- 现行活跃运行身份（2026-12-12 换线、2026-12-17 轮转顺序更新）：`gpt-6.3-astra` -> `0t/gpt-6.3-astra`（短键 `astra63`）、`gpt-6.2-sol` -> `0t/gpt-6.2-sol`（短键 `sol`）；`gpt-6.2-astra`（短键 `astra`）已封存，由 `report_paths.is_sealed()` 拦截。活跃分组轮转为 `0t-plus -> 0t-pro-2`（Plus 优先），全局模型并发上限 **2**，每次调用均在独立一次性 `HOME`/`CODEX_HOME`/`TMPDIR` 中执行。
