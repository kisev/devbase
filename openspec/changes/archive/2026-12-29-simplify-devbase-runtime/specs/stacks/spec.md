# Spec Delta

## MODIFIED Requirements

### Requirement: Python profile includes uv and pytest components

The `python` profile MUST include `python.uv` and `python.pytest` alongside `python.ruff` and `python.ty`.
`python.uv` MUST pin `uv = "0.14.0"` and declare `uv lock --check` in `fast`/`full` with a `python.uv` hook;
`python.pytest` MUST pin `"pipx:pytest" = "9.2.0"` and declare `uv run pytest` in `pre-push`/`full` without a hook.

#### Scenario: Python preset generates uv and pytest checks

- **WHEN** a project selects the `python` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) and
  `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`), each selected check maps under `[profile_checks]` to a
  task in `full`, and the `python.uv` hook job is present

#### Scenario: Python pytest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for a project selecting `python.pytest`
- **THEN** `dev:check-python-pytest` is absent from `fast`, no `pytest` hook job exists, and the hook set stays
  deterministic and file-scoped

#### Scenario: Python components are individually selectable

- **WHEN** a project selects only `python.uv` or excludes `python.pytest` from the `python` preset
- **THEN** only selected component artifacts, generated tasks and hook jobs are materialized and unselected components
  produce none

### Requirement: TypeScript profile provides Oxc, tsc and Vitest components

The new optional `typescript` profile MUST include `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest`, materialize `.oxlintrc.json`/`.oxfmtrc.json` templates, and declare checks `oxlint .`,
`oxfmt --check .` and `tsc --noEmit` in `fast`/`full`, `vitest run` in `pre-push`/`full`, plus a `typescript.oxlint`
hook.

#### Scenario: TypeScript preset generates checks, templates and hook

- **WHEN** a project selects the `typescript` profile and runs `dev:sync`
- **THEN** tasks for `oxlint .`, `oxfmt --check .`, `tsc --noEmit` (`fast`/`full`) and `vitest run`
  (`pre-push`/`full`) are generated, `.oxlintrc.json` and `.oxfmtrc.json` are rendered without leftover placeholders,
  the `typescript.oxlint` hook job is present, and every selected check maps in `full`

#### Scenario: TypeScript components are selectable and excludable

- **WHEN** a project selects an individual `typescript.*` component or excludes `typescript.vitest`
- **THEN** only selected artifacts, generated tasks and hook jobs are materialized and unselected components produce
  none

#### Scenario: Vitest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for the `typescript` preset
- **THEN** `dev:check-typescript-vitest` is absent from `fast` and no hook exists for `typescript.oxfmt`,
  `typescript.tsc` or `typescript.vitest`

### Requirement: Shell format checks share tracked file selection

With `shell.shfmt` selected, `dev:check-shell-shfmt` in `fast` and `full` MUST check existing
regular tracked `.sh` working copies once each. Tree checks MUST exclude
`.git`, `.agents` and `.devbase` directories and honor `overrides.exclude` plus
`overrides.paths.shfmt`. Explicit paths MUST only narrow the selection. Empty selections
MUST pass without invoking shfmt. Git, configuration and tool failures MUST block the check.

#### Scenario: Installation and explicit paths

- **WHEN** `root.sh`, `a/b/c/two words.sh` and `vendor/tool.sh` are tracked with `vendor/**`
  excluded and untracked scripts appear in `.venv` and `node_modules`
- **THEN** only the first two scripts are checked, including when all paths are explicitly
  supplied with duplicates

#### Scenario: Project indentation

- **WHEN** a consumer excludes `core.editorconfig`, uses four spaces in `.editorconfig`
  and syncs twice at the same base revision
- **THEN** the config bytes survive, the second sync makes no changes and two-space
  indentation in a tracked conditional fails

### Requirement: Shell hooks check staged script content

Selected shell formatting hooks MUST pass matching staged scripts directly to shfmt in check
mode. Selection MUST use native file filters, including the delivered exclusions. No staged
Python file reader or alternate index manager is required. Tree checks retain their own selection.

#### Scenario: Partial staging in an alternate index

- **WHEN** a project invokes its hook with an alternate index and partial edits
- **THEN** native selection and restoration apply without an additional DevBase index reader

#### Scenario: Nested paths and project indentation

- **WHEN** a staged `a/b/c/two words.sh` conflicts with the project's indentation
- **THEN** the hook reports the formatting error without applying a fix

#### Scenario: Excluded changes only

- **WHEN** the staged list contains only deletions, excluded scripts and unrelated files
- **THEN** the formatter does not run

### Requirement: Tombi respects native per-check overrides

Selected `docs.tombi` MUST retain both offline lint and format checks in fast and full. Tree and staged
checks MUST honor native `[[overrides]]` and `[files]` exclusions in project-owned `tombi.toml`.
The native manager MUST pass matching root and nested files to each selected check.

#### Scenario: Preserve vendored formatting

- **WHEN** formatting is disabled for `vendor/**/pyproject.toml` and a matching file violates lint
- **THEN** lint fails and format passes in both scopes without writes

#### Scenario: Reverse the selection and mix files

- **WHEN** a root file disables only lint and a commonly excluded file is staged with it
- **THEN** the root file still fails formatting and the excluded path fails neither check

#### Scenario: Remote advances before resync

- **WHEN** the remote advances after setup
- **THEN** the delivered jobs keep handling nested paths with spaces offline

### Requirement: Optional offline uv schema validation

`overrides.tombi_uv` MUST accept only unique exact project-relative `pyproject.toml`
paths with `docs.tombi` selected. Ordinary lint and format MUST retain their coverage.
After successful lint the tree check MUST retain the additional offline Tombi batch for
opted-in paths in fast and full, respecting file and lint exclusions. Staged hooks MUST
use native Tombi lint and format only. Empty selections MUST add no invocation.

#### Scenario: Explicit scope and filters

- **WHEN** a root file and a nested path with spaces are opted in and format alone is disabled
- **THEN** a string `tool.uv.package` fails and a Boolean passes regardless of cache state
- **AND** files excluded from lint remain outside the extra validation

#### Scenario: Partial stage

- **WHEN** only the nested file is staged and it violates a rule exclusive to the extra uv schema
- **THEN** the staged jobs run ordinary Tombi checks and invoke no schema helper
- **AND** fast and full still detect that violation on the corresponding working copy

### Requirement: Staged path readers see indexed content

For ordinary partially staged text files, the native manager MUST run eligible checks against
the staged version and restore pending edits on normal success or failure. DevBase MUST expose
the manager's own limitations, including temporary worktree changes. Tree jobs MUST retain
working-copy semantics. No independent byte, mode, filter or crash recovery guarantee is added.

#### Scenario: Split edits

- **WHEN** an ordinary Python file has a lint failure only in its staged version
- **THEN** the commit fails and the pending fix is restored
- **AND** reversing the inputs permits commit while the tree linter still sees the pending error

### Requirement: Go formatting check propagates gofmt failures

The generated `go.fmt` check MUST execute `files=$(gofmt -l .) && test -z "$files"` without redirecting stderr into
stdout. It MUST succeed only when `gofmt -l .` exits zero and prints no unformatted file names. A non-zero `gofmt`
status MUST fail the check with its diagnostic on stderr, and a non-empty formatted-file list at exit zero MUST fail the
check.

#### Scenario: Formatted sources pass

- **WHEN** `gofmt -l .` exits zero with empty stdout and the generated `dev:check-go-gofmt` task runs through native
  Task
- **THEN** the task exits zero and reports no formatting failure

#### Scenario: Unformatted sources fail

- **WHEN** `gofmt -l .` exits zero and lists an unformatted Go file on stdout
- **THEN** the task exits non-zero

#### Scenario: Syntax error preserves failure and stderr

- **WHEN** `gofmt -l .` exits with status 2, writes a syntax diagnostic to stderr and leaves stdout empty
- **THEN** the task exits non-zero with the `gofmt` status and the diagnostic remains visible on stderr

#### Scenario: Missing gofmt preserves failure and stderr

- **WHEN** `gofmt` is absent from the task environment so the shell reports command not found on stderr with empty
  stdout
- **THEN** the task exits non-zero and the command-not-found diagnostic remains visible on stderr

#### Scenario: Tiers preserve gofmt failures in a synthetic consumer

- **WHEN** a synthetic project maps `go.gofmt` to `dev:check-go-gofmt` in `fast` and `full` and runs those tiers for
  each of the four cases
- **THEN** only the formatted case passes and every failing case exits non-zero with its stderr diagnostic preserved

#### Scenario: Standard Go hook remains unchanged

- **WHEN** staged Go files include a path with spaces
- **THEN** the configured hook passes each matching path as one argument to `gofmt -l`
- **AND** both tool errors and listed formatting violations block the commit
