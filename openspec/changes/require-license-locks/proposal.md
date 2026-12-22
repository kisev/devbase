# Proposal

## Why

Discovery cannot detect deletion of an independent workspace lock. Consumers currently need a separate
inventory checker to enforce their known lock paths even when the shared evaluator covers every discovered lock.

## What Changes

- Add optional `[license.inventory].required_locks` to require specific paths and nonempty aggregate evidence.
- Reject contradictory uv sources that could hide a registry dependency as a local package.
- Keep automatic discovery and the existing per-owner license evaluation for every additional lock.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: qualify the default clean result for projects that opt in and enforce unambiguous uv ownership.

## Impact

The standalone pack, offline tests and localized guidance change. Consumers can opt in after syncing.
Policy tiers, hooks, tool pins, profiles, provisioning and consumer repositories are out of scope.
