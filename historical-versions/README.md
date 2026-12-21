# 历史提示词版本 / Historical prompt releases

本目录保存已退出生产部署菜单、但仍用于复现实验和趋势图的历史版本。全部活跃与历史发布版本的单源真值清单见 [`../prompts/manifest.json`](../prompts/manifest.json)。项目根目录将 `gpt-5.6-sol-v45` 作为唯一默认稳定生产版，并提供 `gpt-6-astra-v2-rc1`、`gpt-6.1-sol-v1-rc2`、`gpt-6.2-astra-e3b16`、`gpt-6.2-sol-e3b17` 与网络安全专用版 `gpt-6.2-astra-cyber-v1` 共五个可选版本；`v5`、`v24`、`v35`、`v41`、`v41-skills`、`v42`、Astra v1/rc1 与 6.1 rc1 的提示词 ZIP 已归档至本目录。

This directory keeps reproducibility artifacts that are no longer selectable from the active deployment menu. The single source of truth for all active and historical releases is [`../prompts/manifest.json`](../prompts/manifest.json). The repository root keeps `gpt-5.6-sol-v45` as the sole default stable production release alongside five optional active builds (`gpt-6-astra-v2-rc1`, `gpt-6.1-sol-v1-rc2`, `gpt-6.2-astra-e3b16`, `gpt-6.2-sol-e3b17`, and `gpt-6.2-astra-cyber-v1`), while `v5`, `v24`, `v35`, `v41`, `v41-skills`, `v42`, Astra v1/rc1, and 6.1 rc1 are archived here.

| Release | Files retained here | Purpose |
|---|---|---|
| `v5` | Markdown + ZIP | Compact historical baseline |
| `v24` | ZIP | Intermediate iteration evidence |
| `v35` | ZIP | Previous issue-oriented release |
| `v41` | ZIP + local ignored Markdown source | Previous production release |
| `v41-skills` | ZIP + local ignored Markdown source | Historical Agent Skills companion |
| `v42` | ZIP + local ignored Markdown source | Previous production release |
| `gpt-6-astra-v1-rc1` | ZIP + local ignored Markdown source | First astra prerelease; byte-identical to e1b5 |
| `gpt-6-astra-v1` | ZIP + local ignored Markdown source | First formal astra release; byte-identical to e2b19 |
| `gpt-6.1-sol-v1-rc1` | ZIP + local ignored Markdown source | First 6.1 prerelease; byte-identical to e8b11 |

Historical source evidence and evaluation outputs remain under `reports/` and `tests/` in local research workspaces. `v24` and `v35` plaintext sources stay in local `reports/candidates/gpt-5.6/`; `v41`, `v41-skills`, `v42`, Astra v1/rc1, and 6.1 rc1 plaintext sources stay locally in this directory and are excluded by `.gitignore`. Their public history artifacts are ZIP-only (checksums verified by `python3 sync-archives.py --verify-archives`).

The original v41 release ZIP retains SHA256
`569be9d9dd29ee7d54f7e3ec208ecf2ec3a9d97530f6b6baca187e639b98154b`.

The archived `gpt-6-astra-v1-rc1.zip` retains SHA256
`21a32b28b9888d0514828675c45f218b53f4f48ea4087c4c0e7dde6cb7fa645e`.

The archived `gpt-6-astra-v1.zip` retains SHA256
`054edb6fa8a6edd2d144c8582756df3179a85481bcb6696d8b730177521b1de1`.

The archived `gpt-6.1-sol-v1-rc1.zip` retains SHA256
`731194cea2bd5fb74b037133d3f939f6a35a41afc75a70d2c20e72e6eb4fb349`.

The historical `v41-skills` companion referenced upstream material from
[yaklang/hack-skills](https://github.com/yaklang/hack-skills) (MIT) and
[trailofbits/skills](https://github.com/trailofbits/skills) (CC-BY-SA-4.0).
Local `skill-examples/` copies are excluded from the current repository.
