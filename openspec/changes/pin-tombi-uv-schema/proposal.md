# Proposal

## Why

An empty Tombi cache lets an invalid `tool.uv.package` pass offline with a warning.
Replacing the user's cache would also remove unrelated schema coverage.

## What Changes

Allow exact `overrides.tombi_uv` paths for `docs.tombi`. Supplement ordinary lint with
one offline batch using the original pinned uv schema. Preserve native selection and format.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `stacks`: deterministic opt-in validation of `tool.uv` in tree and staged checks.

## Impact

The verified runtime carries reviewed data and attribution. No new tool, consumer migration,
network fetch during checks, general schema catalog, shfmt change or gate change is included.
