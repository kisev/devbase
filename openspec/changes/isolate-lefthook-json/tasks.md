# Tasks

## 1. Configuration inspection

- [x] 1.1 After `isolate-staged-hook-inputs`, one owner serially updates `_launcher` in
  `scripts/devbase_hooks.py`, `tests/test_runtime_hooks.py`, `docs/{en,ru}/reference/cli.md` and
  `changelog/{en,ru}.md`. Isolate verbose inspection only. Verify real Git hooks with and without
  verbosity, staged failures, malformed dumps, lint and strict OpenSpec in an isolated export.

## Advisory verification

At `5ffb4da`, 1/1 task, 1/1 requirement and 3/3 scenarios covered.
`scripts/devbase_hooks.py:145-166` isolates only the dump environment and validates JSON.
`tests/test_runtime_hooks.py:376-432` covers both verbosity settings, empty and populated
indexes, failing checks and invalid dump output. The implementation follows the design.
No critical findings, warnings, suggestions or skipped checks.
