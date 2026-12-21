# remote-includes Specification

## Purpose

Define how consuming projects attach DevBase through remote GitHub `Taskfile` and `lefthook`
includes, acquire the selected base on demand for setup, and remain self-describing without a
mandatory local checkout or skill.

## Requirements

### Requirement: Remote Taskfile entrypoint is consumable from GitHub

DevBase MUST publish a remote Taskfile entrypoint that consuming projects can include from the
GitHub repository with `flatten: true`, exposing DevBase setup and maintenance tasks without
requiring a prior local DevBase checkout.

#### Scenario: Consumer includes remote Taskfile from main

- **WHEN** a project root Taskfile includes the documented DevBase remote Taskfile URL on `main`
- **THEN** DevBase tasks such as `dev:setup`, `dev:sync`, `dev:check`, `dev:gates`, and
  `dev:measure` are available in the project task namespace

#### Scenario: Release tag and commit refs are usable

- **WHEN** a consumer uses a release tag or a full commit SHA in the remote include ref instead of
  `main`
- **THEN** the same remote entrypoint is loaded and the setup task resolves that ref for temporary
  base acquisition; commit pinning is not required for adoption

### Requirement: Remote lefthook entrypoint respects selected components

DevBase MUST publish a remote lefthook configuration consumable through `remotes` that provides
shared deterministic jobs while skipping jobs whose components are not selected in the project.

#### Scenario: Selected component hooks run and unselected hooks skip

- **WHEN** a consumer adds the DevBase remote lefthook config and stages files matching a selected
  component and an unselected component
- **THEN** the selected component job executes and the unselected component job exits successfully
  without running its tool

#### Scenario: Core lefthook exclusion is respected

- **WHEN** a project excludes `core.lefthook`
- **THEN** the remote core hook jobs skip without failing the commit hook

### Requirement: Setup task acquires the base on demand without persistent checkout

`dev:setup` MUST configure the project by explicitly obtaining the selected DevBase ref in a
temporary or private cache location and reusing existing DevBase templates, components, and scripts.
It MUST NOT require a persistent local DevBase checkout, symlink, or `source` path in the consumer.

#### Scenario: Fresh project setup works without local checkout

- **WHEN** `dev:setup` runs in a project with no local DevBase checkout, symlink, or source path
- **THEN** it obtains the ref temporarily, writes the selected managed project files/config and
  valid provenance, and leaves no project-owned DevBase checkout behind

#### Scenario: Network failure fails closed

- **WHEN** the selected ref cannot be fetched
- **THEN** `dev:setup` exits non-zero with a clear error and does not report successful setup

#### Scenario: Bare and existing projects run gates

- **WHEN** a consumer runs setup with the README includes
- **THEN** `dev:gates`, `fast`, `pre-push` and `full` MUST work with the selected checks and
  setup MUST preserve existing project tasks and gate mappings

### Requirement: Floating main ref updates do not fail checks only because upstream advanced

`dev:check` MUST detect actual managed-file drift while treating updates from the floating `main`
ref as normal pending sync rather than an unconditional lock failure. Provenance may record the
resolved commit/fingerprint diagnostically.

#### Scenario: Upstream advanced on main

- **WHEN** DevBase `main` advances after a project synced from an earlier `main` commit
- **THEN** `dev:check` does not fail solely because the upstream commit advanced; explicit
  `dev:sync` applies new managed content

#### Scenario: Consumer inputs changed while main advanced

- **WHEN** a consumer changes `license.copyright_holder` after sync
- **THEN** `dev:check` MUST report configuration drift even if upstream also changed

### Requirement: Repository and skill are self-describing

Repository documentation and optional skill guidance MUST both document the remote include snippets
and `dev:setup` flow so integration works from the GitHub URL without requiring the skill.

#### Scenario: Agent given only repository URL can integrate

- **WHEN** an agent reads the repository README/docs starting from the GitHub URL
- **THEN** it finds the Taskfile and lefthook remote snippets, the default `main` ref, the setup task,
  and the rule that no local DevBase checkout is required

### Requirement: Temporary acquisition respects upstream object format

Remote tasks MUST obtain SHA-1 and SHA-256 sources without configuring Git defaults or changing the consumer
repository format. Setup MUST record the resolved commit in `base_source.commit` and remove temporary sources.

#### Scenario: Clean consumer resolves a named ref

- **WHEN** a SHA-1 consumer requests `main` or a tag from a SHA-256 upstream
- **THEN** setup records the selected revision, check passes and the consumer remains SHA-1

#### Scenario: Explicit commit stays exact

- **WHEN** the raw include requests an older 40- or 64-character commit
- **THEN** acquisition verifies that exact commit before executing its engine or fails without falling back to main
