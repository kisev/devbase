# Proposal

## Why

Selecting `docs.tombi` currently makes DevBase manage `tombi.toml`. Projects with existing rules must either
replace them or maintain their own checks and hooks.

## What Changes

- Allow `[overrides] project_owned_configs = ["tombi.toml"]` with selected `docs.tombi`.
- Preserve an existing file during adoption and handoff from managed ownership. Keep both mandatory checks and
  their offline hooks.
- Leave other destinations, tool pins, file selection, independent lint and format scopes and consumers out of scope.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync`: explicitly retain project configuration while syncing the selected component.

## Impact

The engine, integration tests, localized references and changelogs change. Consumers opt in explicitly.
Existing projects keep managed defaults and schema 3.
