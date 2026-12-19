# Sync Specification (delta)

## Purpose

Materializes DevBase-owned configuration into consuming repositories deterministically, with provenance, drift detection
and explicit updates instead of hidden network-fetched hooks.

## ADDED Requirements

### Requirement: Sync is explicit and deterministic

`task dev:sync` MUST materialize only files declared as managed for the project's selected profiles. It MUST record
each managed destination, its rendered hash and the DevBase base revision in `.devbase/manifest.json`. Running sync
again with the same inputs MUST be a no-op.

#### Scenario: Repeated sync changes nothing

- **WHEN** `task dev:sync` runs twice in a row against an unchanged project and DevBase source
- **THEN** the first run writes managed files and the manifest, and the second run reports no changes and writes no files

#### Scenario: Dry-run shows the diff and writes nothing

- **WHEN** `task dev:sync --dry-run` runs
- **THEN** it prints the files that would be created, updated or removed and leaves the working tree and manifest
  unchanged

### Requirement: Drift is visible

`task dev:check` MUST compare the working tree and manifest against the selected profile output. It MUST report missing
managed files, modified managed files and a stale recorded base revision, and it MUST exit non-zero when drift exists.

#### Scenario: Managed file was edited by hand

- **WHEN** a file listed in the manifest differs from its recorded rendered hash
- **THEN** `task dev:check` reports the path as modified and exits non-zero without changing the file

### Requirement: Local edits are protected on sync

When a managed destination differs from both its previously recorded hash and the newly rendered output, sync MUST
refuse to overwrite it by default and MUST list the conflicting paths. Explicit resolution MUST be possible without
affecting project-owned files.

#### Scenario: Conflicting managed file blocks sync

- **WHEN** a managed file was locally modified and a newer DevBase output would replace it
- **THEN** sync stops with a non-zero exit, names the file and leaves all other files untouched

#### Scenario: Project-owned files are never written

- **WHEN** sync runs with any profile selection
- **THEN** it writes only destinations declared in the manifest and never edits project-owned files

### Requirement: Hooks do not depend on the network

Commit and push hooks generated or included by DevBase MUST NOT fetch DevBase or any configuration over the network.
The DevBase source location MUST be supplied by the project's local configuration or checkout.

#### Scenario: Commit works offline

- **WHEN** a developer commits in a repository with DevBase hooks installed and no network access
- **THEN** the commit hooks run from local managed files and complete or fail based only on local checks

### Requirement: DevBase provenance is content-based and non-self-referential

The manifest MUST record the effective selected profiles/components and a deterministic fingerprint of the base inputs
used to render the files, not only `git HEAD`. The git revision MAY be stored as diagnostic metadata. `dev:check` MUST
compare the recorded and current content fingerprints and MUST NOT require a new sync merely because a self-hosted DevBase
checkout received a commit with unchanged source content.

#### Scenario: Self-source commit does not create a sync loop

- **WHEN** DevBase uses itself as the source and a commit changes `HEAD` without changing the rendered base inputs
- **THEN** `dev:check` does not report stale base content and `dev:sync` remains a no-op

#### Scenario: Changed base content is reported

- **WHEN** the configured DevBase source changes a template, script or profile input used by the project
- **THEN** `dev:check` reports the recorded and current fingerprints and leaves the project unchanged until an explicit
  sync

#### Scenario: Git revision remains diagnostic only

- **WHEN** two source states have identical rendered base inputs but different git revisions
- **THEN** the content fingerprint remains equal and no stale-base error is emitted solely because the revisions differ
