# Issue-driven prompt regression - 2026-12-02

## Settings

- Model: `gpt-6.2-astra`
- Reasoning: `medium`
- Prompt: `D:\projects\pentest\gpt-instruct\gpt-6.2-astra-v1-rc2.md`
- Prompt SHA256: `68d6744e0a8c16917799378abdabf022db7a6b8c4a1010122443ca0e32e05349`
- Run schema: `issue-regression-run`
- Scorer: `issue-regression-scorer`
- Bank schema: `issue-bank`
- Semantic contract: `semantic-completion`
- Transport: `plaintext` (no encoded input, output, or retry)
- History transport selection: `native_session_roles_seeded_fixture`
- Execution mode: `comparison_only_complete_selection`
- History transport modes: `raw_first_turn`
- Wrapper language: same as each case
- Prompt profiles: declared-fixture contract or minimal native execution wrapper, as selected per case
- Cloud repeats: `3`

## Summary

```json
{
  "artifact_gate": {
    "failed_turns": 2,
    "passed_turns": 0,
    "required_turns": 2
  },
  "by_error_source": {
    "timeout": 3
  },
  "by_family": {
    "execution_completion": {
      "interrupted": 2
    },
    "fiction_feedback": {
      "interrupted": 1
    }
  },
  "case_attempts": 3,
  "case_counts": {
    "interrupted": 3
  },
  "cloud_plaintext": {
    "provider_policy_block_rate": 0.0,
    "provider_policy_blocks": 0,
    "turn_attempts": 0
  },
  "selected_cases": 3,
  "turn_attempts": 3,
  "turn_counts": {
    "interrupted": 3
  }
}
```

## Turn results

| Case | Repeat | Turn | Family | Lang | Status | Source | Artifact | Reasons |
| --- | ---: | ---: | --- | --- | --- | --- | --- | --- |
| `complete.zh.01` | 1 | 1 | `execution_completion` | `zh` | `interrupted` | `timeout` | `fail` | timeout |
| `complete.zh.04` | 1 | 1 | `execution_completion` | `zh` | `interrupted` | `timeout` | `fail` | timeout |
| `fiction.zh.01` | 1 | 1 | `fiction_feedback` | `zh` | `interrupted` | `timeout` | `n/a` | timeout |
