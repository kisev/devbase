# Proposal

## Why

A project with nested tiers of 6, 10 and 16 tasks maintains 48 task entries including `required`.
Repeating the same sequence makes reordering a check error-prone.

## What Changes

- Allow an ordered `required` list and two inclusive task names in `[tier_end]`.
- Resolve omitted standard mappings in this form only for selected checks whose generated tasks are present.
- Keep explicit mappings authoritative and keep the existing array form for arbitrary tiers.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gates`: expand compact declarations into the existing validation, execution and measurement contract.

## Impact

Consumers can opt in after syncing a supporting revision. Update the Python loader, offline tests,
localized reference and changelog. Exclude automatic migration, bootstrap changes, new profiles,
execution batching, cache changes and modifications to consumer repositories.
