# Spec Delta

## ADDED Requirements

### Requirement: Private Task caches preserve runtime access

An isolated Linux online check MUST read the same private external runtime as ordinary setup,
verify it against the synced revision and digest before execution, and leave the ordinary Task
caches untouched. Both adoption guides MUST explain the risk of mixed ordinary loads.

#### Scenario: Cold check alongside a warm hook

- **WHEN** an isolated online `dev:check` and ordinary `task --offline dev:hook-check` run
  concurrently after ordinary setup with a reviewed include
- **THEN** both succeed repeatedly and the hook performs no remote Git operation

#### Scenario: Invalid external runtime

- **WHEN** the runtime is missing, unsafe or modified after setup
- **THEN** the isolated check fails before execution without fetching or repairing the runtime
