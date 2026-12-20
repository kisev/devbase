# Profiles Specification (delta)

## Purpose

Adds an additive optional `security` profile over the centralized component catalog while preserving the existing
`core`-always-applies selection, component selectability/exclusion and required-gate contracts.

## ADDED Requirements

### Requirement: Optional security preset is additive and isolated

The profile catalog MUST add optional `security` with components `security.secrets` and `security.vulnerabilities`.
The `core` preset MUST remain unchanged with no security components, and selecting only `core` MUST NOT select the
`security` profile or its checks. Profile presets MUST equal their components, exclusions MUST remove only the excluded
component's task/gate requirement, and security metadata MUST stay in the centralized catalog without declarative
manifests or new tool pins.

#### Scenario: Core preset remains free of security components

- **WHEN** DevBase's catalog and a project selecting only `profiles = ["core"]` are inspected
- **THEN** `PROFILES` includes optional `security` after existing profiles, `COMPONENTS` includes `security.secrets`
  and `security.vulnerabilities` under the `security` profile, and the core-only project's components, tasks and gates
  contain no security entries

#### Scenario: Security preset matches explicit components

- **WHEN** a project selects the `security` preset and another selects `security.secrets` and
  `security.vulnerabilities` explicitly
- **THEN** both have equivalent effective components, generated tasks and gate requirements, and `core` components
  remain present in both

#### Scenario: Profile catalog boundary and pins stay intact

- **WHEN** the implementation metadata is reviewed
- **THEN** security profile/component/check metadata lives in `scripts/devbase.py`, `stacks/security/checks.toml` and
  `core/tools.toml` with `profile_tools.security = ["gitleaks", "trivy"]`, no declarative `profile.toml` or component
  fragments are added, and no existing tool version or `mise.toml` pin is changed
