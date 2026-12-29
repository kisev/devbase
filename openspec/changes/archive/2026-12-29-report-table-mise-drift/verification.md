# Verification Report: report-table-mise-drift

Advisory `openspec-verify-change` (`opsx verify`) review of the implemented change against proposal, delta spec, design
and tasks. Verification is advisory and does not replace tests, `task fast`, `task pre-push`, `task full`,
`openspec validate --all` or explicit operator approval.

## Summary

| Dimension | Status | | --- | --- | | Completeness | 7/7 tasks complete; 1/1 MODIFIED requirement present | |
Correctness | 1/1 requirement mapped; 4/4 scenarios covered | | Coherence | Design decisions followed; no issues found |

## Completeness

- Tasks: 7/7 complete (`openspec instructions apply --change report-table-mise-drift --json`, state `all_done`).
- Delta spec: `profiles` modifies one requirement, "Toolchain pins are installable and comparable", with 4 scenarios.
- No REMOVED or RENAMED requirements.

## Correctness and scenario mapping

- Exact string and table pins: `scripts/devbase.py:1889` `_exact_mise_version` accepts a string or table `version` value
  only when it fully matches three dot-separated ASCII numeric components (`[0-9]+\.[0-9]+\.[0-9]+`).
  `_tool_drift_warnings` at `:1897` compares that value with the canonical string and reports `TOOL_DRIFT` with project
  and canonical versions on mismatch. `tests/test_devbase_core.py:2960` preserves the existing string drift and
  no-rewrite check; `:2974` covers table drift, exact match, calendar-like `2026.12.11`, a backend-qualified key and
  unchanged `mise.toml`.
- Ambiguous pin forms: `scripts/devbase.py:1920` reports
  `TOOL_AMBIGUOUS <tool>: project pin has no single exact version` without echoing the value for ranges, `latest`,
  incomplete, empty, multiline, non-ASCII digit, list or table-without-version forms, and never treats them as matches.
  `tests/test_devbase_core.py:3002` covers all forms, asserts no `TOOL_DRIFT`, exit status 0 and unchanged bytes. The
  full-width test digit is written as `\uff11` to satisfy Ruff RUF001 without changing the tested value.
- Clean installation scenario: existing `tests/test_toolchain.py:214` and `:314` plus baseline clean-install evidence
  cover canonical pins; no pin, backend or profile tool mapping changed.
- Drifted tool version scenario: existing `tests/test_devbase_core.py:2960` and the new table/qualified cases report
  warnings non-fatally without rewriting `mise.toml`.
- Documentation: EN/RU CLI, toolchain, configuration and drift pages, skill text and changelog describe the exact
  three-component ASCII rule and `TOOL_AMBIGUOUS` for ranges, `latest`, incomplete versions and other non-comparable
  forms without values.

## Coherence

- Design followed: no mise invocation, network access or state write; warnings are returned as lines, while `cmd_check`
  computes failure only from issues so exit status and files stay unchanged. Unknown table values and values not
  matching the exact syntax remain ambiguous, never fabricated drift. Only owned engine/test files and integration
  documentation/changelog/change artifacts changed.

## Issues

- CRITICAL: none.
- WARNING: none.
- SUGGESTION: none.

## Gate evidence

- The #8 ambiguous-pin test passed 1 test in 0.275 s after the RUF001 escape fix; related documentation, template and
  skill tests passed 14 tests in 2.126 s.
- `mise exec -- task fast`: exit 0, 12 s.
- `mise exec -- task pre-push`: exit 0, 469 s, 547 passed, 0 skipped, 46 OpenSpec items.
- `mise exec -- task full`: exit 0, 466 s, 547 passed, 0 skipped, 46 OpenSpec items.
- `mise exec -- openspec validate --all`: 46 passed, 0 failed.

## Final Assessment

All checks passed. Ready for archive review under the advisory process; archive requires a separate explicit operator
command.
