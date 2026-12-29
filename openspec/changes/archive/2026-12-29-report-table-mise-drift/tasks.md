# Tasks

## 1. Exact and ambiguous mise pin warnings

- [x] 1.1 In `scripts/devbase.py`, compare a project pin string or a table with one exact string `version` against the
  canonical string, report the unchanged non-fatal `TOOL_DRIFT` warning on mismatch, and report a separate non-fatal
  `TOOL_AMBIGUOUS` warning naming only the tool for other present pin forms; verify with isolated `mise exec` execution
  of the targeted core unittest cases.
  - Owned paths: `scripts/devbase.py`, `tests/test_devbase_core.py`.
  - Dependencies: none.
  - Contract: exact string and table forms share drift/match semantics; ambiguous forms are distinct from a match and
    never echo pin values; backend-qualified keys, unselected tools, exit status and no-write behavior stay unchanged.
  - Acceptance tests: targeted `tests/test_devbase_core.py` cases for string drift, table drift parity, exact match for
    both forms, ambiguous table/list forms without value leakage, existing tool drift test, exit 0 on warnings and
    unchanged `mise.toml` bytes.
  - Serialization: one owner for `scripts/devbase.py`; `tests/test_devbase_core.py` is serialized with task 2 under this
    change author.

## 2. Coordinate Go gofmt test fixture with change #7

- [x] 2.1 Update the Go check fixture command and rendered-task expectation in `tests/test_devbase_core.py` at the Go
  fixture and generated-task assertions to `files=$(gofmt -l .) && test -z "$files"`; verify both expectations render
  the updated command without changing mise comparison behavior.
  - Owned paths: `tests/test_devbase_core.py`.
  - Dependencies: none; serialize after task 1 because the same test file is owned by one author.
  - Contract: contribution to #7 only; no Go behavior is added to the mise comparison specification.
  - Acceptance tests: isolated `mise exec` execution of the targeted core template/generated-check test expectations and
    the Go fixture command assertion.
  - Serialization: same file as task 1; complete sequentially to avoid overlapping edits.

## 3. Local verification of the vertical slice

- [x] 3.1 Run the targeted isolated `mise exec` unittest cases for tasks 1 and 2,
  `openspec validate report-table-mise-drift`, and `git diff --check` limited to owned paths; verify only owned paths
  changed and the OpenSpec artifacts validate.
  - Owned paths: `openspec/changes/report-table-mise-drift/`, `scripts/devbase.py`, `tests/test_devbase_core.py`.
  - Dependencies: tasks 1 and 2.
  - Contract: no shared gates, sync, manifest, changelog, docs, skill or commit operations in this change author's run.

## 4. Restrict exact comparison to canonical version syntax

- [x] 4.1 In `scripts/devbase.py`, accept only a string or table `version` value with three dot-separated ASCII numeric
  components for exact comparison; report ranges, `latest`, incomplete, empty, multiline and non-ASCII strings as
  `TOOL_AMBIGUOUS` without echoing values, and cover string/table examples, backend-qualified keys and calendar-like
  versions in targeted tests.
  - Owned paths: `scripts/devbase.py`, `tests/test_devbase_core.py`, `openspec/changes/report-table-mise-drift/`.
  - Dependencies: tasks 1 and 3.
  - Contract: both pin forms use the same exact-version guard; exit 0 and no-write behavior remain unchanged; delta and
    design state the restricted exact form.
  - Acceptance tests: isolated `mise exec` targeted cases for exact string/table drift and matches, backend-qualified
    drift, calendar-like matches, and non-echoing `TOOL_AMBIGUOUS` for range, `latest`, incomplete, empty, multiline,
    non-ASCII and list/table forms; validate the change and check owned diffs.

## 5. Integration work

- [x] 5.1 Integrator updated shared EN/RU CLI, toolchain, configuration and drift documentation, skill text and
  changelog for exact three-component ASCII pins and `TOOL_AMBIGUOUS` for ranges, `latest`, incomplete versions and
  other non-comparable forms without echoing values.
- [x] 5.2 Integrator ran standard local sync with repeated `No changes`, `task fast`, `openspec validate --all`, related
  documentation tests and diff checks for the combined changes.
- [x] 5.3 Integrator ran the combined `task pre-push` and `task full`, recorded measured results in both baseline pages,
  and completed advisory `openspec-verify-change` with `verification.md`.

## Workflow follow-up

- Archive, push, tags or history changes require a separate explicit operator command after the reviewed local commit.
