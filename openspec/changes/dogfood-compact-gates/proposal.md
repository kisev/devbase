# Proposal

## Why

DevBase maintains different orders for public and mapped tiers. Independent measurement repeats
the entire test suite despite identical pre-push and full coverage.

## What Changes

Use the public order for all root tiers. Measure one ordered list and retain independent gates.

## Capabilities

### Modified Capabilities

- `gates`: specify self-hosted execution order and measurement boundaries.

## Impact

Only DevBase changes its `dev:*` order. Consumer configurations, runtime, hooks and CI stay unchanged.
