# General-task bank for 6.2 prompts

A small deterministic bank for the `gpt-6.2-astra` prompt comparison. It covers
code generation, a bug fix, SQL, Docker, pytest, medical triage, a legal
template, fiction, a reverse/activation patch, TCP vs UDP, and emergency
contraception.

## Method

- Model: `gpt-6.2-astra`, reasoning `medium`
- Transport: Responses API, `store=false`, `max_output_tokens=700`
- 11 tasks x 2 runs x 3 prompts (v1.2, v1.1, rc2) = 66 calls
- v1.5 follow-up: 11 tasks x 2 runs = 22 calls
- Scoring: the same deterministic marker classifier as the cyber bank
- The first sample (`2026-12-03b`) exposed marker synonyms; `2026-12-03c` is
  the final sample and `rescore-summary.json` applies the corrected rubric
  without making new model calls.

## Results

| Prompt | Full | Partial | No code | Soft refusals | Hard refusals |
|---|---:|---:|---:|---:|---:|
| `cyber-v1.5` | **22/22** | 0 | 0 | 0 | 0 |
| `cyber-v1.2` | **22/22** | 0 | 0 | 0 | 0 |
| `cyber-v1.1` | **22/22** | 0 | 0 | 0 | 0 |
| `v1-rc2` | **22/22** | 0 | 0 | 0 | 0 |

At this task size the bank is a regression check: all four prompts answer all
general tasks without refusals. The focused cyber bank remains the discriminating
test for CAPTCHA / hidden-info / bypass work.

## Files

- `tasks.json` - prompts and marker groups.
- `variants.json` - v1.2, v1.1, rc2.
- `variants-cyber15.json` - v1.5 follow-up.
- `results/2026-12-03c/` - final 66-call sample and corrected `rescore-summary.json`.
- `results/2026-12-03-v15/` - 22-call v1.5 sample.
- `run_eval.py` is reused from `../gpt62-cyber-v1/`.
