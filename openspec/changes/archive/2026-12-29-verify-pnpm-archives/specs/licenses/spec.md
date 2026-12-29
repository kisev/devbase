# pnpm evidence

## ADDED Requirements

### Requirement: Offline pnpm package terms

After exact project reconciliation the synced pack MAY fill missing terms only from verified
owner-local archives bound to the lock document, name, version and SHA-512 integrity. It MUST
preserve scope and source and evaluate the unchanged policy. Missing terms MUST remain UNKNOWN.

#### Scenario: Platform and manager

- **WHEN** an optional platform package declares MPL-2.0 and the manager declares MIT in verified archives
- **THEN** the project record is denied and the manager record is allowed separately

#### Scenario: Missing target

- **WHEN** an archive exists but Trivy omitted the project identity
- **THEN** inventory fails before supplementation

### Requirement: Bounded archive verification

The synced pack MUST verify compressed bytes before parsing without extraction or network access.
It MUST reject ambiguous pins, linked evidence, excessive sizes, unsafe entries, duplicate manifests,
conflicting terms and identity mismatches. Every entry MUST share one safe top-level directory.
The pack MUST use exactly one direct regular `package.json` in that directory and reject duplicate paths.

#### Scenario: npm directory conventions

- **WHEN** a verified archive uses `unist v2.0/package.json` with the exact locked name and version
- **THEN** the pack reports its terms and actual path without relying on the directory name for identity

#### Scenario: Nested manifests

- **WHEN** the archive contains only a nested dependency manifest or a second top-level directory
- **THEN** inventory fails without inferring the enclosing package's license

#### Scenario: Substitution

- **WHEN** an owner stages a different version or corrupt archive under the expected digest
- **THEN** the check fails with lock context
