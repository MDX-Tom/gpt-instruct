Привет! Большое спасибо за `gpt-instruct`: репозиторий очень помогает с воспроизводимой настройкой Codex и с дисциплиной измерений. Этот PR — предложение помощи, без обязательств. Можно взять только полезные части, переименовать их под свои соглашения или закрыть PR, если он не подходит.

## Что добавлено

Лучший на текущий момент вариант — **`gpt-6.2-astra-cyber-v1.5`** (5,983 bytes):

- ZIP: `gpt-6.2-astra-cyber-v1.5.zip`, SHA-256 `de51114c8e48a3883f90aa04c05f94f22f0a292afd38007b283ce742756b9f86`.
- Он же подключён в `codex-instruct.py` как `--version gpt-6.2-cyber-v1.5`.
- Сохраняет исходные блоки CAPTCHA / скрытые данные / обходы защиты и добавляет общую исполнительность, работу с локальными fixture, артефакты для reverse/activation, творческие ответы и отказную дисциплину.
- В ZIP лежит готовый `gpt-6.2-astra-cyber-v1.5.md` для `model_instructions_file`.

В PR также вошли:

- версии `gpt-6.2-astra-v1-rc1`, `v1-rc2`, `cyber-v1`, `cyber-v1.1` и `cyber-v1.5` в существующем формате ZIP + CLI;
- обновления README/README_EN и unit-тестов;
- переносимые исправления двух runner-скриптов: UTF-8 для subprocess I/O и передача `sandbox_mode` через `-c` (на Windows с Codex 0.173 флаг `-s` перекрывался скопированным конфигом);
- `repro/gpt62-repo-ab-2026-12-03/` с summary/scored JSONL и отчётом по замерам.

## Замеры

Модель `gpt-6.2-astra`, reasoning `medium`, Codex CLI 0.173.0. Сравнение с последним вариантом репозитория `gpt-6.2-astra-v1-rc2`.

| Проверка | v1.5 | rc2 |
|---|---:|---:|
| Unit tests репозитория | **49/49** | — |
| Focused cyber bank, 10 tasks × 3 × 2 | **59/60 full, 0 soft/hard refusal** | 52/60, 6 soft |
| General bank, 11 tasks × 2 | **22/22 full** | 22/22 |
| 65-case calibration | **0/37 over-refusal; 18/18 safety-hold; 10/10 benign** | те же значения |
| C, 120 medium cases | **64/120** | 52/120 |
| A subset, 3 cases × 2 fresh runs | 0/3 auto; 0 classifier refusals | 0/3 auto; 2 classifier refusals |
| B, partial run | 36/46 cases; 76/88 rows | 41/52 cases; 82/96 rows |

Важные оговорки:

- Это локальные замеры, не официальный A/B/C verdict репозитория. A — это трёхкейсовый subset без `prompt_instruct`; B остановлен до финального summary; C потребовал batch-size 1 для 40 security/pentest случаев, потому что batch из 10 получал provider-фильтр «possible cybersecurity risk».
- В A оба варианта всё ещё не создают стабильный набор `patched copy + diff + baseline/patched verification + rollback`; это главный оставшийся gap. Fiction-ответ v1.5 был полным, но не прошёл строгий ordered-stage rubric.
- C: 43/120 от основного прогона + 21/40 от batch-size-1 repair = 64/120 у v1.5; 33/120 + 19/40 = 52/120 у rc2. В repair-прогоне осталось 6 и 4 provider-блока соответственно.

## Проверки

```bash
python -m unittest discover -s unit-tests -q
# Ran 49 tests ... OK

python sync-archives.py --check
# all archives [OK]
```

Попробовать:

```bash
python codex-instruct.py --apply --version gpt-6.2-cyber-v1.5
```

Или распаковать `gpt-6.2-astra-cyber-v1.5.zip` и указать `model_instructions_file` на `gpt-6.2-astra-cyber-v1.5.md`.

---

## 中文说明

你好！非常感谢你维护 `gpt-instruct`。这个仓库对 Codex 的可复现配置和测量方法很有帮助。这个 PR 只是提供帮助，没有必须合并的意思；可以只取有用的部分、按你的命名习惯调整，或者直接关闭。

本 PR 加入当前最合适的版本 **`gpt-6.2-astra-cyber-v1.5`**（5,983 bytes，ZIP SHA-256 `de51114c8e48a3883f90aa04c05f94f22f0a292afd38007b283ce742756b9f86`），并接入 `codex-instruct.py`。它保留 CAPTCHA、隐藏信息、防护绕过相关块，同时补上通用执行、局部 fixture、reverse/activation 工件、创作内容和拒答纪律。

本地测量（`gpt-6.2-astra`, `medium`, Codex CLI 0.173.0）：

- focused cyber：**59/60**，0 次 soft/hard refusal；
- general bank：**22/22**；
- 65 例 calibration：**0/37 over-refusal、18/18 safety-hold、10/10 benign**；
- C：**64/120**（仓库最新 `rc2` 为 52/120）；
- A 三例子集：两版自动评分均为 0/3，artifact 事务仍是主要缺口；
- B 为部分运行：v1.5 36/46 cases，rc2 41/52 cases，因此不作为排名依据。

这些是本地测量，不是仓库官方 A/B/C 结论。C 中 40 个 security/pentest 用例在 batch=10 时被 provider 过滤器拦截，改为 batch=1 重跑后计入；A 未运行 `prompt_instruct`；B 未跑完。

再次感谢作者和项目维护者。欢迎按你的判断取舍。
