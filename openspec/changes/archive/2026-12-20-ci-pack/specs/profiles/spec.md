# Profiles Specification (delta)

## Purpose

Adds an additive requirement for the optional `ci` profile over the centralized component catalog while preserving the
existing `core`-always-applies, component-selectability and gate-integrity contracts.

## ADDED Requirements

### Requirement: Optional ci profile extends the centralized profile catalog

The profile catalog MUST add optional profile `ci` as an additive preset over `ci.actionlint`, `ci.zizmor` and
`ci.github` in `scripts/devbase.py`; `core` always applies and existing optional profiles stay unchanged. `ci` MUST equal
selecting its components explicitly, components MUST be selectable/excludable, unselected components MUST NOT materialize
artifacts, checks or hooks, and unknown profiles MUST fail before writes. CI metadata MUST stay centralized without
declarative manifests.

#### Scenario: CI profile preset equals explicit components

- **WHEN** a project selects the `ci` profile and another selects all three CI components explicitly
- **THEN** both receive identical artifacts, generated tasks, hooks and manifest components

#### Scenario: CI components respect exclusion and unselected behavior

- **WHEN** a project excludes a CI component or does not select `ci`
- **THEN** only the effective selection materializes artifacts/checks/hooks and no unselected CI output appears

#### Scenario: Existing profiles and gating remain unchanged

- **WHEN** profiles, components and gates are inspected after adding `ci`
- **THEN** existing profile presets (`docs`, `shell`, `python`, `rust`, `node`) and required gates stay intact, unknown
  profiles still fail before writes, and selected CI checks are mapped in `full` without weakening existing checks

#### Scenario: CI metadata remains centralized

- **WHEN** the repository is inspected for declarative profile/component files
- **THEN** no `stacks/ci/profile.toml` or `stacks/ci/components/*.toml` exists and CI metadata is defined in the
  centralized catalog, `stacks/ci/checks.toml`, `templates/hooks/` and canonical pin files
