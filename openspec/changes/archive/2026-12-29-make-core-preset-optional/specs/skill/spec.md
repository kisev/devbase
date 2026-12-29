# Spec Delta

## MODIFIED Requirements

### Requirement: Skill describes foundation components, sync and provenance

The skill MUST explain optional presets and show the root Taskfile selection and reviewed include, project-owned native
settings and prek hooks. It MUST cover repeat setup, explicit refresh, Git reconciliation,
read-only CI and verification of the pinned source. It MUST distinguish earlier releases that
used a project-local manifest.

#### Scenario: Foundation workflow needles are present

- **WHEN** a maintainer reads the skill for this release
- **THEN** it explains implicit core with neither selector or with DEVBASE_PROFILES alone,
  explicit opt-in via DEVBASE_PRESETS, additions with DEVBASE_COMPONENTS,
  exclusions with DEVBASE_EXCLUDE_COMPONENTS and the centralized catalog
- **AND** it preserves the project's checks, source review and any existing full gate

#### Scenario: Offline and provenance rules are accurate

- **WHEN** a maintainer asks about repeated setup and explicit sync
- **THEN** the skill distinguishes filling missing settings from refreshing selected templates,
  checking without network or writes, and reconciling changes in Git
- **AND** it explains that explicit refresh may offer the same template again

#### Scenario: Declarative manifests are not presented as current

- **WHEN** a reader checks which configuration files are required
- **THEN** the guidance uses the Taskfile and native settings without a local DevBase directory,
  a delivery manifest or declarative component registry

#### Scenario: Choosing a minimal configuration

- **WHEN** a project wants only Ruff on a revision supporting explicit presets
- **THEN** the guidance shows DEVBASE_PRESETS as an empty list, DEVBASE_COMPONENTS with python.ruff,
  the required tools, Task include and native prek configuration without tier tasks
- **AND** it shows how to add core.gates independently without weakening existing project checks
- **AND** it distinguishes technical prerequisites from optional practices, explains the effect of
  explicit updates and warns against silently dropping existing checks
