# Spec Delta

## MODIFIED Requirements

### Requirement: Common skeleton implements current foundation contracts

The common skeleton MUST provide project-owned configuration, gates, Task and prek entrypoints,
mise pins, agents, a CI caller and bilingual guidance. Rendering MUST work offline without a mandatory
checkout parameter. One setup MUST initialize the external runtime and install hooks from the root
`.pre-commit-config.yaml` using native prek.

#### Scenario: Common skeleton renders, parses and preserves gates

- **WHEN** the common skeleton is rendered
- **THEN** TOML and YAML parse deterministically, all required tasks map into full, and bilingual
  README pages link to each other and describe Conventional Commits 1.0.0

#### Scenario: CI caller stays project-owned and invokes managed reusable workflows

- **WHEN** a rendered project syncs CI
- **THEN** managed workflows and setup action are created without rewriting `.github/workflows/ci.yml`

#### Scenario: Stack templates extend the common skeleton

- **WHEN** a stack overlays the common skeleton
- **THEN** it adds its profile, mapped checks, tier wrappers and permissive tools to core and CI
- **AND** the renderer leaves managed destinations to sync

#### Scenario: Common config and tool pins follow foundation contracts

- **WHEN** config and mise are rendered
- **THEN** defaults select core and CI without a local source, provide license holder/year without SPDX,
  overrides and no license policy lists, and pin Task, prek, Python, Gitleaks, Trivy, actionlint and zizmor without Bun

#### Scenario: Common gates and task wiring preserve tiers

- **WHEN** generated entrypoints and gates are inspected
- **THEN** Task flattens the native remote include with a verified local CI override and prek runs offline
- **AND** sync, prek validation, license and both CI checks map into full, CI runs in fast and
  the advisory license task runs only in pre-push and full

#### Scenario: Common CI caller and docs keep boundaries

- **WHEN** the caller and bilingual guidance are rendered
- **THEN** the caller uses local fast, pre-push and full workflows with read-only contents and scoped
  self-repository exceptions, and linked pages retain Conventional Commits guidance without unresolved tokens
