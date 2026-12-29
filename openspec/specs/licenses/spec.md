# licenses Specification

## Purpose

Defines the optional standalone license pack, the default MIT project license artifact, the narrowed offline
dependency license policy and its `pre-push`/`full` integration. It replaces the earlier draft that mixed license
domain logic into the core engine, ran the check in `fast`, shipped a manifest hook and claimed Bun support.

## Requirements

### Requirement: License domain logic is isolated in a standalone pack

DevBase MUST use existing open-source tools for discovery and compatibility assessment. The optional
pack MAY adapt input and output and summarize evidence. It MUST NOT implement its own SPDX evaluator,
license rankings, package-specific permissions, compatibility matrix or lockfile license inference.
The generic engine MUST remain independent of licensing decisions.

#### Scenario: Pack changes stay in the pack

- **WHEN** an upstream tool is upgraded
- **THEN** its invocation and report adaptation remain in the pack, with regression cases in offline tests
- **AND** no licensing logic is copied into core, CI, hooks or project templates

### Requirement: License placeholders and components stay thin

Core MUST support generic `@@CONFIG:<dotted.path>@@` placeholders without license schema logic.
`core.license` and `core.license-policy` MUST point to pack inputs in the existing repository. The
standalone CLI MUST run from verified runtime inputs with `licenses --project .`.

#### Scenario: Generic config placeholders render LICENSE

- **WHEN** the template references the configured copyright holder and year
- **THEN** generic rendering resolves those fields without `license.spdx` validation

#### Scenario: Thin component descriptors point to pack files

- **WHEN** both license components are selected
- **THEN** sync renders `LICENSE` and includes the selected adapter and its inputs in runtime verification
- **AND** core neither imports the pack nor copies it into the project

### Requirement: Projects default to a fixed MIT license artifact

`core.license` MUST be a non-mandatory, artifact-only component in the `core` preset with no executable check. It MUST
render a fixed canonical MIT `LICENSE` from `packs/licenses/LICENSE.tmpl` using `[license] copyright_holder` and
`copyright_year` values rendered through generic placeholders. Core and the template MUST NOT require or validate a
`spdx` field; the license text is fixed MIT. The managed `LICENSE` MUST follow normal drift and conflict protection.

#### Scenario: Default core selection creates an MIT LICENSE

- **WHEN** a project selects the `core` preset with `[license] copyright_holder` and `copyright_year` configured and
  runs `dev:sync`
- **THEN** sync creates `LICENSE` containing the MIT license text with `Copyright (c) <year> <holder>` and records the
  destination in `.devbase/manifest.json`

#### Scenario: Existing project license is not overwritten

- **WHEN** a project has an unmanaged `LICENSE` file and `core.license` is selected
- **THEN** sync refuses to overwrite it and reports a conflict for `LICENSE`; the project can keep its license by
  excluding `core.license` or explicitly resolve the conflict with overwrite

#### Scenario: License component can be excluded

- **WHEN** a project sets `exclude_components` so that `core.license` is excluded
- **THEN** no `LICENSE` destination, check or gate requirement for `core.license` is materialized or required

### Requirement: Nonblocking license report

On a supporting synced revision after 0.3.0, the selected audit MUST report to the user without
vetoing development, push, CI, merge, publishing or release. The public task MUST return success
for every audit verdict, including confirmed incompatibility, and handled scanner failures.
It MUST distinguish successful task execution from completed analysis and from the findings.

#### Scenario: Confirmed conflict before release

- **WHEN** evidence for a shipped dependency confirms an incompatibility in the assessed use
- **THEN** the report prominently describes the affected artifact, evidence, uncertainty and next action
- **AND** subsequent tests, CI and release steps run without any mandatory license waiver or approval gate

#### Scenario: Scanner unavailable or assessment incomplete

- **WHEN** a provider is missing, times out, fails, emits malformed results or cannot cover a manifest
- **THEN** the report identifies the unavailable or partial assessment and the affected scope
- **AND** it preserves valid observations, never claims a clean scan and leaves subsequent work runnable

#### Scenario: Unrelated failure remains visible

- **WHEN** a test fails after a license warning or runtime integrity fails before any check can run
- **THEN** the real failure still blocks its normal path and is not converted into an audit warning

### Requirement: Evidence for actual use and distribution

The report MUST identify the project grant from available evidence, detected dependencies and
development tools, their uses, and the assessed delivery scope. It MUST distinguish reported
compatibility, potential obligations, supported conflicts and unknowns. It MUST cite tool evidence
and limits. A license name, lockfile entry, risk score or absence of findings alone MUST NOT
establish incompatibility, fulfillment of obligations or legal clearance.

#### Scenario: One package appears in many builds

- **WHEN** one dependency appears under several locks or target platforms
- **THEN** the report groups related findings and retains paths, versions and platform evidence
- **AND** it distinguishes occurrences from distinct issues

#### Scenario: Development tool versus distributed component

- **WHEN** one tool is used privately and a component with the same expression is bundled in a release
- **THEN** the report distinguishes both uses, states what supports the classification and highlights
  applicable conditions for the shipped component without inferring distribution from a lock alone

#### Scenario: Project license or usage unknown

- **WHEN** project terms are missing, ambiguous or different from the default MIT template, or usage is unclear
- **THEN** assessment uses observed terms or reports the gap without assuming MIT or silently excluding the item

### Requirement: Offline tools and evidence

The selected audit MUST use provisioned open-source tooling and local data without installing,
fetching or sending project contents. DevBase MUST demonstrate a working end-to-end compatibility
assessment for a supported example and disclose coverage limits for other cases. A tool that only
identifies licenses cannot alone satisfy this contract.

#### Scenario: Real compatibility evaluation

- **WHEN** the pack is verified against a known supported project and dependency pair offline
- **THEN** tool versions, data source, scoped inputs, expected result and actual explanation are recorded
- **AND** a missing provider or unsupported expression yields visible incomplete assessment

#### Scenario: A configured tool is outside the dependency graph

- **WHEN** project tooling is declared outside package locks and no grant can be obtained locally
- **THEN** the report names the uncovered tool and does not claim complete tool coverage

### Requirement: Legacy policy transition

A supporting revision MUST document the breaking report change in English and Russian. On update,
legacy policy lists, exceptions and mit-v1 settings MUST NOT re-enable enforcement or silently
change project files. Previously required lock paths MUST remain coverage expectations.
Older pinned revisions keep their original behavior. License artifact ownership remains independent.

#### Scenario: Existing consumer updates explicitly

- **WHEN** a project with an existing license, policy overrides and required locks migrates
- **THEN** the report identifies retired settings and missing coverage without requesting exceptions
- **AND** the guide shows how to identify remaining project-owned blockers and roll back the pin
