# Git hook entrypoints

## ADDED Requirements

### Requirement: Git wrapper inventory matches effective Lefthook configuration

`dev:setup` MUST install executable pre-commit and each configured commit-msg and pre-push
wrapper. Offline `dev:hook-check` MUST verify the actual Git paths, exact contents and executable
status without writing, using the runtime bound to the synced `base_source.commit`.

#### Scenario: Clean clone

- **WHEN** a clone with all three groups runs setup twice
- **THEN** Git can invoke all three and the second installation preserves their contents

#### Scenario: Invalid installation

- **WHEN** a required wrapper is absent, changed, linked or non-executable
- **THEN** offline verification fails and identifies the path without repairing it

### Requirement: Native hook execution preserves Git inputs

Installed hooks MUST verify offline prerequisites before project execution, preserve Git arguments,
stdin and active index, run each eligible project and personal job once and propagate failure.
Recursive entry and disabled launchers MUST fail explicitly.

#### Scenario: Commit checks

- **WHEN** Git runs pre-commit with an empty or alternate index
- **THEN** preflight blocks missing runtime and staged jobs use the active index when ready

#### Scenario: Message validation

- **WHEN** Git passes a message path containing spaces
- **THEN** the configured job sees that path and a rejected message blocks the commit

#### Scenario: Push verification

- **WHEN** Git supplies remote arguments and ref updates to pre-push
- **THEN** the project receives those inputs and a failing verification task blocks after one run

### Requirement: Shared hook migration protects existing installations

Setup MUST support preview and explicit approval for migrating proven stock Lefthook wrappers.
It MUST preserve unknown hooks, unrelated files and conflicting launchers, diagnose conflicts
and protect incompatible sibling worktrees.

#### Scenario: Reviewed transition

- **WHEN** compatible linked worktrees share stock wrappers
- **THEN** preview leaves them intact and approved setup yields working hooks in both worktrees

#### Scenario: Unsafe transition

- **WHEN** a hook is customized, a launcher conflicts or a sibling cannot use the new entrypoints
- **THEN** setup reports the conflict without replacing shared hooks or the conflicting launcher
