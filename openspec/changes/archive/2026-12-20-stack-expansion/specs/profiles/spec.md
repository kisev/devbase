# Profiles Specification (delta)

## Purpose

Adds an additive requirement for expanded stack presets over the centralized component catalog while preserving the
existing `core`-always-applies, component-selectability and gate-integrity contracts.

## ADDED Requirements

### Requirement: Expanded stack presets are additive selected-component profiles

The profile catalog MUST add optional `typescript` and `go` profiles and expand existing `python` and `rust` presets over
named components, while `core` always applies and existing `node`, `docs` and `shell` presets remain available.
Selecting a profile preset MUST be equivalent to selecting its components explicitly; unselected components MUST NOT
materialize artifacts, checks or hooks.

#### Scenario: Expanded presets equal their components

- **WHEN** a project selects the `python`, `rust`, `typescript` or `go` profile preset
- **THEN** it receives the same artifacts, generated tasks, hooks and tool requirements as selecting that preset's
  components explicitly

#### Scenario: Expanded profiles remain additive and isolated

- **WHEN** a project selects a subset that includes `typescript` or `go`
- **THEN** only selected profile artifacts, checks and hooks are materialized, unselected profile checks do not appear,
  and unknown profile names are rejected before writing any file

#### Scenario: Components remain individually selectable and excludable

- **WHEN** a project adds an individual expanded component or excludes a non-mandatory component from a preset
- **THEN** only the effective selection is materialized while required runtime components remain non-excludable

### Requirement: Stack metadata stays in the centralized catalog contract

Stack metadata MUST remain in `scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`),
`stacks/<profile>/checks.toml`, `templates/hooks/<component>.yml`, `core/tools.toml` and `mise.toml`. No declarative
`stacks/<profile>/profile.toml`, component fragments or `core/license-policy.toml` MAY be introduced. Every new check
MUST be a selected-component check mapped under `[profile_checks]` to a task in `full`.

#### Scenario: Centralized catalog boundary is preserved

- **WHEN** the repository and `scripts/devbase.py` are inspected after implementation
- **THEN** expanded metadata, artifacts, checks, hooks and pins live in the centralized catalog and existing
  `stacks/<profile>/checks.toml`, `templates/hooks/`, `core/tools.toml` and `mise.toml` files; no declarative
  `profile.toml`, component fragment or `core/license-policy.toml` exists and the engine remains standard-library only
  and offline

#### Scenario: Selected new checks cannot disappear from full

- **WHEN** a project selects a new Python, TypeScript, Rust or Go component check and omits its `[profile_checks]`
  mapping or removes its task from `full`
- **THEN** gate validation fails non-zero and names the missing component check, while excluding the component removes
  only its task and gate requirement

#### Scenario: Existing required gates remain mapped

- **WHEN** the change is validated against DevBase's own configuration and gate fixtures
- **THEN** no existing required check or control task is removed from `full`, and all existing profiles continue to
  render their declared checks and hooks unchanged
