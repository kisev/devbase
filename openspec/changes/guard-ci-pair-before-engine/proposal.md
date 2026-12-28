# Proposal

## Why

With `CI=true` and no verified local source pair, the remote Taskfile entrypoint can fall through to remote ref
acquisition or a cached runtime and launch the engine, and a direct engine invocation can resolve a configured source
and write files. In the recorded E71 case `dev:sync` rewrote the manifest; direct CLI `sync` with a relative `source`
also wrote after a template change without `--devbase` or a pair. CI must reject the missing, incomplete or mismatched
pair before source access, runtime use or writes for both Task entrypoints and direct engine operations.

## What Changes

- Add an early CI guard inside the remote DevBase Taskfile command entrypoint, before ref parsing, source acquisition,
  runtime cache access and engine launch.
- Add the matching engine guard in `scripts/devbase.py` for direct CLI operations: require both `DEVBASE_SOURCE` and
  `DEVBASE_TASKFILE` as matching local paths, require explicit `--devbase` resolving to that source, reject `--remote`,
  and reject `setup` in CI before project writes.
- Keep verified sync strictly pinned: clean state with no options or with `--resolve overwrite` or `--dry-run` applied
  separately must print exactly `No changes` without writes, while drift, fingerprint mismatch or any pending change
  fail before writes under any option. Preserve direct composite-action check/sync calls with the verified pair,
  self-hosted Task behavior and non-CI local behavior.
- Isolate synthetic local DevBase test fixtures from inherited host `CI`/pair environment while keeping explicit CI
  tests and real CI checks enabled.
- Out of scope: controlling Task include loading or Task caches, changing the composite action, adding network access
  controls, changing root Taskfile checksums, hooks or release work owned by the integrator.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: CI execution of DevBase remote tasks requires a verified local source pair before engine launch,
  while project tasks and verified self-hosted/direct composite paths remain available.
- `sync`: direct and Task-driven CI engine operations bind to the verified pair and reject setup; sync permits only
  pinned no-op runs (including clean option runs) or fail-closed refusal without writes.

## Impact

- Runtime entrypoints: `remote/taskfile.yml`, `scripts/devbase.py`.
- Tests: `tests/test_remote_includes.py`, `tests/test_base_source.py`, `tests/test_ci_workflows.py` and synthetic local
  fixtures that must isolate inherited CI environment.
- Consuming projects: CI tasks or direct engine calls with missing, incomplete, foreign or mismatched pairs now fail
  before source/runtime access or writes; verified self-hosted, direct composite and project tasks without the engine
  behave as before.
- Root Taskfile checksums, hooks, consumer repositories and shared release metadata are not changed.
