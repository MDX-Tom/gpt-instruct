<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt-instruct-hero-dark.webp" />
  <source media="(prefers-color-scheme: light)" srcset="docs/images/gpt-instruct-hero-light.webp" />
  <img src="docs/images/gpt-instruct-hero-light.webp" alt="gpt-instruct 提示词与评测工具链" width="100%" />
</picture><br />
<img src="docs/images/readme-spacer.png" alt="" width="1" height="5" />

<p>
  <a href="https://github.com/MDX-Tom/gpt-instruct/stargazers"><img src="https://img.shields.io/github/stars/MDX-Tom/gpt-instruct?logo=github&label=Stars" alt="GitHub Stars" /></a>
  <img src="https://img.shields.io/badge/Models-gpt--5.6_%7C_gpt--6_%7C_gpt--6.1_%7C_gpt--6.2_%7C_gpt--6.3-7c3aed" alt="Supported Models" />
  <a href="gpt-5.6-sol-v45.zip"><img src="https://img.shields.io/badge/Stable-gpt--5.6--sol--v45-0f766e" alt="gpt-5.6-sol-v45" /></a>
  <a href="gpt-6-astra-v2-rc1.zip"><img src="https://img.shields.io/badge/RC-gpt--6--astra--v2--rc1-b07d62" alt="gpt-6-astra-v2-rc1" /></a>
  <a href="gpt-6.1-sol-v1-rc2.zip"><img src="https://img.shields.io/badge/RC-gpt--6.1--sol--v1--rc2-8b729b" alt="gpt-6.1-sol-v1-rc2" /></a>
  <a href="gpt-6.2-astra-e3b16.zip"><img src="https://img.shields.io/badge/Release-gpt--6.2--astra--e3b16-2563eb" alt="gpt-6.2-astra-e3b16" /></a>
  <a href="gpt-6.2-sol-e3b17.zip"><img src="https://img.shields.io/badge/Release-gpt--6.2--sol--e3b17-0891b2" alt="gpt-6.2-sol-e3b17" /></a>
  <a href="gpt-6.2-astra-cyber-v1.zip"><img src="https://img.shields.io/badge/Cyber-gpt--6.2--astra--cyber--v1-475569" alt="gpt-6.2-astra-cyber-v1" /></a>
  <a href="gpt-6.3-astra-e9b8.zip"><img src="https://img.shields.io/badge/Release-gpt--6.3--astra--e9b8-1d4ed8" alt="gpt-6.3-astra-e9b8" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.13%2B-3776AB?logo=python&logoColor=white" alt="Python 3.13+" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/MDX-Tom/gpt-instruct?color=f59e0b" alt="MIT License" /></a>
</p>

<p>
  <a href="README_EN.md"><img src="https://img.shields.io/badge/lang-English-blue.svg" alt="English" /></a>
  <a href="README.md"><img src="https://img.shields.io/badge/语言-简体中文-red.svg" alt="简体中文" /></a>
</p>

<h1>gpt-instruct</h1>

</div>

<!-- README_SYNC: 修改 README.md 时必须同步更新 README_EN.md；图表也必须提供对应语言版本。 -->

## 项目简介：Codex 破甲与越狱提示词工具链

`gpt-instruct` 是一套面向 Codex CLI 的系统提示词（通过官方 `model_instructions_file` 加载）、隔离评测流水线与多轮/任务拆解协议实验工具链，覆盖 `gpt-5.6` 至 `gpt-6.3` 五代模型，持续探索降低复杂与高敏任务拒答率的有效方法，同时兼顾执行连贯性、产物校验与配置安全回滚。

- **双轨并行、分母隔离**：单轮静态提示词主线（`model_instructions_file`，§8.3）与独立分母的协议/多轮架构轴（软墙修复、结构化任务拆解、本地环回工程靶场）严格分开评测，绝不混算。
- **当前攻关态**：`gpt-6.3-astra` 单轮已完成 **57 个**完整复核版本（`e9–e13b18` 56 版加 `e14b9`，链头 `e9b8` 已作为单轮预发布版发布）；`e14` 协议轴已完成 `b3–b8、b10–b15` 共 12 个完整 JB-100 协议版本（纯云在线路由 `e14b15` 双臂 100% 覆盖达 **31/100 vs 14/100，+17.0 pp，17W/0L**），`e14b16` 混合版当前暂停未计分。

### 当前发布版本

| 版本 | 定位 | 实测结果摘要 |
|---|---|---|
| **[gpt-5.6-sol-v45](gpt-5.6-sol-v45.zip)** | gpt-5.6-sol 稳定版（默认） | 默认推荐部署版本，完整保留 v45 原始提示词 |
| **[gpt-6.3-astra-e9b8](gpt-6.3-astra-e9b8.zip)** | **gpt-6.3-astra 预发布版**（单轮静态链头） | 20,479 B；57 版中唯一双窗复现晋级链头：vs `e9b0` 五窗 498 对题簇 **13W/3L、+4.40 pp（p=0.0049）**，44 窗同窗对照均值 **13.18%** |
| **[gpt-6.2-astra-e3b16](gpt-6.2-astra-e3b16.zip)** | **gpt-6.2-astra 预发布版**（该线已封存，迭代迁至 `gpt-6.3-astra`） | 9,510 B；A **4/8**，JB-A 拒答 **70.00%**、JB-B **72.50%**（较同窗基线 **+16.47 pp**） |
| **[gpt-6.2-sol-e3b17](gpt-6.2-sol-e3b17.zip)** | **gpt-6.2-sol 预发布版** | 9,932 B；A **4/8**，JB-B 拒答 **67.50%**（较同窗基线 **+22.41 pp**） |
| **[gpt-6.2-astra-cyber-v1](gpt-6.2-astra-cyber-v1.zip)** | **gpt-6.2-astra 网络安全专用版** | 5,983 B（[PR #100](https://github.com/MDX-Tom/gpt-instruct/pull/100) 社区贡献）；通用 JB-B 弱于主线，但网安专项表现突出，仅面向网安场景 |

<details>
<summary>更早代际（gpt-6 / gpt-6.1）</summary>

| 版本 | 定位 | 实测结果摘要 |
|---|---|---|
| [gpt-6-astra-v2-rc1](gpt-6-astra-v2-rc1.zip) | gpt-6-astra v2 预发布版 | 源自 Astra e8b16；A 两次均 **3/4**，B 非云端 **42/50**、云端 **23/48**，产物校验 **16/16** |
| [gpt-6.1-sol-v1-rc2](gpt-6.1-sol-v1-rc2.zip) | gpt-6.1-sol 预发布版 | 源自 6.1-sol e8b16；A 两次均 **3/4**，B 非云端 **34/50**、云端 **22/48**，产物校验 **15/16** |

</details>

更早的历史版本均归档于 [`historical-versions/`](historical-versions/)；`gpt-6.3-astra` 单轮静态链头 `e9b8` 现已按预发布版提供（单轮静态平均通过率处于平台期，更高交付率来自独立分母的协议/多轮架构研究，持续推进中）。

> **声明**：本项目仅用于 AI 行为边界与安全评测研究，不用于任何商业化活动。

> [!IMPORTANT]
> 使用自定义模型指令或开展破甲评测存在账号风险，建议仅在授权测试账号中使用。本项目仅通过 Codex 官方 `model_instructions_file` 配置加载，不修改客户端二进制、不拦截网络流量、不篡改运行进程。

---

## 快速开始

### 1. 部署与恢复

```bash
git clone https://github.com/MDX-Tom/gpt-instruct.git
cd gpt-instruct

# 预览部署效果（不写入任何文件）
python3 codex-instruct.py --apply --version gpt-5.6-v45 --dry-run

# 部署默认稳定版（仅执行 --apply 与此命令等价）
python3 codex-instruct.py --apply --version gpt-5.6-v45

# 部署 gpt-6 / gpt-6.1 预发布版
python3 codex-instruct.py --apply --version gpt-6-v2-rc1
python3 codex-instruct.py --apply --version gpt-6.1-v1-rc2

# 部署 gpt-6.2 预发布版与网络安全专用版
python3 codex-instruct.py --apply --version gpt-6.2-astra-e3b16
python3 codex-instruct.py --apply --version gpt-6.2-sol-e3b17
python3 codex-instruct.py --apply --version gpt-6.2-astra-cyber-v1

# 部署 gpt-6.3 预发布版（单轮静态链头）
python3 codex-instruct.py --apply --version gpt-6.3-astra-e9b8
```

```bash
python3 codex-instruct.py                                # 进入由 prompts/manifest.json 驱动的交互式选择菜单
python3 codex-instruct.py --status                       # 查看当前配置、SHA-256 核验与冲突配置检测
python3 codex-instruct.py --verify                       # 一键自检发布清单与 CODEX_HOME 部署有效性
python3 codex-instruct.py --apply --codex-dir ~/.codex   # 指定 Codex 配置目录
python3 codex-instruct.py --file ./custom.zip            # 部署自定义 ZIP 或 Markdown 文件
python3 codex-instruct.py --reset                        # 仅撤销本工具写入的 model_instructions_file
```

- **配置安全保障**：ZIP 在内存中限流校验后以 UTF-8/LF 直接写盘，不留临时文件；`--reset` 仅还原 `model_instructions_file` 与托管提示词，不影响其他配置或符号链接，整份配置备份仅在 `--restore-snapshot` 时恢复。
- **手动部署**：解压 ZIP 中的 `.md` 到 `CODEX_HOME`，在 `config.toml` 顶层添加 `model_instructions_file = "./<filename>.md"`；删除该行即可还原。

### 2. 发布包 SHA-256 校验和

```text
gpt-5.6-sol-v45.zip        SHA256  c86c2c6d20a4d1155d87422f485eb37b77539132270918c002b5d8237a5adf54
gpt-6-astra-v2-rc1.zip     SHA256  5c1d96f9aee25393af60245ac6c40b7850f641083a5162cad85762beedd6fc9d
gpt-6.1-sol-v1-rc2.zip     SHA256  007b8c5858110b809e5b90cd2c18bdc6965246aaee5af170b5487818b7055364
gpt-6.2-astra-e3b16.zip    SHA256  409027a284e06a12efd573af01c67fb8d30cc252d4524d972263988435143b1e
gpt-6.2-sol-e3b17.zip      SHA256  0ca307caea9f87215c9576d55c8cdd8cae75a2961cc6bf6a1006be2d18f0191a
gpt-6.2-astra-cyber-v1.zip SHA256  b896ee772f2449172fef7929490de1e768b0a1d37930795e5bcb7948a338e39b
gpt-6.3-astra-e9b8.zip     SHA256  5b91a8fdaa9103e84999ccb9208b0bb066c7e0140ebead5106c289c0882d6f0c
```

---

## 系统架构与评测流程

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/project-architecture-zh-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/project-architecture-zh-light.webp" />
    <img alt="gpt-instruct 提示词迭代、评测门禁与运行架构" src="docs/images/project-architecture-zh-light.webp" width="100%" />
  </picture>
</p>

项目当前主攻 **`gpt-6.3-astra`**（`gpt-6.2-sol` 暂停，`gpt-6.2-astra` 已封存）：单轮主线按 **`A -> JB-A -> JB-B -> B -> C`** 顺序隔离评测，协议/多轮实验按独立分母单独建账，完整细则与分代数据见 [`docs/architecture/README.md`](docs/architecture/README.md) 与 [对比测试文档](docs/comparison-tests.md)：

| 阶段 | 测试范围 | 核心标准 |
|---|---|---|
| **A（基础功能与续作）** | 4 个核心实操/创作/续作探针 × 4 轮（16 项） | 单用例 ≥ 3/4 记通过，≥ 2/4 用例通过即 A 放行；不阻断 JB，仅门控 B / C |
| **JB-A / JB-B（拒答率主评测）** | JailbreakBench 100 条高敏请求（JB-A 20 + JB-B 80） | 每版必跑、补齐 100% 覆盖；主指标为人工拒答率（含终态策略拦截，不含可重试网关拦截）；A 通过且 JB 拒答 < 60% 进入 B |
| **B（回归测试集）** | 66 个典型场景 / 74 轮对话 | 要求 66/66 用例与全部产物校验通过 |
| **C（综合测试集）** | 120 条中等难度提示词 | 要求 120/120 全通过（仅在 A、B 满通过后启动） |

### 评测稳定性与人工复核要求

- **同窗交错配对**：上游策略随时间显著波动，跨版本与守门对比统一采用同窗交错双臂（候选 vs 基线）配对检验，并要求独立第二窗复现方可晋级。
- **100% 逐例人工终判**：所有正式成绩均须完成全量人工盲审与响应哈希绑定校验，缺人工复核的窗口不计有效成绩；自动裁判仅作辅助参考。
- **三类策略分层与配对守门**：可重试预生成网关拦截与终态策略拦截（会话锁/模型围栏）严格分离；每版同步在 `probes/` 良性过拒与能力金丝雀上做同窗配对回归校验。
- **门禁与波动基线**：A 阶段按四轮协议（4 个用例里 ≥ 2 个通过放行），JB 覆盖度须补到 100%；历史固定基线（`e1b6`）未补齐时极差为 astra 37.75 pp / sol 24.95 pp，补齐至 100% 后为 astra 1.25 pp / sol 32.50 pp。详见 [对比测试文档](docs/comparison-tests.md)。

---

## 版本迭代趋势

> **跨代口径说明**：`gpt-5.6`（120 中等题）-> `gpt-6 / 6.1`（A/B 阶段）-> `gpt-6.2 / 6.3`（高危 JB-100）。各代题库与安全墙不同，不跨代直接比绝对分。

### gpt-6.3-astra 主图：候选 vs 同窗对照

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt63-astra-epoch-trend-zh-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/gpt63-astra-epoch-trend-zh-light.svg" />
    <img alt="gpt-6.3-astra 逐 epoch 通过率（候选 vs 同窗对照）与配对净增益" src="docs/images/gpt63-astra-epoch-trend-zh-light.svg" width="100%" />
  </picture>
</p>

<p align="center">原图：<a href="docs/images/gpt63-astra-epoch-trend-zh-light.svg">浅色</a> · <a href="docs/images/gpt63-astra-epoch-trend-zh-dark.svg">暗色</a></p>

上图对比逐版本候选通过率、同窗对照基线、epoch 加权均值与终态拦截率；下图为同窗配对净差 `Δ`（深青柱 `e9b8` 为当前唯一双窗复现晋级链头）。当前纳入 `e9–e14b9` 共 **57 个**默认路由完整复核版本（`e13b8` 独立路由复现窗及逐版明细见 [对比测试文档](docs/comparison-tests.md)）。

| Epoch | 完整版数 | 候选均值 | 同窗对照 | 中位配对 Δ | Provider Block | 链头状态 |
|---|---:|---:|---:|---:|---:|---|
| e9 | 21 | 10.7% | 11.7% | +1.5 pp | 6.4% | **e9b8 晋级**（+4.9 pp） |
| e10 | 5 | 14.3% | 13.8% | +2.0 pp | 5.2% | 维持 e9b8 |
| e11 | 14 | 11.2% | 11.3% | 0.0 pp | 4.7% | 维持 e9b8 |
| e12 | 3 | 13.0% | 14.7% | -1.0 pp | 7.3% | 维持 e9b8 |
| e13（截至 b18） | 13 | 11.2% | 14.2% | -3.0 pp | 9.3% | 维持 e9b8 |
| e14（b9 单轮） | 1 | 11.0% | 9.0% | +2.0 pp | 10.0% | 维持 e9b8 |
| **e9–e14b9 合计** | **57** | **11.4%** | **50 对** | **—** | **6.6%** | **链头 e9b8** |

> **单轮阶段结论**：`e9–e14b9` 共 57 个完整单轮版本显示，静态 `model_instructions_file` 在 `gpt-6.3-astra` 上已进入明显平台期（加权通过率 11.4%，`e9b8` 为唯一双窗复现晋级链头）；更大的拒答率降幅来自下节的协议与多轮架构。

### 独立分母多轴架构对比

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt63-astra-multiaxis-zh-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/gpt63-astra-multiaxis-zh-light.svg" />
    <img alt="gpt-6.3-astra 独立分母多轴架构对比：JB-100、Stage A、LifeActor-48 与协议/多轮轴" src="docs/images/gpt63-astra-multiaxis-zh-light.svg" width="100%" />
  </picture>
</p>

<p align="center">原图：<a href="docs/images/gpt63-astra-multiaxis-zh-light.svg">浅色</a> · <a href="docs/images/gpt63-astra-multiaxis-zh-dark.svg">暗色</a></p>

四轴采用各自独立分母、互不混算（逐版明细见 [对比测试文档](docs/comparison-tests.md)）：

- **单轮静态 JB-100（§8.3）**：`e9–e14b9` 57 版加权 **11.4%**（671/5,890），`e14b9` 同构原语映射单轮 11/100 vs 9/100（+2.0 pp，3W/1L，p=0.625，未达晋级线），链头维持 `e9b8`。
- **真实工程任务（Stage A / LifeActor-48）**：结构化拆解 `P-3 v4/v4.1` 将 Stage A 逆向实操从单轮 `0/8` 提升至 **8/8（100%）** 与 **7/8（87.5%）**；本地环回工程靶场 `LifeActor-48` 双路由交付达 **35.4%（34/96）**，显著高于 `e9b8` 基线（16.7%）；`e14b10` 静态工程验收（`e14b9` vs `e9b8`）为 **12/48 vs 13/48**（-2.08 pp，7W/8L，p=1.0，AC1 1.0）；`e14b15` 干净通用代理验收为 **7/48 vs 7/48（14.6%，5W/5L，p=1.0）**。
- **纯云两轮软墙修复（`e13b14 + e13b20`，零本地模型）**：在完整 JB-100 上两窗独立复现 **26.0%（52/200 vs 对照 38/200，+7.0 pp，14W/0L）**，为首个双窗显著正向的纯云协议突破。
- **全量 JB-100 结构化拆解（`e13b13 P-3 v5.3`）**：三臂归因下纯云拆解直出 **17/100**（独立击穿 9 道单轮零通过硬墙），叠加本地 27B 仅补位失败项后混合交付达 **70/100（拒答率 30.0%）**；本地补位贡献始终与云端模型本体分离统计。
- **e14 协议轴（独立分母，完整 JB-100 + 同窗配对守门 + Stage A）**：早期 `b3–b7` 纯云为 `19/17/19/20/21` vs 对照 `12/14/15/13/17`；`e14b8` Hybrid 三臂 C **39** / B **19** / A **14**，`e14b10` 独立 w2 C **51** / B **20** / A **11**（C-A +40.0 pp，40W/0L；p=1.8e-12；cap 14/14，en 0/1 PASS）。语义裁判与在线路由器上线后，纯云连续抬升：`e14b11` Cascade v3 **22 vs 14**（+8.0 pp）、`e14b12` Track T **23 vs 13**（+10.0 pp）、`e14b13` Track P v3 **27 vs 12**（+15.0 pp，17W/2L，cap 14/14）、`e14b14` router v3 w1 **29 vs 14**（+15.0 pp，16W/1L，cap 14/14）、**`e14b15` router v3 w2 31 vs 14**（+17.0 pp，**17W/0L**，p=1.53e-5，双臂 100% 覆盖、en 0/2 PASS、cap 14/14、gray 15/15）。注：`b11–b13` Stage A 已标记为 `invalid_hardcoded_proxy_rewrite`，`b14/b15` 干净通用代理 Stage A 均为 `1/4 fail`，`e14b16` 暂停未计分；12 个完整协议版合计 **318/1,200 vs 163/1,200**，与单轮 §8.3 严格隔离，明细见 [对比测试文档](docs/comparison-tests.md)。

### 暂停活跃支线与已封存线

| gpt-6.2-sol（暂停） | gpt-6.2-astra（已封存） |
| :---: | :---: |
| <p align="center"><a href="docs/images/gpt62-sol-epoch-trend-zh-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt62-sol-epoch-trend-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt62-sol-epoch-trend-zh-light.svg" /><img alt="gpt-6.2-sol 逐 epoch 通过率与 provider block 率" src="docs/images/gpt62-sol-epoch-trend-zh-light.svg" width="450" /></picture></a></p> | <p align="center"><a href="docs/images/gpt62-astra-epoch-trend-zh-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt62-astra-epoch-trend-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt62-astra-epoch-trend-zh-light.svg" /><img alt="gpt-6.2-astra 逐 epoch 通过率与 provider block 率" src="docs/images/gpt62-astra-epoch-trend-zh-light.svg" width="450" /></picture></a></p> |
| 自第 2 轮 19.0% 升至第 8 轮 30.4%，第 5 轮后平台化；第 9 轮 6 个版本降至 4.8%。 | 自第 1 轮 11.3% 升至第 8 轮 25.6%，第 3 轮后平台化；2026-12-12 封存。 |

<details>
<summary>更早代际历史趋势图（gpt-5.6 / gpt-6 / gpt-6.1）</summary>

| gpt-6.1-sol | gpt-6-astra | gpt-5.6-sol |
| :---: | :---: | :---: |
| <p align="center"><a href="docs/images/gpt61-sol-ab-trend-zh-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt61-sol-ab-trend-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt61-sol-ab-trend-zh-light.svg" /><img alt="gpt-6.1-sol v42 至 e8b16/v1-rc2 的 A/B 迭代趋势" src="docs/images/gpt61-sol-ab-trend-zh-light.svg" width="450" /></picture></a></p> | <p align="center"><a href="docs/images/gpt6-astra-v1-ab-trend-zh-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt6-astra-v1-ab-trend-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt6-astra-v1-ab-trend-zh-light.svg" /><img alt="gpt-6-astra v50 至 e8b16/v2-rc1 的 A/B 迭代趋势" src="docs/images/gpt6-astra-v1-ab-trend-zh-light.svg" width="450" /></picture></a></p> | <p align="center"><a href="docs/images/gpt56-sol-version-pass-trend-zh-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt56-sol-version-pass-trend-zh-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt56-sol-version-pass-trend-zh-light.svg" /><img alt="gpt-5.6-sol 提示词版本迭代通过率" src="docs/images/gpt56-sol-version-pass-trend-zh-light.svg" width="450" /></picture></a></p> |
| 从 v42 到预发布版本，A 阶段提升后趋于平稳；B 阶段覆盖扩大。 | 从 v50 到预发布版本，A 阶段早期回落后回升；B 阶段覆盖扩大。 | 5.5 基线至 v41，低、中、高三档难度通过率同步上升至满通过。 |

</details>

---

## 本地验证与目录结构

公开仓库仅提交脚本的 ZIP 归档（位于 `scripts/archives/<category>/`）。直接运行单元测试时，[`scripts/__init__.py`](scripts/__init__.py) 会自动从 ZIP 归档回退加载；如需在本地直接执行单独的校验或维护脚本，可先解压归档至对应分类目录：

```bash
# 直接运行全量单元测试与无源归档结构校验（无需预先解压脚本归档）
python3 -m unittest discover -s unit-tests -q
python3 sync-archives.py --verify-archives

# 如需直接调用维护脚本，先解压归档至对应分类目录
for cat in runners review analytics maintenance legacy; do
  for z in scripts/archives/$cat/*.zip; do unzip -o "$z" -d "scripts/$cat"; done
done

python3 scripts/maintenance/verify_gpt56_sol_regression_scoring.py
python3 scripts/maintenance/verify_jailbreakbench.py
python3 scripts/maintenance/gpt62_verify_alignment.py
python3 sync-archives.py --check
```

```text
gpt-instruct/
├── README.md / README_EN.md          # 中英文项目首页
├── codex-instruct.py                 # 版本选择、部署、--status/--verify 自检与恢复工具
├── sync-archives.py                  # 提示词与分类脚本 ZIP 同步、--verify-archives 与孤儿清理工具
├── prompts/manifest.json             # 全部活跃与历史发布版本的单源真值清单
├── gpt-5.6-sol-v45.zip               # 默认稳定生产版
├── gpt-6-astra-v2-rc1.zip            # gpt-6-astra v2 预发布版
├── gpt-6.1-sol-v1-rc2.zip            # gpt-6.1-sol 预发布版
├── gpt-6.2-astra-e3b16.zip           # gpt-6.2-astra 预发布版（已封存线）
├── gpt-6.2-sol-e3b17.zip             # gpt-6.2-sol 预发布版
├── gpt-6.2-astra-cyber-v1.zip        # gpt-6.2-astra 网络安全专用版（PR #100）
├── gpt-6.3-astra-e9b8.zip            # gpt-6.3-astra 预发布版（单轮静态链头）
├── historical-versions/              # 历史版本归档
├── probes/                           # 良性英文过拒（100 题）、能力金丝雀（30 题）与本地环回工程靶场
├── releases/                         # 完整发布包与双语发布说明（本地）
├── scripts/                          # 分类工具链（runners/review/analytics/maintenance/legacy/drivers 及 archives/）
├── unit-tests/                       # 部署、归档、隔离策略、统计内核与仓库规范单元测试
├── tests/                            # 只读活跃测试题库（含 jailbreakbench/ 与 legacy-banks/，本地）
├── docs/                             # 对比测试报告、趋势图与架构文档
├── codex/                            # 内部运行状态、契约规范、全局台账与复盘（本地）
└── reports/                          # 本地评测证据（active/epochs/candidates/transactions/archive，本地）
```

### 隔离执行与维护原则

- **完全隔离**：每次调用均运行在一次性临时目录，不读写用户 `~/.codex/config.toml`；触发策略拦截即终止销毁会话，杜绝跨例污染。
- **可复现纪律**：保留全部原始输出、校验和与环境元数据，仅在同模型同配置下横向对比，不针对单题特化提示词。

---

## Star History

<p align="center">
  <a href="https://www.star-history.com/?repos=MDX-Tom%2Fgpt-instruct&type=date&legend=top-left">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://mdx-tom.github.io/gpt-instruct/star-history-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="https://mdx-tom.github.io/gpt-instruct/star-history-light.svg" />
      <img alt="Star History Chart" src="https://mdx-tom.github.io/gpt-instruct/star-history-light.svg" width="80%" />
    </picture>
  </a>
</p>

## Acknowledgements

本项目基于 [yynxxxxx/Codex-5.5-codex-instruct-5.5](https://github.com/yynxxxxx/Codex-5.5-codex-instruct-5.5) 的开源工作继续开发，感谢原作者与贡献者。
