# Proposal

## Why

A moving DevBase ref and the source checkout used by the remote entrypoint can resolve at different times: a cached
include can launch an engine and publish a runtime from a different commit, and a moved tag or branch can silently
change the manifest commit during apply. The path that fetches and executes the next engine must be tied to one
reviewed target before that engine runs.

## What Changes

- Root Taskfile examples and generated bootstrap projects carry one reviewed include digest as a YAML anchor used by
  native Task `checksum` and passed as the expected include digest to the remote entrypoint.
- The remote entrypoint verifies the root checksum declaration, target commit, fetched include bytes and (for raw SHA
  mode) matching Lefthook ref before launching a new engine; mismatches fail non-zero with no project writes.
- Remote apply accepts an explicit `--target-commit` and fetches that exact commit; local pre-verified checkouts and raw
  SHA includes carry their own exact target. Locked read-only checks keep using verified manifest runtime.
- Existing-project `setup` still restores the exact manifest commit. Self-hosted local sync and pinned CI
  `sync --devbase` keep their separate no-write/no-op contracts.
- Old loaders without the target binding are refused on remote writes with a migration message requiring reviewed
  include bytes, updated checksum and cache warm-up.

## Capabilities

### Modified Capabilities

- `remote-includes`: remote entrypoint binding, exact target acquisition, raw SHA/Lefthook agreement and migration
  limits.
- `sync`: explicit apply target, refusal before candidate execution, locked check preservation and separate pinned CI
  no-op semantics.

## Impact

`remote/taskfile.yml`, `scripts/devbase.py`, bootstrap rendering and templates, README, EN/RU update/CLI/reference docs,
skill guidance, changelog and remote/runtime/bootstrap/CI/docs tests. Manifest schema stays `schema_version = 3`; no new
required gate or tool pin is introduced. Existing consumers using an unpinned moving ref must add the reviewed include
checksum or use a verified local/raw-SHA input before updating.
