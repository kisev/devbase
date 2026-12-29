# Spec Delta

## MODIFIED Requirements

### Requirement: Trivy inventory and unsupported manifests fail closed

Reconcile Trivy by `ecosystem:name@version` using authoritative Python/Rust environment metadata.
Unsupported root manifests MUST fail closed with deterministic text and JSON errors. Absent manifests are clean
only without required locks. Recognized manifests declaring dependencies with empty inventory fail closed.
Missing or failing Trivy and invalid JSON MUST fail closed.

#### Scenario: Bun and other unsupported manifests fail closed

- **WHEN** a project root contains `bun.lock`, `bun.lockb` or `package.json` without a supported JavaScript lockfile
- **THEN** the check exits non-zero and names each unsupported manifest instead of reporting a clean project; a
  `package.json` alongside a supported lockfile remains valid as a local identity source

#### Scenario: Absent manifests are clean but empty inventory is not false green

- **WHEN** a project without required locks has no recognized or unsupported manifests, or has a recognized manifest
  declaring no dependencies
- **THEN** the check exits zero with an explicit clean result; when a manifest declares dependencies but inventory is
  empty the check exits non-zero naming the manifest

## ADDED Requirements

### Requirement: Required lock paths preserve complete discovery

The pack at the synced base revision MUST accept an optional `required_locks` under `[license.inventory]`.
When present it MUST be a nonempty array of unique canonical relative POSIX paths to discovered regular
`uv.lock`, `Cargo.lock`, `package-lock.json` or `pnpm-lock.yaml` files. Invalid paths, missing locks and an
empty aggregate inventory MUST fail. The pack MUST still evaluate every discovered lock under its own path.

#### Scenario: Required workspace disappears

- **WHEN** `app/uv.lock` is required and absent even if another lock supplies the same dependencies
- **THEN** the check fails naming `app/uv.lock`, including when no manifests remain

#### Scenario: Invalid path or empty inventory

- **WHEN** a path is `./uv.lock`, traverses a symlink or escapes the project, or the entire inventory is empty
- **THEN** the check exits non-zero

#### Scenario: Additional locks remain authoritative

- **WHEN** the root and a nested npm lock share a version and only the root lock is required
- **THEN** both findings identify their owners and a denied or unknown nested decision fails the check

### Requirement: Contradictory uv ownership fails closed

The synced pack MUST reject uv entries mixing registry and local source kinds before filtering local packages.

#### Scenario: Editable flag cannot hide registry evidence

- **WHEN** a uv package source contains both `registry` and `editable`
- **THEN** the check fails naming its lock even without required paths
