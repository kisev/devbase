# Verification Report: diagnose-before-task

## Summary

| Dimension | Status |
| --- | --- |
| Completeness | 7/7 tasks complete |
| Correctness | 5/5 requirements and 16/16 scenarios covered |
| Coherence | Design and implementation consistent; no findings |

## Completeness

- **Task completion:** 7/7 tasks complete. The change artifacts, CLI implementation, CLI tests, protocol tests,
  localized documentation, shared documentation, baseline and aggregate checks are recorded in `tasks.md`.
- **Spec coverage:** All five added requirements and their 16 scenarios have implementation or test evidence below.

## Correctness

1. **Diagnostic entry runs read-only before Task:** `scripts/diagnose.py` is a standalone stdlib CLI. `tests/test_diagnose.py`
   exercises a trap-only PATH and index/split-index snapshots; no runtime/task imports or execution are required.
2. **Safe bounded reads refuse unsafe inputs:** `tests/test_diagnose.py` covers symlink, special, oversized and unsafe
   paths, Git-pointer role/name checks, and refusing hard-linked index identities before opening.
3. **One fail-closed JSON v1 document per handled invocation:** `tests/test_diagnose.py` covers handled and invalid UTF-8
   requests. `tests/test_diagnose_protocol.py` rejects absent, interrupted, truncated, duplicate, malformed and
   mismatched producer/request/status/exit responses. Existing output channels remain unchanged.
4. **Facts and unknown boundaries are separated:** CLI tests cover all four simultaneous causes, exact selected-catalog
   checks and executable names, explicit/compact gates, safe registered nested worktree evidence, and unknown outcomes
   for byte-only differences or opaque/external Git metadata. Secret-redaction and `core` subsection regressions are
   covered. `tests/test_diagnose_docs.py` checks the real CLI examples and matching EN/RU examples.
5. **Real negative controls prove no write, network or execution:** the CLI test uses a self-tested Python audit hook and
   trap binaries, then checks filesystem/index snapshots and absence of audit/trap events. Disposable Git fixtures are
   used for Git metadata and split-index evidence.

Aggregate verification on the unchanged pre-gate input: the 29 targeted tests passed; `mise exec -- task fast`,
`mise exec -- task dev:check`, `mise exec -- task pre-push`, `mise exec -- task full` and `openspec validate --all`
all exited 0. Pre-push and full each ran 586 tests and validated 49 OpenSpec items. Wall times for pre-push/full were
258.746/250.624 seconds; targeted, fast and dev:check wall times were not retained. The final baseline and this report
were added after the full gate; their Markdown checks and final `openspec validate --all` are recorded separately.

## Coherence

- The implementation follows the design's stdlib-only, no-Task/no-runtime, bounded-read and fail-closed JSON v1
  decisions. Static neighbor compatibility is restricted to the documented direct, trusted-root evidence; insufficient
  or ambiguous evidence remains unknown.
- Tests and docs follow the existing unittest and localized documentation patterns. No material pattern deviation found.
- No sync or manifest update is required: `scripts/diagnose.py` is not a runtime input, managed destination, or remote
  Taskfile command.

## Issues

### Critical

None.

### Warnings

None.

### Suggestions

None.

## Final assessment

All verification checks passed. No critical issues, warnings, suggestions or skipped applicable checks were identified.
The report does not claim arbitrary Git/Lefthook compatibility, OS-level isolation, consumer migration or hosted CI
verification.
