# Spec Delta

## MODIFIED Requirements

### Requirement: Profiles are additive and explicit

A consuming project MUST declare its profile selection in the root Taskfile through
`DEVBASE_PROFILES`. Historical selections and omission MUST retain implicit core.
Only the resulting selection and technical prerequisites may be delivered.

#### Scenario: Selecting a subset of profiles

- **WHEN** the project selects core, docs and Python
- **THEN** no Rust or Node defaults are delivered

#### Scenario: Unknown profile is rejected

- **WHEN** a Taskfile selects an unknown profile
- **THEN** setup, sync and check name the error before writing project files

### Requirement: Templates and checks are independently selectable components

Each profile MUST be composed of named components bundling template artifacts, checks or both.
The root Taskfile MUST accept `DEVBASE_PROFILES`, `DEVBASE_COMPONENTS` and `DEVBASE_EXCLUDE_COMPONENTS`.
Unselected components MUST NOT materialize artifacts, hook jobs or check tasks, and mandatory runtime components MUST
NOT be excludable. `core` MUST include thin excludable descriptors `core.license` and `core.license-policy` pointing at
`packs/licenses/` without core license domain logic.

#### Scenario: Optional tier component

- **WHEN** a project takes the core preset
- **THEN** core.gates is included by default and can be excluded through DEVBASE_EXCLUDE_COMPONENTS
- **AND** exclusions never remove existing project checks or change merge policy automatically

#### Scenario: Single component is attached

- **WHEN** a project selects only the `core` preset and one optional component
- **THEN** sync materializes the core artifacts plus only that component's artifacts, generates only its selected check
  tasks and hook jobs, and produces no other profile artifacts

#### Scenario: Profile preset is equivalent to its components

- **WHEN** a project selects a profile preset whose components are selected explicitly instead
- **THEN** it receives the same artifacts, checks and hook jobs

#### Scenario: Component exclusion is explicit and safe

- **WHEN** a project excludes `core.license` or `core.license-policy` from the `core` preset
- **THEN** the excluded component's `LICENSE` destination or license check task and gate requirement are omitted while
  the other core components remain; excluding a mandatory runtime component fails before writing any file

#### Scenario: License components stay thin catalog descriptors

- **WHEN** `core.license` and `core.license-policy` catalog descriptors are inspected
- **THEN** both point at `packs/licenses/`, `core.license` renders MIT `LICENSE` from `packs/licenses/LICENSE.tmpl`
  with no check, `core.license-policy` is check-only with no artifact beyond verified pack inputs and no hook, and core
  neither imports license domain logic nor validates `spdx`

#### Scenario: DevBase dogfoods component selection

- **WHEN** DevBase itself syncs its managed files
- **THEN** its root Taskfile selects only the components it uses and its license pack uses verified inputs
- **AND** delivered root settings remain distinct from the original templates

### Requirement: Project overrides cannot silently weaken shared gates

A project MAY declare tool exclusions, path filters and project-specific extensions in the root Taskfile or
native tool settings.
Project configuration MUST NOT remove required checks or change shared gate semantics silently; any intentional
deviation MUST be recorded in the project's OpenSpec change.

#### Scenario: Path exclusion is preserved

- **WHEN** a project excludes a vendored directory from a linter in the root Taskfile or native tool settings
- **THEN** the effective configuration excludes that path while retaining the profile's rule set

#### Scenario: Attempt to drop a required check

- **WHEN** a project override would remove a check that the shared profile marks required
- **THEN** validation reports the conflicting override instead of producing a weakened gate

### Requirement: Profiles define executable check contracts

Profiles MUST declare executable checks and their placement when tiers are enabled.
Selected checks MUST be directly callable and propagate blocking failures. Only tier adopters
MUST map every selected check to full. Dispatch MUST reject unknown or unselected checks.
core.license is artifact-only. The selected license report MUST remain advisory and its
automatic tier placement is limited to pre-push and full.

#### Scenario: Python profile includes its declared checks

- **WHEN** a tiered Python project declares lint, format and type checks
- **THEN** the mapping invokes each check in full

#### Scenario: Rust profile cannot omit clippy

- **WHEN** a tiered Rust project declares lint coverage
- **THEN** the mapping invokes clippy alongside formatting

#### Scenario: License policy check contract is pre-push/full only

- **WHEN** license reporting and tiers are selected
- **THEN** `dev:check-core-license-policy` runs in pre-push and full without fast or staged hooks

#### Scenario: Core license check contract declares exact command and tiers

- **WHEN** the tiered core check contract is resolved
- **THEN** the verified pack CLI receives `licenses --project .` in pre-push and full as an advisory report
- **AND** `core.license` has no check

#### Scenario: Profile check missing from full is rejected

- **WHEN** a tier adopter lacks a required mapping or full entry
- **THEN** validation fails naming the check

#### Scenario: Invalid request

- **WHEN** a caller directly requests an unknown or unselected check
- **THEN** dispatch fails without invoking a tool or treating a missing check as success

### Requirement: Stack metadata stays in the centralized catalog contract

Stack metadata MUST remain in `scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`),
`stacks/<profile>/checks.toml`, `templates/hooks/<component>.yml`, `core/tools.toml` and `mise.toml`. No declarative
`stacks/<profile>/profile.toml`, component fragments or `core/license-policy.toml` MAY be introduced. Every new check
MUST be directly available when selected and mapped to `full` for tier adopters.

#### Scenario: Centralized catalog boundary is preserved

- **WHEN** the repository and `scripts/devbase.py` are inspected after implementation
- **THEN** expanded metadata, artifacts, checks, hooks and pins live in the centralized catalog and existing
  `stacks/<profile>/checks.toml`, `templates/hooks/`, `core/tools.toml` and `mise.toml` files; no declarative
  `profile.toml`, component fragment or `core/license-policy.toml` exists and the engine remains standard-library only
  and offline

#### Scenario: Selected new checks cannot disappear from full

- **WHEN** a tiered project selects a new Python, TypeScript, Rust or Go component check and omits its Taskfile
  mapping or removes its task from `full`
- **THEN** gate validation fails non-zero and names the missing component check, while excluding the component removes
  only its task and gate requirement

#### Scenario: Existing required gates remain mapped

- **WHEN** the change is validated against DevBase's own configuration and gate fixtures
- **THEN** no existing required check or control task is removed from `full`, and all existing profiles continue to
  render their declared checks and hooks unchanged

### Requirement: Optional ci profile extends the centralized profile catalog

The profile catalog MUST add optional profile `ci` as an additive preset over `ci.actionlint`, `ci.zizmor` and
`ci.github` in `scripts/devbase.py`; `core` always applies and existing optional profiles stay unchanged. `ci`
MUST equal
selecting its components explicitly, components MUST be selectable/excludable, unselected components MUST NOT
materialize
artifacts, checks or hooks, and unknown profiles MUST fail before writes. CI metadata MUST stay centralized without
declarative manifests.

#### Scenario: CI profile preset equals explicit components

- **WHEN** a project selects the `ci` profile and another selects all three CI components explicitly
- **THEN** both receive identical artifacts, generated tasks, hooks and effective components

#### Scenario: CI components respect exclusion and unselected behavior

- **WHEN** a project excludes a CI component or does not select `ci`
- **THEN** only the effective selection materializes artifacts/checks/hooks and no unselected CI output appears

#### Scenario: Existing profiles and gating remain unchanged

- **WHEN** profiles, components and gates are inspected after adding `ci`
- **THEN** existing profile presets (`docs`, `shell`, `python`, `rust`, `node`) and required gates stay intact, unknown
  profiles still fail before writes, and tier adopters retain selected CI checks in `full`

#### Scenario: CI metadata remains centralized

- **WHEN** the repository is inspected for declarative profile/component files
- **THEN** no `stacks/ci/profile.toml` or `stacks/ci/components/*.toml` exists and CI metadata is defined in the
  centralized catalog, `stacks/ci/checks.toml`, `templates/hooks/` and canonical pin files
