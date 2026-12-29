# Spec Delta

## ADDED Requirements

### Requirement: Source provenance in the root Taskfile

For revisions supporting delivery without a manifest, a remote consumer MUST identify the public
HTTPS DevBase repository, exact full Git commit and reviewed include checksum in the root
Taskfile. The project MUST record updates and deviations through Git review. Historical pins keep
their original provenance rules.

#### Scenario: Review the base

- **WHEN** a maintainer reviews a remote consumer checkout
- **THEN** the Taskfile identifies `https://github.com/kisev/devbase.git` without a token and a full
  40- or 64-character commit

#### Scenario: Wrong source

- **WHEN** the included bytes or supplied checkout differ from the approved pin
- **THEN** verification refuses execution before writes and CI cannot advance the pin

## MODIFIED Requirements

### Requirement: DevBase specs are meta-specifications

DevBase `openspec/specs/` MUST define shared behavior for consuming projects. A consuming project MUST reference the
applicable DevBase capability/spec instead of duplicating shared requirements, and MUST record any intentional
deviation in its own OpenSpec change. DevBase tool additions require license review, clean installation and binary start
before pinning. Separate tool selection criteria still apply. The advisory report never vetoes publication.

#### Scenario: Project adopts shared behavior by reference

- **WHEN** a project adopts DevBase gate tiers, license policy or base-source provenance
- **THEN** its OpenSpec change references the DevBase capabilities and records only project-specific mappings,
  legacy license settings, coverage expectations and reviewed Taskfile source bindings

#### Scenario: Project deviation is explicit

- **WHEN** a project cannot follow a shared DevBase requirement, changes audit scope or needs a different base
  checkout policy
- **THEN** its OpenSpec change names the deviation, the reason and the compensating local behavior, and no required
  pre-adoption or selected component check is silently removed from project verification or an adopted `full`

#### Scenario: Toolchain additions require permissive evidence

- **WHEN** a new tool is proposed under the DevBase permissive pin selection criteria
- **THEN** maintainers review the tool license and intended use with clean-install and binary-start evidence
- **AND** supporting revisions after 0.3.0 do not use the retired license tables for admission

#### Scenario: License overrides and base provenance remain recorded deviations

- **WHEN** a project migrates legacy license overrides or records base provenance pin/update deviations
- **THEN** the deviation and reason are recorded in the project's OpenSpec change, public HTTPS no-token
  resolution stays
  the shared default, and existing project-specific checks remain visible for separate migration

## REMOVED Requirements

### Requirement: Synced projects expose their base provenance

**Reason**: The consumer no longer produces schema 3 metadata.

**Migration**: Review the exact public source, commit and include checksum in Git.
