# Spec Delta

## MODIFIED Requirements

### Requirement: Sync is explicit and deterministic

`task dev:sync` MUST write only selected managed destinations and a schema 3 manifest with their hashes,
components, check keys, configuration fingerprint, `base_fingerprint`, diagnostic `base_revision`, exact
`base_source` and runtime integrity evidence. Only config, gates and manifest SHALL belong under `.devbase/`.
Only explicit local sync MAY upgrade outdated evidence. Unknown schemas MUST fail closed.

#### Scenario: Repeated sync changes nothing

- **WHEN** a project syncs twice at unchanged inputs
- **THEN** the second invocation reports `No changes` and writes no project files

#### Scenario: Dry-run shows the diff and writes nothing

- **WHEN** a sync dry run would create, update or remove files
- **THEN** it lists the plan and leaves project files and manifest untouched

#### Scenario: License pack files and LICENSE are managed destinations

- **WHEN** both license components are selected
- **THEN** `LICENSE` renders holder and year through generic placeholders without license schema logic
- **AND** pack files remain external and are covered by runtime integrity evidence

#### Scenario: Tag resolves to an immutable full commit

- **WHEN** a project syncs an immutable release tag
- **THEN** the resolved commit identifies the exact base

#### Scenario: Manifest records canonical base provenance

- **WHEN** a tag or main is synced
- **THEN** the manifest records only canonical public `https://github.com/kisev/devbase.git` and the resolved
  lower-case 40- or 64-character commit as source, without credentials or moving refs

#### Scenario: Local self-hosted source resolves from local checkout

- **WHEN** DevBase uses `source = "."` and local inputs change
- **THEN** explicit local sync records the local revision and reviewed diff offline subject to edit protection

#### Scenario: Legacy schema versions are outdated and explicitly upgraded

- **WHEN** a version 1 or 2 manifest or a version 3 manifest without runtime evidence is checked
- **THEN** check reports outdated provenance without writing and explicit local sync can upgrade it
- **AND** unknown versions fail naming path and version

#### Scenario: CI sync requires matching fingerprint, commit and clean no-op state

- **WHEN** CI supplies the pinned checkout
- **THEN** sync reports `No changes` only for matching commit, fingerprints and zero planned writes
- **AND** any mismatch fails before writes

### Requirement: Hooks do not depend on the network

Shared hooks MUST resolve all DevBase inputs offline. Only explicit setup, update and CI provisioning MAY
fetch the source. The engine MUST use supplied local inputs without performing network acquisition.

#### Scenario: Commit works offline

- **WHEN** a developer commits after setup with network denied
- **THEN** selected checks use verified local inputs and preserve the original index
- **AND** missing or invalid required caches block the commit without any fetch attempt

#### Scenario: CI setup resolves base_source before invoking engine

- **WHEN** CI needs the pinned base
- **THEN** setup verifies public HTTPS and exact commit and supplies the checkout to check and sync

## ADDED Requirements

### Requirement: Verify runtime inputs before execution

The synced revision and deterministic runtime digest MUST identify an external private cache. Its inputs
MUST cover the engine, shared launchers, selected templates, checks, hook definitions, tools and selected
pack code and policy. Missing, linked, malformed or changed inputs MUST fail before executing cached code.
The base fingerprint MUST still cover these inputs independently of HEAD.

#### Scenario: Tampered engine or policy

- **WHEN** the engine or selected policy differs from the synced bytes, including by symlink substitution
- **THEN** an offline check fails before any cached code runs and points to explicit setup for recovery

#### Scenario: Shared machine

- **WHEN** projects lock different inputs at one revision or two setups publish the same content
- **THEN** each consumer sees only its complete verified inputs and no persistent source checkout

### Requirement: Retire managed copies safely

Local migration MUST remove only known retired regular files matching recorded ownership and content.
It MUST reject unsafe paths and protect modified and project-owned files even on forced migration.

#### Scenario: Pilot with local changes

- **WHEN** an old managed pack was edited or a destination has a linked ancestor
- **THEN** migration reports the conflict before writes and preserves all files

#### Scenario: Clean migration

- **WHEN** all old runtime copies match their managed hashes
- **THEN** sync retires them without deleting unrelated content or changing project-owned entrypoints
