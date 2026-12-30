# Spec Delta

## MODIFIED Requirements

### Requirement: Prevent mode changes during unstaged file handling

After DevBase 0.4.2, every installed POSIX hook MUST stop before prek 0.6.2 if recreating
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
- **THEN** the hook passes control to prek and preserves native file selection and exit status
- **AND** untracked files, unchanged tracked files and fully staged files with no pending
  edits do not independently trigger a refusal

#### Scenario: Inspection fails

- **WHEN** the hook cannot determine the affected paths or read a required file's metadata
- **THEN** it reports an inspection error and stops before prek starts

#### Scenario: An existing remote branch would trigger a mode change

- **WHEN** a local branch advances an existing remote branch while a tracked file outside
  the job filters has unstaged edits and mode `0600` under umask `002`
- **THEN** pre-push fails before launching prek and identifies the path without changing its mode
- **AND** no project job runs and the remote branch stays at its previous commit

#### Scenario: Protection precedes native event selection

- **WHEN** Git invokes a protected hook with an unsafe worktree, even for an update
  that would otherwise trigger no project job
- **THEN** the guard refuses the hook without reading its standard input or starting prek
- **AND** the guide makes clear that this can stop a push without new commits

#### Scenario: An event occurs after a Git operation

- **WHEN** a selected post-event hook detects a mode risk
- **THEN** it reports the refusal and leaves the pending edit untouched by prek
- **AND** the guide explains that refusal cannot reverse the completed Git operation
