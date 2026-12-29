# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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

## REMOVED Requirements

### Requirement: Dependency licenses follow narrowed policy tiers

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: SPDX expression evaluation follows a narrowed grammar

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: Project license policy overrides are explicit and reviewable

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: Project policy precedence and exception matching are explicit

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: Offline inventory adapters are limited to Node, Python and Rust

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Trivy inventory and unsupported manifests fail closed

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Python environments fail with actionable prerequisites

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Rust environments fail with actionable prerequisites

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: License check runs only in pre-push and full without a hook

**Reason**: The old contract made findings a condition of acceptance.

**Migration**: Keep the scheduled reporting task and follow the advisory exit contract.

### Requirement: License check stays required in full without a hook job

**Reason**: The old contract made findings a condition of acceptance.

**Migration**: Keep the scheduled reporting task and follow the advisory exit contract.

### Requirement: License policy uses the existing permissive toolchain only

**Reason**: The policy table and bespoke evaluator are retired.

**Migration**: Apply the tool selection, migration and verification requirements below.

### Requirement: License behavior is documented in both locales

**Reason**: The policy table and bespoke evaluator are retired.

**Migration**: Apply the tool selection, migration and verification requirements below.

### Requirement: License evidence is recorded in both baselines

**Reason**: The policy table and bespoke evaluator are retired.

**Migration**: Apply the tool selection, migration and verification requirements below.

### Requirement: Python inventory retains uv lock ownership

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: All platform versions require unambiguous Python evidence

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Cargo and pnpm inventories retain lock provenance

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Verified wheel evidence belongs to one uv lock

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Complete pnpm document coverage

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Missing uv evidence identifies incoming edges

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Grants retain provenance

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Cargo legacy alternatives are contextual

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Bundled setuptools test artifacts require proof

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Blue Oak permission is version-specific

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: npm inventory belongs to each package-lock

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Python fallback grants require complete evidence

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Required lock paths preserve complete discovery

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Contradictory uv ownership fails closed

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Unicode approval is specific to the reviewed grant

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: Reviewed historical Cargo license spellings

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: Offline pnpm package terms

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Bounded archive verification

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Required external evidence by owner

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Verified colorama grant

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.

### Requirement: Distinct wheel failures

**Reason**: This is an implementation rule for the retired custom evaluator.

**Migration**: Use upstream tool evidence. Report unsupported or incomplete coverage explicitly.

### Requirement: Useful pre-build results

**Reason**: The MIT-only decision engine mixed incomplete evidence with gate failure.

**Migration**: Use evidence for actual use and distribution, preserving uncertainty in the report.

### Requirement: Verified project license and scope

**Reason**: The MIT-only decision engine mixed incomplete evidence with gate failure.

**Migration**: Use evidence for actual use and distribution, preserving uncertainty in the report.

### Requirement: Complete evidence for each use

**Reason**: The MIT-only decision engine mixed incomplete evidence with gate failure.

**Migration**: Use evidence for actual use and distribution, preserving uncertainty in the report.

### Requirement: Delivery obligations

**Reason**: The MIT-only decision engine mixed incomplete evidence with gate failure.

**Migration**: Use evidence for actual use and distribution, preserving uncertainty in the report.

### Requirement: Evidence-aware SPDX and reporting

**Reason**: The MIT-only decision engine mixed incomplete evidence with gate failure.

**Migration**: Use evidence for actual use and distribution, preserving uncertainty in the report.

### Requirement: Selected license task stays in pre-push and full in explicit gates

**Reason**: The old contract made findings a condition of acceptance.

**Migration**: Keep the scheduled reporting task and follow the advisory exit contract.

### Requirement: Reserved UNKNOWN marker is rejected in allow configuration

**Reason**: DevBase no longer assigns permission by license name or override.

**Migration**: Use the advisory findings and legacy configuration guidance below.
