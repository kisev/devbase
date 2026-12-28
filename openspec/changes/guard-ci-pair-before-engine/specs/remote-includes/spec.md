# remote-includes

## ADDED Requirements

### Requirement: CI engine tasks require a verified local source pair

When `CI` is set, DevBase Taskfile tasks that invoke the engine MUST require both `DEVBASE_SOURCE` and
`DEVBASE_TASKFILE` as local paths resolving to `<DEVBASE_SOURCE>/remote/taskfile.yml` and to the executed include,
and MUST fail before ref acquisition, runtime cache access, engine launch or writes when the pair is missing,
incomplete or mismatched. Task include loading and project tasks that do not invoke the engine remain outside this
guard.

#### Scenario: Missing, incomplete or mismatched pair fails before engine access

- **WHEN** a DevBase task runs with `CI=true` and either pair variable is absent or the local taskfile path does not
  resolve to the executed include and `<DEVBASE_SOURCE>/remote/taskfile.yml`
- **THEN** the task exits non-zero before fetching a ref, reading the runtime cache, launching the engine or writing
  project files

#### Scenario: E71 sync without a pair cannot rewrite the manifest

- **WHEN** a project has an existing manifest from an earlier revision and upstream advances before `CI=true`
  `dev:sync` runs without the verified pair
- **THEN** sync fails before acquisition and the manifest, managed files and working tree remain byte-for-byte
  unchanged

#### Scenario: Verified self-hosted pair keeps pinned behavior

- **WHEN** CI runs with an exact local checkout, `DEVBASE_TASKFILE` pointing to its `remote/taskfile.yml` and the
  existing include checksum checks
- **THEN** a clean `dev:sync` reports `No changes`, `dev:check` remains usable, drifted `dev:sync` fails without writes,
  and `dev:setup` remains rejected in CI

#### Scenario: Project tasks remain outside the engine guard

- **WHEN** `CI=true` without a verified pair runs a project-owned task that does not invoke DevBase tasks
- **THEN** the project task executes without being blocked by the engine guard, while Task's own include loading is
  not altered by DevBase

#### Scenario: Local non-CI behavior is preserved

- **WHEN** `CI` is unset and a developer runs the normal remote include setup/sync/check flow
- **THEN** the existing local behavior, including explicit setup acquisition and pinned sync semantics supplied by the
  caller, remains unchanged
