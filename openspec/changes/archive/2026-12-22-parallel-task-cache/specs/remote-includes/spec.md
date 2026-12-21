# Spec Delta

## ADDED Requirements

### Requirement: Optional isolated Task invocations on Linux

DevBase MUST offer an optional Linux launcher that isolates Git checkout and remote Taskfile caches
before Task reads includes. It MUST preserve Task verification, exit status and the synced
`base_source.commit`, and clean up private caches on success and failure.

#### Scenario: Parallel discovery

- **WHEN** concurrent launcher calls list tasks using the same valid Git include
- **THEN** each lists the included tasks without modifying shared caches or leaving private caches

#### Scenario: Rejected include

- **WHEN** downloaded bytes differ from the pinned checksum
- **THEN** Task fails before executing commands and the launcher returns the failure and removes its caches

#### Scenario: Offline invocation

- **WHEN** the launcher receives `--offline` with an empty private cache and a required remote include
- **THEN** it fails without downloading the include or disturbing the ordinary offline hook cache
