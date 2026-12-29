# Spec Delta

## ADDED Requirements

### Requirement: Runtime cache recovery preserves a complete verified generation

Runtime publication and recovery MUST serialize cooperating writers for one content-addressed key.
Readers MUST launch only a complete runtime whose files and directory structure match the expected
inputs and fingerprint. Recovery MUST either retain the prior record or publish one complete
verified generation, and MUST refuse unsafe or unrecognized content without moving, copying, or
deleting it.

#### Scenario: Concurrent writers and reader observe verified runtime only

- **WHEN** two cooperating writers publish or restore the same runtime key while a reader checks or
  launches it
- **THEN** each writer succeeds only when the key names a complete verified generation, and the
  reader either refuses or launches only a fully verified generation; no partial or damaged bytes
  are launched

#### Scenario: Valid runtime is reused without mutation

- **WHEN** publication or restore targets a valid runtime record
- **THEN** it succeeds as a no-op and preserves the record's bytes, inode, mode, and modification
  time

#### Scenario: Damaged known-only runtime is interrupted during recovery

- **WHEN** recovery of a damaged record is interrupted before or after a filesystem rename
- **THEN** the expected key contains either the exact prior record or one complete verified
  replacement, never a missing or mixed record; an identical retry succeeds or is a no-op

#### Scenario: Unknown content or links block recovery

- **WHEN** a damaged runtime record contains an unrecognized entry, symlink, hardlink, or unsafe
  cache/key root
- **THEN** recovery refuses without changing or relocating the record or external targets, and
  guarded launch does not execute its bytes

#### Scenario: A symlink in a known runtime path requires owner action

- **WHEN** a known runtime file is replaced with a symlink and `dev:setup` attempts recovery
- **THEN** setup fails closed while preserving the symlink, target bytes, and manifest, and no
  marker from the damaged runtime executes
- **AND** after the owner removes the symlink, an explicit setup retry restores the expected regular
  file

#### Scenario: Concurrent publication leaves only the expected lock entry

- **WHEN** cooperating publishers complete publication of one runtime key
- **THEN** the key parent contains exactly the runtime directory and its expected private,
  single-link regular per-key lock file, with no other leftovers

#### Scenario: Missing expected runtime file is restored

- **WHEN** a runtime record contains only expected regular files and expected directories but one or
  more expected files are missing
- **THEN** recovery publishes one complete verified generation without treating the missing known
  path as unknown content

#### Scenario: Corrupted runtime cannot be launched

- **WHEN** a runtime file has been corrupted and a caller attempts a guarded launch
- **THEN** validation fails before process execution and no marker or other effect from the
  corrupted program appears
