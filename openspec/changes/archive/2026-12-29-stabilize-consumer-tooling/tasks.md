# Tasks

## 1. Manifest layout

- [x] 1.1 With no dependency, own `scripts/devbase.py`, `tests/test_manifest_layout.py`
  `tests/test_docs_examples.py` (revision-only fixture) and `docs/{en,ru}/how-to/adopt-components.md`.
  Wrap identifier arrays deterministically.
  Run the dedicated tests for ordering, escaping and width, plus real Oxfmt 0.84.0 and
  a no-op sync preview in a disposable consumer before handing shared paths to 2.1.

## 2. Isolated checks

- [x] 2.1 After 1.1, own the same engine and guides plus `remote/taskfile.yml` and
  `tests/test_isolated_runtime.py`. Reuse the launcher's captured cache home for verified
  runtime access. Run dedicated tests for paired isolated checks and ordinary offline hooks,
  unsafe and corrupted caches, and the existing launcher tests. Validate OpenSpec and hand
  off checksum review, root sync, release notes and merge gates to integration.
