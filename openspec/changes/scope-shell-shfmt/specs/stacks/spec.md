# Spec Delta

## ADDED Requirements

### Requirement: Shell format checks share tracked file selection

With `shell.shfmt` selected, `dev:check-shell-shfmt` in `fast` and `full` MUST check existing
regular tracked `.sh` working copies once each. Both tree and staged checks MUST exclude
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

The generated and remote hooks MUST work offline with both default and `doublestar` matchers,
preserve the active index and check only added, changed or renamed eligible staged scripts
using their indexed bytes. Unselected components MUST skip the formatter.

#### Scenario: Partial staging in an alternate index

- **WHEN** `a/b/c/two words.sh` is malformed only in the alternate index
- **THEN** the hook fails even with a clean working copy and leaves both copies intact
- **AND** the reverse case passes the hook and fails the tree check

#### Scenario: Excluded changes only

- **WHEN** staged paths contain only deletions, symlinks, excluded scripts and unrelated files
- **THEN** neither hook invokes shfmt

### Requirement: Floating shell hooks support the previous synced engine

The floating remote MUST retain the legacy staged check until the consumer syncs an engine
with scoped shfmt support. It MUST NOT retry or mask a failing supported check.

#### Scenario: A remote advances before explicit sync

- **WHEN** the engine synced from `050f18096b29ba0fb629de01c06def12da96635b0759f2abad8395070755b6f1`
  encounters the new remote with a malformed staged root or nested script
- **THEN** the legacy check reports the failure once without a network request
- **AND** after explicit sync the same remote applies the new exclusions and index behavior
