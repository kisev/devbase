# Spec Delta

## ADDED Requirements

### Requirement: Pre-commit checks the active index before file filtering

The installed pre-commit launcher and `dev:staged` MUST inspect non-deleted staged
destinations before Lefthook filters them. They MUST fail with each missing path.
They MUST preserve offline preflight, alternate indexes, project jobs, explicit
`stage_fixed` behavior and linked worktree identity. Read-only validation MUST leave
the user's index and working files intact on success and failure.

#### Scenario: Mixed destinations

- **WHEN** an index includes a rename with spaces, missing working copies and a deletion
- **THEN** each missing destination is reported and the deletion needs no working copy

#### Scenario: Empty or unborn branch

- **WHEN** an unborn repository stages a file before its first commit
- **THEN** shared and project readers receive indexed content without a stash
- **AND** an empty commit still requires the synced runtime

#### Scenario: Linked worktree and recovery

- **WHEN** a linked worktree uses a separate active index and a job fails
- **THEN** both indexes and the original edits survive and a corrected retry succeeds
