# Spec Delta

## ADDED Requirements

### Requirement: Pinned checkout selects the manifest object format

Setup MUST support either 40- or 64-character validated `base_source.commit` values independently of runner defaults.
It MUST verify `HEAD` before exporting `DEVBASE_SOURCE` and preserve pinned check and no-op sync.

#### Scenario: Runner checks out a different object format

- **WHEN** the runner defaults to SHA-1 and a synced manifest identifies a SHA-256 commit
- **THEN** the action checks out the exact SHA-256 revision and pinned validation succeeds

#### Scenario: Mismatch remains fatal

- **WHEN** the fetched checkout differs from the manifest commit
- **THEN** setup fails before exporting the source and never retries a moving ref
