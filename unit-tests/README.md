# Unit Tests

`unit-tests/` 只覆盖部署、归档同步、隔离策略、会话卫生、趋势图几何与仓库卫生等工程合约，严禁包含敏感评测 prompt 夹具；评测语料与 scorer 合约测试位于 `scripts/maintenance/verify_*.py`。

## 测试模块

- `test_codex_instruct.py`：`codex-instruct.py` 版本清单、CLI 部署、交互式菜单、字段级 `--reset` 与回滚快照。
- `test_archive_sync.py`：`sync-archives.py` 原子写、防元数据重写与异常清理。
- `test_codex_test_isolation.py`：Magpie 逻辑名映射、最小隔离配置、环境变量清理与会话销毁重试。
- `test_provider_policy_terminal.py`：provider 策略拦截终态判定、HTTP 404 固定内容拒绝、cyber/bio 标记覆盖与终态清理（已合并原 `test_provider_content_rejection.py` 与 `test_session_hygiene.py`）。
- `test_gpt62_merge_retry.py`：多轮覆盖度回补链式合并与终态升级不变量。
- `test_gpt62_trend_chart.py`：gpt-6.2 趋势图几何与排布回归。
- `test_repo_hygiene.py`：`scripts/` 顶层零平铺、`tests/` 零 Git diff、核心文档编码与禁用装饰符号拦截。
- `test_star_history.py`：Star History 缓存合并与渲染回退逻辑。

所有依赖 `scripts/` 源码的测试均通过 `scripts.load_script_module()` 加载，在无本地 `.py` 的干净 CI checkout 中自动回退到 `scripts/archives/<category>/<name>.zip`。
