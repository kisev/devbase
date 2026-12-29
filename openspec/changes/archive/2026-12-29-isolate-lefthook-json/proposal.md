# Proposal

## Why

Lefthook 2.3.3 can prefix its configuration JSON with verbose Git traces. The installed hook
then fails before any job, even with an empty index.

## What Changes

Isolate verbose output for machine inspection and identify invalid dump output explicitly.

## Capabilities

### Modified Capabilities

- `remote-includes`: preserve job diagnostics during mandatory configuration inspection.

## Impact

Consumers receive the fix through sync. No wrapper, staging, job selection or gate changes.
