# Proposal

## Why

Task 3.55.0 can delete another Linux process's Git include checkout during discovery. Even parallel
`task --list-all` calls can fail before any DevBase command starts.

## What Changes

- Offer an optional standalone Linux launcher for concurrent online Task runs with private caches.
- Document when to serialize, how to preserve downstream caches and how checksum checks still apply.
- Keep plain `task dev:setup`, offline hooks, gate definitions and synced provenance unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: allow explicit per-invocation cache isolation before include resolution.

## Impact

Consumers may copy one reviewed Python file. No engine changes, managed files, additional tools,
automatic migrations, concurrent writes to the same project or changes to Task trust policy are in scope.
