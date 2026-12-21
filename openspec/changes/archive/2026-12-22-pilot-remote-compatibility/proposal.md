# Proposal

## Why

The pilot exposed inherited Git hook settings that can redirect a checkout to the consumer repository.
Task and zizmor also have version-specific limits that affect adoption before checks can run.

## What Changes

- Isolate Git repository bindings during remote task execution and show where custom hooks must do the same.
- Document shared Task cache contention, checksum review on floating refs and SHA-256 diagnostics.
- Cover these boundaries with local fixtures and versioned reproduction evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: isolate source acquisition and explain caller responsibilities before Task loads the include.

## Impact

Consumers retain native includes, offline staged hooks and existing gates. Projects pinning the remote
Taskfile checksum must review its new bytes. Consumer edits, engine changes, tool upgrades, new hooks,
cache wrappers and diagnostic suppressions are out of scope.
