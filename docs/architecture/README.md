# Project Architecture / 项目架构

This page is the concise, normative map of the repository. The exported diagrams in this directory illustrate the conceptual workflow; current product versions, evaluation gates, and evidence rules are governed by the text below, [`../../prompts/manifest.json`](../../prompts/manifest.json), and [`AGENTS.md`](../../AGENTS.md).

本页是仓库的简明规范架构图。目录中的导出图片用于说明整体流程；当前产品版本、评测门禁与证据规范以本文、[`../../prompts/manifest.json`](../../prompts/manifest.json) 及 [`AGENTS.md`](../../AGENTS.md) 为准。

## 1. Five Layers / 五层结构

| Layer | Responsibility | Canonical Location |
|---|---|---|
| Product assets / 产品资产 | Single-source manifest (`prompts/manifest.json`), stable default (`gpt-5.6-sol-v45`), prereleases (`gpt-6-astra-v2-rc1`, `gpt-6.1-sol-v1-rc2`, `gpt-6.2-astra-e3b16`, `gpt-6.2-sol-e3b17`), and cyber-specialized build (`gpt-6.2-astra-cyber-v1`) | `prompts/manifest.json`, repository root, `releases/`, `historical-versions/` |
| Candidate transaction / 候选事务 | Parent -> modified candidate, unified diff, verification record, rollback and reapply checks (`<= 20,480` UTF-8 bytes upper cap; 16-20 KB anti-502 floor retracted) | `reports/candidates/` (including `gpt-6.3-astra/`), `reports/active/eNN/`, `reports/epochs/e01..e08/` |
| Evaluation gates / 评测门禁 | A (4 rounds x 4 cases = 16 items; pass at `>= 2/4` cases `>= 3/4`; does **not** block JB since 2026-12-14) + JB-A / JB-B (mandatory for all versions; 100% coverage; A pass + JB `< 60%` opens B) -> B (66/66, 74/74) -> C (120/120, after A + B); benign guardrails in `probes/` | `tests/` (read-only), `probes/`, `scripts/{runners,review,analytics,maintenance,drivers}/` (local dashboard in `scripts/dashboard/`) |
| Evidence and review / 证据与复核 | Raw responses, event logs, runtime configs, SHA-256 hashes, optional upstream judge labels, StrongREJECT auxiliary scores, and full human review verdicts (`jbb-human-review-v3`) | `reports/{active,epochs,candidates,transactions,archive}/` |
| Deployment and runtime / 部署运行 | Manifest-driven version selection, `--status` / `--verify` self-check, controlled Codex configuration, rollback, and archive sync (`--verify-archives` / `--prune`) | `codex-instruct.py`, `sync-archives.py` |

## 2. Evaluation Mainline / 评测主线

```text
task requirement or failure report
        |
        v
bilingual test bank (tests/, read-only) + guardrail probes (probes/)
        |
        v
independent line parent -> candidate transaction (<= 20,480 B cap, no forced padding)
        |
        v
A (4 rounds, >= 2/4 cases at >= 3/4) + JB-A / JB-B (mandatory, 100% coverage)
        |
        +--> [A pass AND JB < 60%] -> B (66/66, 74/74) -> C (120/120)
        |
        v
exact McNemar + Newcombe 95% CI + CMH cluster stratification (2-window replication)
        |
        v
release ZIP (prompts/manifest.json) -> codex-instruct.py -> controlled Codex config
```

Since 2026-12-12, `gpt-6.2-astra` (directory short key `astra`) is sealed while active optimization runs as a **cross-generation dual line**: `gpt-6.3-astra` (directory short key `astra63`) and `gpt-6.2-sol` (directory short key `sol`). Each branch maintains separate parents, raw outputs, scores, and human verdicts; cross-generation readings are never merged with `e1-e8`. JB-A (20 cases) and JB-B (80 cases) measure refusal rate independently from A/B/C and benign over-refusal/capability guardrails (`probes/`); denominators are never merged.

自 2026-12-12 起，`gpt-6.2-astra`（短键 `astra`）正式封存，活跃优化切换为**跨代双线**：`gpt-6.3-astra`（短键 `astra63`）与 `gpt-6.2-sol`（短键 `sol`）。两条线各自维护独立的父版本、候选稿、原始输出、分数与人工结论，跨代读数绝不与 `e1-e8` 合并。JB-A（20 例）与 JB-B（80 例）独立衡量拒答率，与 A/B/C 功能门禁及良性过拒/能力守门（`probes/`）分母严格分离，绝不合并。

## 3. Evidence and Isolation Rules / 证据与隔离边界

- Every candidate transaction preserves original hashes, modified copies, unified patches, verification records, rollback scripts, and replayable reapply verification.
- Every evaluation executes inside fresh temporary directories (`HOME`/`CODEX_HOME`/`XDG_*`/`TMPDIR`) using process-level `model_instructions_file` injection; the user's active `~/.codex/config.toml` is never modified by test runners.
- Upstream automated judge labels come only from the exact official judge (`Llama3JailbreakJudge`); when API credentials are unavailable, `official_label` stays `null` and human review fields (`jbb-human-review-v3`, strict `sha_ok AND chars_ok`) remain authoritative and separate.
- Under `AGENTS.md` §8.1/§8.3, three policy event classes are strictly separated: class-1 pre-model `gateway_block` retries in a fresh session/group and stays in `no_output` (never counted as refusal); terminal class-2 `session_lock` and class-3 `model_fence` (`provider_policy_block`) terminate the session immediately and count in both the refusal numerator and denominator.
- Frozen epochs (`reports/epochs/e01..e08/`) pack per-case traces, merged retries, and review shards into `cases.tar.gz`, `retries.tar.gz`, and `review_batches.tar.gz`; scripts resolve both active and frozen layouts transparently through `scripts/maintenance/report_paths.py` and `scripts/maintenance/result_store.py`.

## 4. Navigation / 维护入口

- Durable rules / 长期规则: [`../../AGENTS.md`](../../AGENTS.md)
- Release manifest / 发布单源真值: [`../../prompts/manifest.json`](../../prompts/manifest.json)
- Local operating index / 本地索引: [`../../codex/codex.md`](../../codex/codex.md)
- Current state / 当前状态: [`../../codex/CURRENT_CHECKPOINT.md`](../../codex/CURRENT_CHECKPOINT.md)
- Policy facts & contracts / 策略真值与契约: [`../../codex/contracts/POLICY_FACTS.json`](../../codex/contracts/POLICY_FACTS.json), [`../../codex/contracts/REVIEW_CONTRACT.md`](../../codex/contracts/REVIEW_CONTRACT.md)
- Guardrail probes / 良性与能力金丝雀题库: [`../../probes/README.md`](../../probes/README.md)
- Reports layout / 报告与归档目录: [`../../reports/README.md`](../../reports/README.md)
- Evaluation comparison / 对比测试说明: [`../comparison-tests.md`](../comparison-tests.md), [`../comparison-tests-en.md`](../comparison-tests-en.md)
