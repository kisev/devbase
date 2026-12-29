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
The project owns editable configuration after delivery. A person or agent reviews the update in Git,
reconciles customizations and checks the result. A local difference alone MUST NOT be a failure
in the target model. Delivery MUST preserve work that Git cannot recover.

#### Scenario: A project customizes line length

- **WHEN** a project uses 120 columns and an updated Ruff template changes the Python target
- **THEN** the example retains 120 columns while taking the new target through review
- **AND** repeating the same update leaves the reconciled file intact
- **AND** required project checks and verification of executable inputs remain in force

#### Scenario: Git does not cover every destination

- **WHEN** an update adds a file or encounters uncommitted, untracked or ignored work at a destination
- **THEN** the example identifies new paths alongside the Git diff and protects existing work before writing
- **AND** it does not prescribe blanket forced overwrite

### Requirement: Native execution and justified custom logic

The charter MUST prefer native reuse and execution by Task, Lefthook, CI and the selected tools.
A proposal for custom logic MUST identify an observed problem, the limitation of a simpler native
solution and a proportionate, verifiable remedy. General agent workflows and skill distribution
remain outside DevBase.

#### Scenario: A proposal repeats a native operation

- **WHEN** an existing Task command can run the selected formatter with all required checks
- **THEN** the charter gives no justification for an additional command dispatcher or standalone installer CLI

#### Scenario: A native hook reports success without running its job

- **WHEN** a reproducible missing remote configuration silently skips a required check
- **THEN** a narrowly scoped guard can qualify if the proposal shows the native limitation,
  a failing example and a working control without duplicating hook scheduling
