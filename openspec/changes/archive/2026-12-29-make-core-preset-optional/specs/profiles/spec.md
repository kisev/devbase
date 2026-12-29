# Spec Delta

## MODIFIED Requirements

### Requirement: Profiles are additive and explicit

A consuming repository MUST express selection in the root Taskfile. With neither variable set or with
only `DEVBASE_PROFILES` set, even to an empty list, selection MUST retain implicit `core`.
`DEVBASE_PRESETS` alone MUST use only listed presets, including an empty list. All practice bundles MUST be
optional in the explicit form. Artifacts of unselected components MUST NOT
be materialized.

#### Scenario: Selecting a subset of profiles

- **WHEN** a project selects `core`, `docs` and `python` in the root Taskfile
- **THEN** sync materializes only `core`, `docs` and `python` artifacts, and no `rust` or `node` artifacts appear

#### Scenario: Unknown profile is rejected

- **WHEN** the root Taskfile names a profile that DevBase does not provide
- **THEN** sync and check fail before writing any file and report the unknown profile name

### Requirement: Templates and checks are independently selectable components

Each profile MUST bundle named components for artifacts, checks or both. Projects MAY combine
presets and components and exclude optional members using Taskfile variables. Unselected practices
MUST produce no new files, hook jobs or check tasks. Required Task and sync infrastructure cannot be
excluded. Core MUST retain optional core.license and core.license-policy descriptors pointing to
packs/licenses/ without license domain logic.

#### Scenario: Optional tier component

- **WHEN** a project selects core explicitly or through historical profile settings
- **THEN** core.gates remains a member unless explicitly excluded
- **AND** a project without core can add core.gates independently of other practices

#### Scenario: Single component is attached

- **WHEN** a project selects only the `core` preset and one optional component
- **THEN** sync materializes the core artifacts plus only that component's artifacts, generates only its
  selected check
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
  with no check, `core.license-policy` is check-only with external verified inputs and no hook, and core
  neither imports license domain logic nor validates `spdx`

#### Scenario: DevBase dogfoods component selection

- **WHEN** DevBase itself syncs its managed files
- **THEN** its root Taskfile selects only the components it uses, selected license pack files remain
  verified runtime inputs,
  and its root configs are delivered settings distinct from the original templates

### Requirement: Expanded stack presets are additive selected-component profiles

The profile catalog MUST add optional `typescript` and `go` profiles and expand existing `python` and `rust`
presets over
named components, while `DEVBASE_PROFILES` keeps implicit `core` and existing `node`, `docs` and `shell` presets
remain available.
Selecting a profile preset MUST be equivalent to selecting its components explicitly; unselected components MUST NOT
materialize artifacts, checks or hooks.

#### Scenario: Expanded presets equal their components

- **WHEN** a project selects the `python`, `rust`, `typescript` or `go` profile preset
- **THEN** it receives the same artifacts, generated tasks, hooks and tool requirements as selecting that preset's
  components explicitly

#### Scenario: Expanded profiles remain additive and isolated

- **WHEN** a project selects a subset that includes `typescript` or `go`
- **THEN** only selected profile artifacts, checks and hooks appear in delivery output
- **AND** unknown profile names are rejected before writing any file

#### Scenario: Components remain individually selectable and excludable

- **WHEN** a project adds an individual expanded component or excludes a non-mandatory component from a preset
- **THEN** only the effective selection is materialized while required runtime components remain non-excludable

### Requirement: Optional ci profile extends the centralized profile catalog

The optional ci preset MUST equal explicit ci.actionlint, ci.zizmor and ci.github selection.
Legacy profiles MUST retain implicit core. Other presets stay unchanged. CI components MUST be
selectable and excludable. New delivery output MUST omit unselected jobs, files and checks. Reject unknown names
before writes. Keep metadata centralized in scripts/devbase.py without declarative manifests.

#### Scenario: CI profile preset equals explicit components

- **WHEN** a project selects the `ci` profile and another selects all three CI components explicitly
- **THEN** both receive identical artifacts, generated tasks, hooks and effective component selections

#### Scenario: CI components respect exclusion and unselected behavior

- **WHEN** a project excludes a CI component or does not select `ci`
- **THEN** only the effective selection materializes artifacts/checks/hooks and no unselected CI output appears

#### Scenario: Existing profiles and gating remain unchanged

- **WHEN** profiles, components and gates are inspected after adding `ci`
- **THEN** existing profile presets (`docs`, `shell`, `python`, `rust`, `node`) and required gates stay
  intact, unknown
  profiles still fail before writes, and tier adopters retain selected CI checks in `full`

#### Scenario: CI metadata remains centralized

- **WHEN** the repository is inspected for declarative profile/component files
- **THEN** no `stacks/ci/profile.toml` or `stacks/ci/components/*.toml` exists and CI metadata is defined in the
  centralized catalog, `stacks/ci/checks.toml`, `templates/hooks/` and canonical pin files

## ADDED Requirements

### Requirement: Explicit selection without inherited practices

Projects MAY use `DEVBASE_PRESETS` instead of `DEVBASE_PROFILES`.
The effective selection MUST combine listed preset members and explicit components, subtract exclusions
and retain technical prerequisites. Keep project checks. Only explicit updates
MAY advance preset definitions. Preview MUST show selection, prerequisites and destinations.

#### Scenario: Explicit Ruff and its staged jobs

- **WHEN** a project uses `DEVBASE_PRESETS: []` and `DEVBASE_COMPONENTS: ["python.ruff"]` with the documented
  hook entrypoint
- **THEN** it gets Ruff settings, lint, formatting and the selected staged jobs plus their technical prerequisites
- **AND** it gets no license file, license scan, EditorConfig, CI, unrelated hook jobs or test runner
- **AND** setup, sync and check work with no fast, pre-push or full tasks and no tier mappings
- **AND** direct and staged Ruff checks still report failures

#### Scenario: A project selects tiers independently

- **WHEN** the same project explicitly adds core.gates
- **THEN** it adopts fast, pre-push and full without adding unrelated core practices
- **AND** missing required tier coverage is reported and no Git pre-push hook is implied

#### Scenario: Pure preset and mixed selection on upgrade

- **WHEN** a Python preset gains a check and another project adds shell formatting and excludes pytest
- **THEN** explicit update includes the new member for both unless excluded, respects the extra formatter and
  exclusion
- **AND** a project using only explicit components does not inherit the new preset member
- **AND** a missing mapping in existing gate configuration is reported without silently rewriting project policy

#### Scenario: Safe compatibility

- **WHEN** a migrated project omits both variables or sets only DEVBASE_PROFILES, even to an empty list
- **THEN** it retains implicit core, previous defaults, explicit exclusions and existing project-owned gates
- **AND** mixing DEVBASE_PROFILES and DEVBASE_PRESETS or using unknown names fails before writes

#### Scenario: A project stops selecting Ruff

- **WHEN** a project with an edited ruff.toml and its own pre-commit job removes Ruff from selection
- **THEN** the offer excludes Ruff, the existing settings remain in Git and no project job is deleted
- **AND** the maintainer can reconcile obsolete checks in the reviewed project update

#### Scenario: No accidental removal of mandatory checks

- **WHEN** selected tool prerequisites are unavailable or the existing full gate requires a deselected practice
- **THEN** validation reports the inconsistency without silently dropping checks or installing unrelated presets
