# Planning Rules Specification (delta)

## Purpose

Defines the OpenSpec authoring rules that make changes decomposable into small, independently mergeable tasks and safe
for parallel implementation.

## ADDED Requirements

### Requirement: Changes declare ownership and dependencies before implementation

Every OpenSpec change planned under DevBase rules MUST declare, before implementation starts: owned paths, task
dependencies, interface or contract changes, acceptance tests and serialization points for shared files or generated
artifacts.

#### Scenario: Complete planning record

- **WHEN** a change is proposed for parallel implementation
- **THEN** its planning artifacts name owned paths per task, dependencies between tasks, the contract each task relies
  on,
  its acceptance tests and any shared files requiring serialization

#### Scenario: Missing ownership blocks parallel dispatch

- **WHEN** a task has no declared owned paths or has overlapping paths with another independent task
- **THEN** the tasks are treated as not independently parallelizable until ownership is assigned or they are sequenced

### Requirement: Tasks are vertical mergeable slices

Tasks MUST represent vertical, independently mergeable slices rather than horizontal layers. Shared or generated
artifacts MUST have a single owning task or be explicitly ordered before dependent tasks.

#### Scenario: Shared surface is sequenced

- **WHEN** two proposed tasks both need to change a shared file such as a CLI registration or configuration schema
- **THEN** the plan assigns the shared change to one task or a preceding contract task and makes the other task depend
  on it

### Requirement: Ceremony is proportionate to change size

The planning rules MUST allow a minimal change record for small fixes while still requiring the affected paths,
verification and any deviation from shared behavior to be stated. Shared behavior changes MUST carry full delta specs.

#### Scenario: Small fix uses minimal record

- **WHEN** a change is a small bug fix with local impact
- **THEN** its record states the changed paths and verification without requiring a full design document, while a change
  to shared behavior still requires delta specs and design review
