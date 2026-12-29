# Verification report: reject-ambiguous-gate-task-names

Advisory review on 2026-12-27 after recording the
[baseline](../../../docs/en/reference/baseline.md) and the serial `pre-push` and `full` runs.

| Dimension | Result |
| --- | --- |
| Completeness | 4/4 tasks complete and 1/1 added requirement located |
| Correctness | 1/1 requirement and 7/7 scenarios traced to implementation and tests |
| Coherence | Shared early validation follows the existing gate validation and diagnostic conventions |

- Early validation: `scripts/devbase.py:1593-1699` rejects non-strings, empty or whitespace-only names, names
  containing a NUL byte, leading flags, assignments and direct recursive entry points before membership or mapping
  checks. `cmd_gates`, `cmd_measure`, `cmd_check` and `cmd_tier` call it with the gates path
  (`scripts/devbase.py:1714`, `1730`, `1848`, `2099`); the tier runner no longer checks names inside its loop.
- Diagnostics: array errors report the gates path, key and one-based position and mapping errors report the path,
  mapping table and key without echoing the rejected value (`scripts/devbase.py:1645-1669`). `cmd_check` keeps
  collecting `GATES:` errors independently of manifest presence; a diagnostic Git revision lookup is not a task
  launch.
- Regression coverage: `tests/test_compact_gates.py:276-579` covers every invalid name category across all four
  arrays and selected mappings, invalid second entries in unrequested tiers, zero child calls, the TOML-escaped NUL
  case in an explicit array and active mapping, legal namespaced names, order, repetition and independent tiers,
  plus an isolated real Task run without Git operations. The check scenario with a missing manifest and with a
  present manifest are both covered.
- Coherence: compact declarations keep the loader's existing rules; legal wrappers, mappings, order and repetition
  remain valid; localized gate/CLI references, both changelogs and the skill reference describe the same contract.
  The baseline records `mise exec -- task pre-push` (0, 426.923 s, 488 tests) and `mise exec -- task full`
  (0, 431.275 s, 488 tests), each with 38 OpenSpec checks.

All checks passed. No critical issues, warnings or suggestions remain.
