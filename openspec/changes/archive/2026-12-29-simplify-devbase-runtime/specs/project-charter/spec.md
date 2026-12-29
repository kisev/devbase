# Spec Delta

## MODIFIED Requirements

### Requirement: Native execution and justified custom logic

The charter MUST prefer native execution by Task, prek, CI and selected tools. Custom logic
MUST be justified by a demonstrated problem, the limitation of a simpler option and a
proportionate remedy. DevBase MUST accept the native hook manager's limits without adding
a second hook manager. General agent workflows and skill distribution remain outside DevBase.

#### Scenario: A proposal repeats a native operation

- **WHEN** Task can already run a selected formatter
- **THEN** the charter gives no justification for an additional command dispatcher or installer CLI

#### Scenario: A native hook reports success without running its job

- **WHEN** a reproducible native skip makes a required check unreliable
- **THEN** the project retains the check in its mandatory gate and documents the hook limitation

#### Scenario: A hook use case exceeds native support

- **WHEN** a project requires uninterrupted access to unstaged edits during hook execution
- **THEN** guidance states the limitation and offers separate worktrees for concurrent edits
- **AND** DevBase supplies no index snapshots or worktree coordinator
