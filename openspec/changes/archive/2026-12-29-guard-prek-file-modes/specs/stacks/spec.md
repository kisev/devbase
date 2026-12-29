# Spec Delta

## MODIFIED Requirements

### Requirement: Staged path readers see indexed content

For ordinary partially staged text files that pass the temporary permission check,
the native manager MUST run eligible checks against the staged version and restore pending
edits on normal success or failure. DevBase MUST expose the manager's limitations, including
temporary worktree changes. Tree jobs MUST retain working-copy semantics. The check MUST NOT
attempt to restore files, alter the index or repair permissions.

#### Scenario: Split edits

- **WHEN** an ordinary Python file with safe permissions has a lint failure only in its staged version
- **THEN** the commit fails and the pending fix is restored
- **AND** reversing the inputs permits commit while the tree linter still sees the pending error

## ADDED Requirements

### Requirement: Prevent mode changes during unstaged file handling

After DevBase 0.4.0, installed POSIX commit hooks MUST stop before prek 0.6.2 if recreating
any tracked regular file with unstaged edits under the current umask could change its permissions
or inspection fails. They MUST use the active index regardless of job filters. Refusal MUST
preserve the worktree and index, explain the risk or error and name the path when known
without disclosing file contents.

#### Scenario: Unrelated tracked file would gain permissions

- **WHEN** only a Python file is staged and an unrelated tracked text file with unstaged
  edits has mode `0600` under umask `002` or `022`
- **THEN** the commit stops before prek hides edits, even if the Python job would pass
- **AND** the diagnostic identifies the text file and suggests a safe way to proceed

#### Scenario: Partial edit would gain or lose permissions

- **WHEN** a partially staged file has mode `0644` or `0755` under umask `002`,
  or mode `0664` under umask `022`
- **THEN** the hook refuses the operation before invoking prek
- **AND** the staged and unstaged bytes and the original permissions remain intact

#### Scenario: Ordinary work can proceed

- **WHEN** the affected regular files have modes compatible with their indexed executable
  bits and the current umask, including `0644` and `0755` under umask `022`
- **THEN** the hook runs the selected checks against staged content and propagates failures
- **AND** untracked files, unchanged tracked files and fully staged files with no pending
  edits do not independently trigger a refusal

#### Scenario: Inspection fails

- **WHEN** the hook cannot determine the affected paths or read a required file's metadata
- **THEN** it reports an inspection error and stops before prek starts
