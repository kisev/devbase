# Proposal

## Why

In DevBase 0.3.0 both long local tiers expand to the same 16 tasks. Running both on one candidate repeated 611
test cases at about 449 seconds per suite in a recorded pair.

## What Changes

- Accept one successful public full run as evidence for identical or proven prefix work in DevBase itself.
- Keep focused iteration and separate entrypoint tests. Require fresh evidence when inputs or execution paths differ.
- Reconcile local guidance, review and baseline reporting with that rule. Correct the obsolete foundation task path.
- Out of scope are consumer policy, reusable CI scheduling, caching results across builds and any removal of checks.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gates`: Define when a self-hosted run covers another local tier.
- `governance`: Clarify mandatory evidence and the boundary of advisory verification.
- `skill`: Report actual executions separately from covered checks.

## Impact

DevBase contributors, AGENTS.md, OpenSpec guidance, dogfood tests and English and Russian documentation.
Public tasks and consuming projects stay unchanged.
