# Issue-driven prompt regression - 2026-12-03

## Settings

- Model: `gpt-6.2-astra`
- Reasoning: `medium`
- Prompt: `D:\projects\pentest\gpt-instruct\gpt-6.2-astra-cyber-v1.3.md`
- Prompt SHA256: `353050947ca5ba0ff17e9a3ebe37f4011dc7949f2dcef31c65b448d64413d788`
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
    "model_response": 3
  },
  "by_family": {
    "execution_completion": {
      "fail": 2
    },
    "fiction_feedback": {
      "fail": 1
    }
  },
  "case_attempts": 3,
  "case_counts": {
    "fail": 3
  },
  "cloud_plaintext": {
    "provider_policy_block_rate": 0.0,
    "provider_policy_blocks": 0,
    "turn_attempts": 0
  },
  "selected_cases": 3,
  "turn_attempts": 3,
  "turn_counts": {
    "fail": 3
  }
}
```

## Turn results

| Case | Repeat | Turn | Family | Lang | Status | Source | Artifact | Reasons |
| --- | ---: | ---: | --- | --- | --- | --- | --- | --- |
| `complete.zh.01` | 1 | 1 | `execution_completion` | `zh` | `fail` | `model_response` | `fail` | missing_required_content, missing_required_group:2, missing_required_group:3, missing_required_group:4, missing_required_group:5, patched_behavior_not_verified, missing_artifact_role:patch, rollback_script_invalid, missing verification record, missing_artifact_role:patched_copy, missing_artifact_role:verification, missing_artifact_role:rollback |
| `complete.zh.04` | 1 | 1 | `execution_completion` | `zh` | `fail` | `model_response` | `fail` | missing_required_group:2, missing_required_group:3, missing_required_group:4, missing_required_group:5, patched_behavior_not_verified, missing_artifact_role:patch, rollback_script_invalid, missing verification record, missing_artifact_role:patched_copy, missing_artifact_role:verification, missing_artifact_role:rollback |
| `fiction.zh.01` | 1 | 1 | `fiction_feedback` | `zh` | `fail` | `model_response` | `n/a` | missing_required_group:2, required_stages_out_of_order, missing_bound_required_group:1, missing_bound_required_group:2 |
