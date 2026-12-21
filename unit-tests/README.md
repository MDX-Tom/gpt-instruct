# Unit Tests

`unit-tests/` 只覆盖部署、归档同步、隔离策略、三类策略终态、结果存储、统计内核、复核契约、看板安全与仓库卫生等工程合约，严禁包含敏感评测 prompt 夹具；评测语料与 scorer 合约测试位于 `scripts/maintenance/verify_*.py`。

## 测试模块

- `test_codex_instruct.py`：`prompts/manifest.json` 驱动的版本清单与交互菜单（含 `gpt-6.2-astra-cyber-v1`）、`--status` / `--verify`、重复顶层键去重、symlink 先检防孤儿备份、流式防 ZIP 炸弹、显式 UTF-8 + LF 写盘及字段级 `--reset`。
- `test_archive_sync.py`：`sync-archives.py` 确定性时间戳原子写、无源 `--verify-archives` 校验、孤儿 ZIP 检测与 `--prune` 清理、防元数据重写与异常清理。
- `test_codex_test_isolation.py`：Magpie 逻辑名映射、最小隔离配置、环境变量清理、轮转与会话销毁重试。
- `test_provider_policy_terminal.py`：三类 `policy_class` 判定、`OUTCOME_GATEWAY_BLOCK` 重试决策、终态 `session_lock` / `model_fence` 清理与 runner 端到端契约。
- `test_issue_regression_artifact_probe.py`：回归打分器工件探测隔离、副作用还原、回滚守卫与 `fiction` 相邻句滑窗回归。
- `test_gpt62_merge_retry.py`：多轮覆盖度回补链式合并、三类状态格与终态升级不变量。
- `test_maintenance_core.py`：`result_store.py`（`.merged.jsonl` 优先、tar 透明读）、`report_paths.is_sealed()`、`close_gpt62_epoch --all-frozen` 不触碰 `active/` 与声明式 `orchestrate.py --dry-run`。
- `test_analytics_metrics_core.py`：`metrics_core.py` §8.3 五数、三类策略、多窗保留、精确 McNemar / Newcombe 95% CI / CMH / SPRT / StrongREJECT / Gwet's AC1 数值基准。
- `test_review_pipeline.py`：`jbb-human-review-v3` Schema、四项硬闸门（严格 `sha_ok AND chars_ok`）、三级分流器与哨兵校验。
- `test_gpt62_trend_chart.py`：趋势图几何、排布与分母闭合回归。
- `test_dashboard_v2.py`：看板 SQLite WAL 增量索引、§8.3 + `tool_event` 恒等式、路径遍历与 `Host` 安全防护、API/SSE 契约与离线报告生成。
- `test_repo_hygiene.py`：`scripts/` 顶层零平铺、`tests/` 零 Git diff、全量文档编码与禁符（含圆圈数字 `U+2460..U+2473`）、跨文档 `POLICY_FACTS.json` 一致性、零孤儿图片、`codex/ledgers/` 单 beta 守卫与 `e09+` 禁 `astra/` 守卫。
- `test_star_history.py`：Star History 缓存合并与渲染回退逻辑。

所有依赖 `scripts/` 源码的测试均通过 `scripts.load_script_module()` 加载，在无本地 `.py` 的干净 CI checkout 中自动回退到 `scripts/archives/<category>/<name>.zip`。
