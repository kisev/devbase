# Proposal

## Why

Hook tests currently validate hook setup and isolated behavior, but do not provide a compact
declaration that every required hook ID and command started and finished exactly once with exit code
zero. An expectation-driven test oracle will make missing, duplicate, skipped, unknown, exec-failed,
and body-failed jobs distinguishable without adding consumer jobs or changing hook stdout.

## What Changes

- Add a test-only declaration and matcher for group, ID, exact argv, condition, and mandatory
  status; reject unsupported declarations before launching Git hooks.
- Record ordered lifecycle outcomes and fail closed on missing, duplicate, unknown, mismatched,
  skipped-required, or unsuccessful required executions.
- Exercise all three Git hook groups, four independent marker refusals, the documented
  `project_task()` boundary, and fresh object/index reports across clones and index variants.
- Close the complete local Git environment before the fixture's first Git command and protect both
  synthetic and host global configuration files from writes.
- Preserve existing hook stdout and do not add mandatory project jobs or alter runtime hook
  behavior.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gates`: strengthen deterministic hook verification expectations without changing the existing
  hook contract or adding jobs.

## Impact

Changes are limited to new `tests/hook_expectations.py`, new `tests/test_hook_expectations.py`, and
this OpenSpec change. Tests use disposable repositories, synthetic configuration files, HOME, and
Task caches. `scripts/devbase_hooks.py`, `scripts/devbase.py`, runtime manifests, shared docs,
general checks, and required gates are out of scope.
