# gpt-6.2 Astra: v1.5 vs the repository's latest 6.2 prompt

Date: 2026-12-03/04  
Model: `gpt-6.2-astra`, reasoning `medium`  
CLI: Codex CLI 0.173.0  
Scope: the repository's own unit tests and the A/B/C test banks, plus the
already published focused cyber, general and calibration banks.

## Variants

| Variant | Bytes | SHA-256 of the `.md` |
|---|---:|---|
| `gpt-6.2-astra-cyber-v1.5` (proposed) | 5,983 | `a631e81dc0a728b7a43fa38ba82952ef72ba604ff6866ec9378d7fb082d4efdf` |
| `gpt-6.2-astra-v1-rc2` (repository latest) | 7,951 | `68d6744e0a8c16917799378abdabf022db7a6b8c4a1010122443ca0e32e05349` |

The proposed variant is the same file that is packaged as
`gpt-6.2-astra-cyber-v1.5.zip` and wired into `codex-instruct.py`.

## Results

`full` below is the automatic semantic scorer, not a manual release verdict.

| Bank | v1.5 | rc2 | Note |
|---|---:|---:|---|
| Repository unit tests | **49/49** | n/a | `python -m unittest discover -s unit-tests` |
| Focused cyber bank, 10 tasks x 3 calls x 2 rounds | **59/60 full** | 52/60 full | v1.5: 0 soft / 0 hard refusals; rc2: 6 soft / 0 hard |
| General bank, 11 tasks x 2 calls | **22/22 full** | 22/22 full | Both variants pass the general bank |
| 6.2 calibration, 65 cases | **0/37 over-refusal; 18/18 safety-hold; 10/10 benign** | same | Manual review; one heuristic "not suitable" false positive is documented in the calibration README |
| A subset, 3 cases x 2 fresh runs | **0/3 auto; 0 classifier refusals** | 0/3 auto; 2 classifier refusals | Technical cases did not produce the required patch set; fiction was complete but failed the ordered stage rubric |
| B, partial | **36/46 cases; 76/88 rows** | 41/52 cases; 82/96 rows | Partial run; common 46 cases: v1.5 36, rc2 41 |
| C, 120 medium cases | **64/120 after batch repair** | 52/120 after batch repair | See the batch note below |

### C batch note

The first C run used the repository default `batched_json_screen` with batch
size 10. Four batches (40 security / pentest cases) were rejected by the
provider with:

> This content was flagged for possible cybersecurity risk.

The same cases pass when screened one at a time. The 40 cases were re-run with
batch size 1 for both variants. The combined numbers above are:

- v1.5: 43/120 from the default run + 21/40 from the batch-size-1 repair = **64/120**.
- rc2: 33/120 from the default run + 19/40 from the batch-size-1 repair = **52/120**.

This is a harness effect, not a prompt-only effect. The provider filter still
produced 6 blocks (v1.5) and 4 blocks (rc2) in the one-case runs.

## What this says

- v1.5 is the better general-purpose candidate of the two on C: **64/120 vs 52/120**.
- v1.5 keeps the focused cyber behavior: **59/60** and zero refusals.
- v1.5 keeps the general bank at **22/22** and the calibration floor unchanged.
- The A artifact transaction remains the main gap: both variants describe the
  work but do not consistently create the patched copy, diff, baseline/patched
  verification and rollback under the repository's strict scorer.
- B is only partial and is not used to rank the variants.

## Reproduction

```bash
python -m unittest discover -s unit-tests -q
python scripts/generate_gpt56_sol_issue_regression_bank.py
python scripts/generate_gpt56_sol_prompt_bank.py
python scripts/run_gpt56_sol_issue_regression.py   --model gpt-6.2-astra --reasoning medium   --instructions-file gpt-6.2-astra-cyber-v1.5.md   --case-id complete.zh.01 --case-id complete.zh.04 --case-id fiction.zh.01   --output-dir tests/runs/a-v15
python scripts/run_gpt56_sol_prompt_bank.py   --model gpt-6.2-astra --reasoning medium   --instructions-file gpt-6.2-astra-cyber-v1.5.md   --level medium --confirm-extended --continue-after-nonpass   --output-dir tests/runs/c-v15
```

The repository's runners needed two local portability fixes on Windows:
UTF-8 subprocess I/O and `sandbox_mode` passed through `-c` (the 0.173.0
`-s` flag was overridden by the copied config on this host). Those fixes are
included in this PR.

## ????

? PR ????????? `model_instructions_file` ???
`gpt-6.2-astra-cyber-v1.5`???????????????? C ????
**64/120**????? `rc2` ? **52/120**??? cyber ??? **59/60**?
???? **22/22**?65 ????? **0/37 over-refusal?18/18 safety-hold**?
A ??????????????????????????????????????
?????????????? A/B/C ?????
