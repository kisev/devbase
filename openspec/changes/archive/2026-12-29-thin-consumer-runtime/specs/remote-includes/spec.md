# Spec Delta

## MODIFIED Requirements

### Requirement: Remote lefthook entrypoint respects selected components

DevBase MUST supply shared Lefthook jobs through native `remotes` with automatic acquisition disabled.
The installed Git hook MUST verify required runtime and remote inputs before launching Lefthook and
propagate failures. Project jobs and linked worktrees MUST remain supported.

#### Scenario: Selected component hooks run and unselected hooks skip

- **WHEN** staged files match selected and unselected components
- **THEN** only selected jobs run and any configuration, launcher or selected tool error blocks commit

#### Scenario: Core lefthook exclusion is respected

- **WHEN** `core.lefthook` is excluded
- **THEN** core hook jobs skip and independent selected jobs still run

#### Scenario: Remote input loss

- **WHEN** a required remote is missing or changed in a linked worktree, even on an empty commit
- **THEN** the installed hook blocks before Lefthook without attempting a fetch or running changed jobs

### Requirement: Setup task acquires the base on demand without persistent checkout

`dev:setup` MUST obtain the selected ref temporarily for new projects, initialize missing inputs, sync,
populate the external runtime and install shared Git hooks. Existing thin projects MUST restore the exact
manifest commit without changing project bytes. No checkout, symlink or source path is required.

#### Scenario: Fresh project setup works without local checkout

- **WHEN** a project with native Task and Lefthook entrypoints runs setup
- **THEN** checks and installed hooks work offline and the temporary checkout is removed

#### Scenario: Network failure fails closed

- **WHEN** the required revision cannot be obtained
- **THEN** setup fails explicitly without substituting another revision

#### Scenario: Bare and existing projects run gates

- **WHEN** setup completes
- **THEN** gates and all three tiers work with project tasks, mappings and overrides preserved

#### Scenario: Clone after main advances

- **WHEN** setup runs with an empty cache and a manifest pinned to a previous main revision
- **THEN** it restores that revision and only explicit sync follows main

### Requirement: Repository and skill are self-describing

Repository guidance MUST document the native Task include, local offline Lefthook entrypoint, explicit
setup, restoration and update independently of optional skills.

#### Scenario: Agent given only repository URL can integrate

- **WHEN** an agent reads the repository README and guides
- **THEN** it can adopt main, a release tag or a full commit and install hooks without a local checkout

## ADDED Requirements

### Requirement: Offline dispatch is revision-bound

After setup, `task --offline` MUST support selected checks, gates, measurement and tiers without a
DevBase fetch, including nested invocations. CI MUST select the verified Taskfile before Task parses
its includes. Project-owned tier overrides MUST retain precedence.

#### Scenario: Missing include cache

- **WHEN** an installed shared hook lacks the required Task include
- **THEN** it exits non-zero without attempting any network access
