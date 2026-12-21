# Spec Delta

## ADDED Requirements

### Requirement: Python inventory retains uv lock ownership

The license pack from the synced base revision MUST discover root and nested uv locks, reconcile Trivy targets
with their corresponding locks and evaluate every external locked name and version offline. Workspace members
sharing a lock MUST use the workspace environment. Each independent lock MUST use its own installed metadata.
Local identities and deduplication MUST be scoped to that lock. Text and JSON findings MUST identify the relative
lock path without changing policy exception identities.

#### Scenario: Independent scripts use a different version

- **WHEN** `uv.lock` pins `httpx@0.29.0` and two nested script locks pin `httpx@0.28.1`
- **THEN** each lock yields a separate finding and a denied license in either script fails the check

#### Scenario: A workspace is the only project

- **WHEN** a nested workspace has one lock and multiple local members and the repository has no root manifest
- **THEN** the pack checks external dependencies against the workspace environment once without requiring member
  environments

### Requirement: All platform versions require unambiguous Python evidence

The pack MUST match normalized Python names and exact versions for all uv variants, including entries absent from
Trivy or the host platform. It MUST retain installed extras in policy evaluation. Missing or ambiguous ownership
or metadata MUST fail closed with affected paths and remediation. The pack MUST NOT fetch metadata or accept a
sibling environment as evidence.

#### Scenario: A host environment covers one of two versions

- **WHEN** a lock contains two platform versions and only the host version is installed
- **THEN** the check names the lock, missing version and preparation steps until matching target metadata is present

#### Scenario: Conflicting installed evidence

- **WHEN** two environments of one owner disagree about the license for the same name and version
- **THEN** the check exits non-zero and names the owner and conflicting evidence

### Requirement: Cargo and pnpm inventories retain lock provenance

The synced pack MUST discover nested Cargo and pnpm locks, preserve relative lock paths in findings and keep
identical package identities from different locks separate. Cargo MUST use the owning workspace's offline metadata
or matching local registry evidence. pnpm MUST use Trivy and fail closed for absent inventory on a nonempty lock.

#### Scenario: Independent Rust workspaces

- **WHEN** the root and `server/Cargo.lock` reference different crate versions
- **THEN** each uses its own manifest and missing metadata names the affected workspace and cache prerequisite

#### Scenario: Independent pnpm projects

- **WHEN** Trivy reports MIT for one lock and no license for the same package in another
- **THEN** both findings identify their lock and the unknown license fails the check
