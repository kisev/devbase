# Spec Delta

## ADDED Requirements

### Requirement: Docs site adopts the project Taskfile and native settings

The docs-site skeleton MUST select core, docs and CI in the root Taskfile, keep the configured
license holder, year and overrides, and supply native mise and prek files. Every selected
check MUST be in full. The quick start MUST explain setup and explicit reviewed updates.

#### Scenario: Rendered configuration works without hidden state

- **WHEN** the project runs setup and then checks offline
- **THEN** it uses the pinned Task include, native configuration paths and no `.devbase` tree

#### Scenario: Fast, pre-push and full stay consistent

- **WHEN** the project runs its tier tasks
- **THEN** full includes the selected checks and static build, pre-push includes the build and
  advisory license report, and fast excludes both
- **AND** the hooks, test, devbase-check and prek-validate tasks remain available

#### Scenario: Getting started

- **WHEN** the generated README is followed
- **THEN** setup works without a permanent local source checkout, fast checks without writing, and
  explicit sync is previewed before Git review
- **AND** the template contains no secret, stale core security task or mandatory SPDX setting

## REMOVED Requirements

### Requirement: Project skeleton preserves current config, gates and task contract

**Reason**: The skeleton no longer has a separate local tier file or a generated Taskfile.

**Migration**: Use the root include to initialize missing settings and preview explicit updates.
