# Owned paths

Every task MUST declare the owned paths it may create, modify or delete before implementation starts. Owned paths are
the task's write set.

## Rules

- Name concrete files or narrow globs (for example `src/app/sync.py` or `tests/test_sync*.py`).
- A path MUST have exactly one owning task for the lifetime of the change. If two tasks need the same path, the plan
  MUST sequence them, assign the shared edit to one task, or move the shared surface into a preceding contract task.
- Tasks with overlapping owned paths are **not independently parallelizable**. Treat them as ordered until ownership is
  split.
- A task with no declared owned paths is not ready for parallel dispatch. Piggybacking an undeclared edit into another
  task is a planning defect.
- Read-only dependencies do not need to appear in owned paths, but the task record SHOULD name the contract it reads.
- Generated files and other shared surfaces are listed in both **Owned paths** and **Serialization points** when their
  ownership must be ordered across tasks.

## Anti-patterns

- Writing a directory such as `src/` or `docs/` when only a few files are touched.
- Two independent tasks both claiming `taskfile.yml`, `package.json`, `Cargo.toml`, `pyproject.toml` or a generated
  lock/index file.
- Hiding edits in "small cleanup" outside the declared write set.
