# profiles Specification

## Purpose

Lets consuming repositories compose the shared DevBase baseline from named profiles while keeping project-specific
exceptions explicit and reviewable.

## Requirements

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

### Requirement: Toolchain pins are installable and comparable

DevBase MUST publish a canonical tool version table for the profiles it supports. Every selected tool declaration MUST
resolve in the project's toolchain manager and install and invoke successfully in a clean environment. A consuming
repository's toolchain configuration MUST remain project-owned, and `dev:check` MUST report version drift without
silently rewriting it.

#### Scenario: Clean installation validates the baseline

- **WHEN** a clean environment installs the DevBase-selected tools
- **THEN** every declared registry identifier resolves, every binary starts, and no shim reports a missing version

#### Scenario: Drifted tool version is reported

- **WHEN** a project pins a tool version different from the canonical DevBase version
- **THEN** `dev:check` reports the tool name, project version and canonical version, and writes no files

#### Scenario: Exact string and table pins are compared identically

- **WHEN** one project pins a tool as a string and another pins the same tool in a table with one exact `version` string
  consisting of three dot-separated ASCII numeric components, including calendar-like versions and backend-qualified
  keys
- **THEN** both comparisons report the same `TOOL_DRIFT` warning when the versions differ, report no drift warning when
  they match, exit with the normal check status and do not rewrite `mise.toml`

#### Scenario: Ambiguous pin form is distinguished from a match

- **WHEN** a project has an ambiguous or non-comparable string or table pin for a canonical tool, such as a version
  range, `latest`, an incomplete version, an empty or multiline string, non-ASCII digits, a list of versions or a table
  without one exact string version
- **THEN** `dev:check` reports a separate `TOOL_AMBIGUOUS` warning naming the tool without echoing the pin value, does
  not report `TOOL_DRIFT` for that tool, exits with the normal check status and does not rewrite `mise.toml`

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

### Requirement: Shared tool versions match the local baseline

The catalog and applicable bootstrap pins MUST match Python `3.15.3`, Node `26.15.1`, Rust `1.100.1`, Tombi `1.12.1`,
markdownlint-cli2 `0.25.0`, Oxlint `1.99.0` and Oxfmt `0.84.0` in the project toolchain.

#### Scenario: Check after explicit sync

- **WHEN** DevBase syncs twice against the same base revision with these pins
- **THEN** the second sync reports no changes and check reports no tool drift for those pins

### Requirement: Direct execution of literal checks

On a supporting synced revision following 0.3.0, a selected literal check such as Ruff lint,
Ruff format verification or Tombi format verification MUST reach its tool once from the public
check task without another Task invocation. It MUST preserve the project root, literal arguments,
environment, output streams and success or failure. Existing project overrides and ordered gate
execution MUST retain precedence. Literal dispatch MUST NOT require added tools or online provisioning.

#### Scenario: Direct Ruff check from a consumer

- **WHEN** a project with a space in its path runs task --offline dev:check-python-ruff-check
- **THEN** the selected lint command runs once in the project root with arguments check and dot
- **AND** no nested Task process or generated Taskfile is needed for that invocation

#### Scenario: Tool failure

- **WHEN** the selected executable is missing or returns a failure
- **THEN** the public check fails with actionable diagnostics and a real gate stops at that position

#### Scenario: Complex command keeps native behavior

- **WHEN** a command depends on quoting, pipelines, expansion or a project wrapper
- **THEN** its arguments, working directory, output, failure and ordering match the previous supported behavior
- **AND** a failing gofmt command cannot be mistaken for an empty successful listing

#### Scenario: Refusal before tool launch

- **WHEN** selection excludes a requested check or the verified runtime is missing, stale or altered
- **THEN** the request fails before the tool executes and never attempts a network repair

### Requirement: Native hook tool selection

On a supporting revision after 0.3.0, DevBase MUST use a pinned prek for selected hooks and
replace the core hook bundle and validation check with `core.prek` and `core.prek-validate`.
Projects MUST be able to exclude the core bundle without losing an independently selected hook.
The validator MUST check the root configuration explicitly when required.

#### Scenario: An independent hook still runs

- **WHEN** a project excludes the core hook bundle and selects Ruff hooks
- **THEN** the delivered configuration runs the selected Ruff checks without core-only jobs
- **AND** the project receives the necessary hook tool and instructions

#### Scenario: The expected file is absent

- **WHEN** a project with mandatory hook validation has no root `.pre-commit-config.yaml`
- **THEN** validation fails even if discovery would have found zero configurations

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
