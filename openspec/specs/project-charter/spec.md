# project-charter Specification

## Purpose

Define which problems DevBase solves and how maintainers evaluate proposals to extend shared engineering practices.

## Requirements

### Requirement: Product scope and current behavior

DevBase MUST publish the same product charter in its English and Russian architecture guides.
It MUST define DevBase as a library of engineering templates and reusable components with simple
installation and updates, distinguish intended behavior from current contracts and identify the
consumer's synced base revision as the reference for installed behavior.

#### Scenario: An existing project reads the charter

- **WHEN** a project pinned to DevBase 0.2.0 evaluates a new practice
- **THEN** the guide explains how one improvement can reach multiple projects through explicit updates
- **AND** it distinguishes the existing mandatory core and managed-file checks from the target model
- **AND** the charter grants no permission to change a pinned project or bypass its checks

### Requirement: Independent component selection

The charter MUST give equal standing to a preset, an explicit component list and presets with
project additions or exclusions. The target MUST have no mandatory bundle of engineering practices.
A selected component can require the tools needed to perform its own job.

#### Scenario: A project selects only Ruff and its hook

- **WHEN** a maintainer evaluates the target installation for Ruff configuration and a pre-commit hook
- **THEN** the example includes Ruff and hook prerequisites without imposing CI, license scanning,
  a verification tier layout or an unrelated preset

#### Scenario: A project combines a preset and explicit choices

- **WHEN** the project selects a Python preset, adds a shell formatter and excludes a bundled test runner
- **THEN** the target includes the formatter and the remaining preset components without the test runner

### Requirement: Presets follow explicit updates

The charter MUST define membership against the chosen revision on each explicit update.
New preset members MUST be included by default, respecting explicit exclusions and preserving
independent selections. Merely running checks MUST NOT advance the selected revision.

#### Scenario: A preset gains a linter

- **WHEN** the same preset update reaches a default adopter and one that explicitly excludes the new linter
- **THEN** the first receives the linter and the second keeps its exclusion
- **AND** a project using only an explicit component list does not inherit the new preset member

### Requirement: Project ownership of delivered configuration

The charter MUST describe a Task include as the entry point for installation and updates.
The project owns editable settings at native paths. Git retains prior versions without a manifest.
A person or agent reviews the update in Git, reconciles customizations and checks the result. A local
difference alone MUST NOT be a failure
in the target model. Delivery MUST preserve work that Git cannot recover.

#### Scenario: A project customizes line length

- **WHEN** a project uses 120 columns and an updated Ruff template changes the Python target
- **THEN** the example retains 120 columns while taking the new target through review
- **AND** setup and checks preserve the reconciled file, while another explicit refresh may reoffer defaults
- **AND** required project checks and verification of executable inputs remain in force

#### Scenario: Git does not cover every destination

- **WHEN** an update adds a file or encounters uncommitted, untracked or ignored work at a destination
- **THEN** the example identifies new paths alongside the Git diff and protects existing work before writing
- **AND** it does not prescribe blanket forced overwrite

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
