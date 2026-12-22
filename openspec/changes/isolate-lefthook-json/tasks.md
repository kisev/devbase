# Tasks

## 1. Configuration inspection

- [x] 1.1 After `isolate-staged-hook-inputs`, one owner serially updates `_launcher` in
  `scripts/devbase_hooks.py`, `tests/test_runtime_hooks.py`, `docs/{en,ru}/reference/cli.md` and
  `changelog/{en,ru}.md`. Isolate verbose inspection only. Verify real Git hooks with and without
  verbosity, staged failures, malformed dumps, lint and strict OpenSpec in an isolated export.
