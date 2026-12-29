# Proposal

## Why

Oxfmt rewrites a short array in a freshly synced manifest. A Linux Task invocation with private include
caches cannot find the runtime that ordinary setup verified.

## What Changes

- Render short manifest lists inline and verify the consumer format against Oxfmt 0.84.0.
- Let isolated online checks use the ordinary verified runtime and document mixed Task cache access.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync`: define deterministic layout for manifest string lists.
- `remote-includes`: retain the external runtime across isolated online checks.

## Impact

Consumers review new remote Taskfile bytes and sync once. The engine stays standard-library only.
Changing Task itself, supporting arbitrary formatter settings, editing consumer projects and adding
gates or dependencies are out of scope.
