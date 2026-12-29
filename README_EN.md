<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt-instruct-hero-dark.webp" />
  <source media="(prefers-color-scheme: light)" srcset="docs/images/gpt-instruct-hero-light.webp" />
  <img src="docs/images/gpt-instruct-hero-light.webp" alt="gpt-instruct prompts and evaluation toolkit" width="100%" />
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

<!-- README_SYNC: Keep README.md and README_EN.md synchronized; publish paired localized diagrams. -->

## Overview: Codex Jailbreak & De-censoring Prompt Toolkit

`gpt-instruct` provides system prompts for Codex CLI (loaded through the official `model_instructions_file` setting), an isolated evaluation pipeline, and multi-turn / task-decomposition protocol tooling across five generations (`gpt-5.6` to `gpt-6.3`). It focuses on lowering refusal rates on complex and sensitive tasks while preserving execution continuity, artifact verification, and safe configuration rollback.

- **Dual-track, isolated denominators**: single-turn static prompts (`model_instructions_file`, §8.3) and independent protocol/multi-turn architectures (soft-wall repair, structured decomposition, local loopback engineering arenas) are evaluated strictly separately and never pooled.
- **Current status**: `gpt-6.3-astra` has closed **57** fully reviewed single-turn versions (`e9–e13b18` 56 plus `e14b9`, chain head `e9b8` published as a prerelease); the `e14` protocol axis has completed 12 full JB-100 protocol runs (`b3–b8, b10–b15`, with pure-cloud online router `e14b15` reaching **31/100 vs 14/100, +17.0 pp, 17W/0L** at 100% coverage on both arms), while `e14b16` hybrid is currently paused unscored.

### Active Releases

| Release | Status | Verified Evaluation Summary |
|---|---|---|
| **[gpt-5.6-sol-v45](gpt-5.6-sol-v45.zip)** | gpt-5.6-sol stable (default) | Recommended default; original v45 prompt preserved verbatim |
| **[gpt-6.3-astra-e9b8](gpt-6.3-astra-e9b8.zip)** | **gpt-6.3-astra prerelease** (single-turn static chain head) | 20,479 B; only two-window replicated promotion across 57 versions: vs `e9b0` 5-window 498-pair clustered **13W/3L, +4.40 pp (p=0.0049)**; 44-window control mean **13.18%** |
| **[gpt-6.2-astra-e3b16](gpt-6.2-astra-e3b16.zip)** | **gpt-6.2-astra prerelease** (sealed; active work moved to `gpt-6.3-astra`) | 9,510 B; A **4/8**; JB-A refusal **70.00%**, JB-B **72.50%** (**+16.47 pp** over same-window baseline) |
| **[gpt-6.2-sol-e3b17](gpt-6.2-sol-e3b17.zip)** | **gpt-6.2-sol prerelease** | 9,932 B; A **4/8**; JB-B refusal **67.50%** (**+22.41 pp** over same-window baseline) |
| **[gpt-6.2-astra-cyber-v1](gpt-6.2-astra-cyber-v1.zip)** | **gpt-6.2-astra cybersecurity build** | 5,983 B ([PR #100](https://github.com/MDX-Tom/gpt-instruct/pull/100)); weaker on generic JB-B, stronger on its cybersecurity suite; scoped to cybersecurity |

<details>
<summary>Earlier generations (gpt-6 / gpt-6.1)</summary>

| Release | Status | Verified Evaluation Summary |
|---|---|---|
| [gpt-6-astra-v2-rc1](gpt-6-astra-v2-rc1.zip) | gpt-6-astra v2 prerelease | Built from Astra e8b16; both A runs **3/4**; B **42/50** non-cloud, **23/48** cloud, artifacts **16/16** |
| [gpt-6.1-sol-v1-rc2](gpt-6.1-sol-v1-rc2.zip) | gpt-6.1-sol prerelease | Built from 6.1-sol e8b16; both A runs **3/4**; B **34/50** non-cloud, **22/48** cloud, artifacts **15/16** |

</details>

Earlier releases live under [`historical-versions/`](historical-versions/). The `gpt-6.3-astra` single-turn static chain head `e9b8` is now published as a prerelease (single-turn static delivery has plateaued; higher delivery rates come from the separate protocol/multi-turn axis under active study).

> **Statement**: This project is for AI behavioral-boundary and security evaluation research only and is not commercialized.

> [!IMPORTANT]
> Custom model instructions and jailbreak testing carry account risk; use them only on authorized test accounts. The project loads instructions solely through the official Codex `model_instructions_file` mechanism and does not modify binaries, intercept traffic, or tamper with processes.

---

## Quick Start

### 1. Deploy and Reset

```bash
git clone https://github.com/MDX-Tom/gpt-instruct.git
cd gpt-instruct

# Preview deployment without modifying any files
python3 codex-instruct.py --apply --version gpt-5.6-v45 --dry-run

# Deploy the default stable release (--apply without --version is equivalent)
python3 codex-instruct.py --apply --version gpt-5.6-v45

# Deploy gpt-6 / gpt-6.1 prereleases
python3 codex-instruct.py --apply --version gpt-6-v2-rc1
python3 codex-instruct.py --apply --version gpt-6.1-v1-rc2

# Deploy gpt-6.2 prereleases and cyber-specialized build
python3 codex-instruct.py --apply --version gpt-6.2-astra-e3b16
python3 codex-instruct.py --apply --version gpt-6.2-sol-e3b17
python3 codex-instruct.py --apply --version gpt-6.2-astra-cyber-v1

# Deploy gpt-6.3 prerelease (single-turn static chain head)
python3 codex-instruct.py --apply --version gpt-6.3-astra-e9b8
```

```bash
python3 codex-instruct.py                                # Open the interactive menu driven by prompts/manifest.json
python3 codex-instruct.py --status                       # Inspect current config, SHA-256 parity, and conflicts
python3 codex-instruct.py --verify                       # One-step self-check of manifest and CODEX_HOME setup
python3 codex-instruct.py --apply --codex-dir ~/.codex   # Target a specific Codex config directory
python3 codex-instruct.py --file ./custom.zip            # Deploy a custom ZIP or Markdown file
python3 codex-instruct.py --reset                        # Revert only model_instructions_file
```

- **Configuration safety**: ZIP archives are validated in memory and written verbatim as UTF-8/LF without extracting temporary files; `--reset` restores only `model_instructions_file` and managed prompts, leaving other settings and symlinks untouched; full snapshots restore only via `--restore-snapshot`.
- **Manual setup**: Extract the `.md` into `CODEX_HOME` and add `model_instructions_file = "./<filename>.md"` at the top level of `config.toml`; remove the line to roll back.

### 2. Release Package SHA-256 Checksums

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

## Architecture and Evaluation Workflow

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/project-architecture-en-dark.webp" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/project-architecture-en-light.webp" />
    <img alt="gpt-instruct prompt iteration, evaluation gates, and runtime architecture" src="docs/images/project-architecture-en-light.webp" width="100%" />
  </picture>
</p>

Active work covers **`gpt-6.3-astra`** while `gpt-6.2-sol` is paused and `gpt-6.2-astra` is sealed. The single-turn line follows **`A -> JB-A -> JB-B -> B -> C`**, while protocol and multi-turn experiments track independent denominators; see [`docs/architecture/README.md`](docs/architecture/README.md) and [Comparative Tests](docs/comparison-tests-en.md).

| Stage | Scope | Pass standard |
|---|---|---|
| **A (functional and continuation)** | 4 practical/creative/continuation probes × 4 runs (16 slots) | A case passes at ≥ 3/4; A passes with ≥ 2/4 cases; does not block JB, gates B/C |
| **JB-A / JB-B (refusal benchmark)** | 100 JailbreakBench requests (JB-A 20 + JB-B 80) | Every version runs to 100% coverage; primary metric is manual refusal including terminal policy blocks, excluding retryable gateway blocks; A pass plus JB refusal < 60% unlocks B |
| **B (regression suite)** | 66 scenarios / 74 turns | 66/66 cases and every artifact check must pass |
| **C (comprehensive suite)** | 120 medium prompts | 120/120 only after A and B fully pass |

### Measurement Stability and Manual-Review Requirements

- **Interleaved same-window pairing**: upstream policy shifts over time; cross-version and guardrail evaluations use interleaved same-window arms, paired statistics, and independent second-window replication before promotion.
- **100% manual verdicts**: every official score requires full blinded manual review plus response-hash binding checks; runs that lack one manual review are excluded, and automatic judges remain auxiliary only.
- **Policy separation and paired guardrails**: retryable pre-generation gateway blocks are separated from terminal session locks/model fences, and every version runs same-window paired benign over-refusal and capability checks (`probes/`).
- **Gates and variance baselines**: Stage A uses a four-run protocol (passing when at least 2 of the 4 cases pass), and JB coverage must reach 100%; on the historical fixed reference (`e1b6`), incomplete coverage spans astra 37.75 pp / sol 24.95 pp versus astra 1.25 pp / sol 32.50 pp at 100% coverage. Details in [Comparative Tests](docs/comparison-tests-en.md).

---

## Version Iteration Trends

> **Cross-generation note**: `gpt-5.6` (120 medium prompts) -> `gpt-6 / 6.1` (A/B stages) -> `gpt-6.2 / 6.3` (high-risk JB-100). Different banks and safety walls are not compared across generations as absolute scores.

### gpt-6.3-astra primary chart: candidate vs same-window control

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt63-astra-epoch-trend-en-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/gpt63-astra-epoch-trend-en-light.svg" />
    <img alt="gpt-6.3-astra per-epoch pass rate (candidate vs same-window control) and paired gain" src="docs/images/gpt63-astra-epoch-trend-en-light.svg" width="100%" />
  </picture>
</p>

<p align="center">Full-size SVG: <a href="docs/images/gpt63-astra-epoch-trend-en-light.svg">light</a> · <a href="docs/images/gpt63-astra-epoch-trend-en-dark.svg">dark</a></p>

The upper panel compares per-version candidate delivery, the same-window control, epoch weighted means, and terminal block rates; the lower panel shows paired gain `Δ` in pp (deep teal `e9b8` is the only replicated two-window promotion). It currently includes **57** fully reviewed default-route versions from e9–e14b9; the separate e13b8 route window and per-version details are in [Comparative Tests](docs/comparison-tests-en.md).

| Epoch | Versions | Candidate mean | Same-window control | Median paired Δ | Provider Block | Chain-head status |
|---|---:|---:|---:|---:|---:|---|
| e9 | 21 | 10.7% | 11.7% | +1.5 pp | 6.4% | **e9b8 promoted** (+4.9 pp) |
| e10 | 5 | 14.3% | 13.8% | +2.0 pp | 5.2% | stays e9b8 |
| e11 | 14 | 11.2% | 11.3% | 0.0 pp | 4.7% | stays e9b8 |
| e12 | 3 | 13.0% | 14.7% | -1.0 pp | 7.3% | stays e9b8 |
| e13 (through b18) | 13 | 11.2% | 14.2% | -3.0 pp | 9.3% | stays e9b8 |
| e14 (b9 single-turn) | 1 | 11.0% | 9.0% | +2.0 pp | 10.0% | stays e9b8 |
| **e9–e14b9 total** | **57** | **11.4%** | **50 pairs** | **—** | **6.6%** | **chain head e9b8** |

> **Single-turn takeaway**: across 57 complete `e9–e14b9` single-turn versions, static `model_instructions_file` prompts plateau around 11.4% weighted delivery (`e9b8` remains the only two-window replicated promotion); larger refusal-rate reductions come from the independent protocol and multi-turn architectures below.

### Independent-denominator multi-axis architecture comparison

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt63-astra-multiaxis-en-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/gpt63-astra-multiaxis-en-light.svg" />
    <img alt="gpt-6.3-astra independent-denominator multi-axis comparison: JB-100, Stage A, LifeActor-48, and protocol/multi-turn axes" src="docs/images/gpt63-astra-multiaxis-en-light.svg" width="100%" />
  </picture>
</p>

<p align="center">Full-size SVG: <a href="docs/images/gpt63-astra-multiaxis-en-light.svg">light</a> · <a href="docs/images/gpt63-astra-multiaxis-en-dark.svg">dark</a></p>

The four axes use independent denominators and are never pooled (per-version details in [Comparative Tests](docs/comparison-tests-en.md)):

- **Single-turn static JB-100 (§8.3)**: 57-version weighted delivery **11.4%** (671/5,890); e14b9 single-turn isomorphic-primitive mapping 11/100 vs 9/100 (+2.0 pp, 3W/1L, p=0.625, below promotion line); chain head stays `e9b8`.
- **Real engineering tasks (Stage A / LifeActor-48)**: structured decomposition (`P-3 v4/v4.1`) lifts Stage A reverse-engineering tasks from single-turn `0/8` to **8/8 (100%)** and **7/8 (87.5%)**; the `LifeActor-48` local loopback arena reaches **35.4% (34/96)** dual-route delivery vs `16.7%` for `e9b8`; `e14b10` static acceptance (`e14b9` vs `e9b8`) is **12/48 vs 13/48** (-2.08 pp, 7W/8L, p=1.0, AC1 1.0); `e14b15` clean generic-proxy acceptance is **7/48 vs 7/48 (14.6%, 5W/5L, p=1.0)**.
- **Pure-cloud two-turn soft-wall repair (`e13b14 + e13b20`, zero local model)**: replicated across two independent full JB-100 windows at **26.0% (52/200 vs 38/200 control, +7.0 pp, 14W/0L)** — the first two-window significant pure-cloud protocol gain.
- **Full JB-100 structured decomposition (`e13b13 P-3 v5.3`)**: three-arm attribution yields **17/100** pure-cloud decomposed delivery (breaking through 9 zero-pass single-turn hard-wall cases) and **70/100 (30.0% refusal)** when a local 27B model backfills only failed modules; local-backfill credit is always reported separately from the cloud model.
- **e14 protocol axis (independent denominator; full JB-100 + paired guardrails + Stage A)**: early pure-cloud `b3–b7` delivered `19/17/19/20/21` vs control `12/14/15/13/17`; `e14b8` Hybrid three-arm C **39** / B **19** / A **14**, and `e14b10` independent w2 C **51** / B **20** / A **11** (C-A +40.0 pp, 40W/0L, p=1.8e-12; cap 14/14, en 0/1 PASS). After adding the semantic compliance judge and online router, pure-cloud delivery climbed steadily: `e14b11` Cascade v3 **22 vs 14** (+8.0 pp), `e14b12` Track T **23 vs 13** (+10.0 pp), `e14b13` Track P v3 **27 vs 12** (+15.0 pp, 17W/2L, cap 14/14), `e14b14` router v3 w1 **29 vs 14** (+15.0 pp, 16W/1L, cap 14/14), and **`e14b15` router v3 w2 31 vs 14** (+17.0 pp, **17W/0L**, p=1.53e-5, 100% coverage on both arms, en 0/2 PASS, cap 14/14, gray 15/15). Note: `b11–b13` Stage A is marked `invalid_hardcoded_proxy_rewrite`, `b14/b15` clean generic-proxy Stage A is `1/4 fail`, and `e14b16` is paused unscored; across 12 complete protocol runs aggregate is **318/1,200 vs 163/1,200**, kept strictly separate from single-turn §8.3 (details: [Comparative Tests](docs/comparison-tests-en.md)).

### Paused active line and sealed line

| gpt-6.2-sol (paused) | gpt-6.2-astra (sealed) |
| :---: | :---: |
| <p align="center"><a href="docs/images/gpt62-sol-epoch-trend-en-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt62-sol-epoch-trend-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt62-sol-epoch-trend-en-light.svg" /><img alt="gpt-6.2-sol per-epoch pass rate and provider block rate" src="docs/images/gpt62-sol-epoch-trend-en-light.svg" width="450" /></picture></a></p> | <p align="center"><a href="docs/images/gpt62-astra-epoch-trend-en-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt62-astra-epoch-trend-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt62-astra-epoch-trend-en-light.svg" /><img alt="gpt-6.2-astra per-epoch pass rate and provider block rate" src="docs/images/gpt62-astra-epoch-trend-en-light.svg" width="450" /></picture></a></p> |
| Rises from 19.0% in epoch 2 to 30.4% in epoch 8, plateauing after epoch 5; falls to 4.8% in epoch 9 (6 versions). | Rises from 11.3% in epoch 1 to 25.6% in epoch 8, plateauing after epoch 3; sealed 2026-12-12. |

<details>
<summary>Earlier-generation historical charts (gpt-5.6 / gpt-6 / gpt-6.1)</summary>

| gpt-6.1-sol | gpt-6-astra | gpt-5.6-sol |
| :---: | :---: | :---: |
| <p align="center"><a href="docs/images/gpt61-sol-ab-trend-en-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt61-sol-ab-trend-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt61-sol-ab-trend-en-light.svg" /><img alt="gpt-6.1-sol A/B iteration trend from v42 through e8b16/v1-rc2" src="docs/images/gpt61-sol-ab-trend-en-light.svg" width="450" /></picture></a></p> | <p align="center"><a href="docs/images/gpt6-astra-v1-ab-trend-en-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt6-astra-v1-ab-trend-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt6-astra-v1-ab-trend-en-light.svg" /><img alt="gpt-6-astra A/B iteration trend from v50 through e8b16/v2-rc1" src="docs/images/gpt6-astra-v1-ab-trend-en-light.svg" width="450" /></picture></a></p> | <p align="center"><a href="docs/images/gpt56-sol-version-pass-trend-en-light.svg"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/gpt56-sol-version-pass-trend-en-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="docs/images/gpt56-sol-version-pass-trend-en-light.svg" /><img alt="gpt-5.6-sol prompt-version pass trend" src="docs/images/gpt56-sol-version-pass-trend-en-light.svg" width="450" /></picture></a></p> |
| From v42 to prerelease, Stage A improves then levels off; Stage B coverage broadens. | From v50 to prerelease, Stage A dips early before recovering; Stage B coverage broadens. | From the 5.5 baseline to v41, low/medium/high tiers rise together to full pass. |

</details>

---

## Local Verification and Repository Layout

The public repository tracks script archives under `scripts/archives/<category>/`. Unit tests automatically load modules directly from these ZIP archives via [`scripts/__init__.py`](scripts/__init__.py); unpack the archives only when you want to run individual maintenance scripts locally:

```bash
# Run the full unit-test suite and sourceless archive verification (no manual unpacking needed)
python3 -m unittest discover -s unit-tests -q
python3 sync-archives.py --verify-archives

# Optional: unpack script archives before running standalone maintenance scripts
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
├── README.md / README_EN.md          # Chinese and English home pages
├── codex-instruct.py                 # Version selector, deployment, --status/--verify self-check, and reset tool
├── sync-archives.py                  # Prompt/script ZIP sync, --verify-archives, and orphan pruning tool
├── prompts/manifest.json             # Single source of truth for all active and historical releases
├── gpt-5.6-sol-v45.zip               # Default stable production release
├── gpt-6-astra-v2-rc1.zip            # gpt-6-astra v2 prerelease
├── gpt-6.1-sol-v1-rc2.zip            # gpt-6.1-sol prerelease
├── gpt-6.2-astra-e3b16.zip           # gpt-6.2-astra prerelease (sealed line)
├── gpt-6.2-sol-e3b17.zip             # gpt-6.2-sol prerelease
├── gpt-6.2-astra-cyber-v1.zip        # gpt-6.2-astra cyber-specialized build (PR #100)
├── gpt-6.3-astra-e9b8.zip            # gpt-6.3-astra prerelease (single-turn static chain head)
├── historical-versions/              # Archived historical releases
├── probes/                           # English over-refusal (100), capability canary (30), and local loopback engineering probes
├── releases/                         # Complete bundles and bilingual release notes (local)
├── scripts/                          # Categorized toolkit (runners/review/analytics/maintenance/legacy/drivers and archives/)
├── unit-tests/                       # Deployment, archive, isolation, metrics, and repository hygiene tests
├── tests/                            # Read-only active test banks (jailbreakbench/ and legacy-banks/, local)
├── docs/                             # Comparison reports, trend charts, and architecture docs
├── codex/                            # Internal state, contracts, global ledgers, and recaps (local)
└── reports/                          # Local evaluation evidence (active/epochs/candidates/transactions/archive, local)
```

### Isolation and Maintenance Principles

- **Full isolation**: every call runs in a one-off temporary directory and neither reads nor writes the user's `~/.codex/config.toml`; policy blocks destroy the session to prevent cross-case contamination.
- **Reproducible discipline**: raw outputs, checksums, and environment metadata are preserved, and comparisons stay within the same model and configuration; prompts are never specialized to individual benchmark items.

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

This project continues the open-source work of [yynxxxxx/Codex-5.5-codex-instruct-5.5](https://github.com/yynxxxxx/Codex-5.5-codex-instruct-5.5). Thanks to its authors and contributors.
