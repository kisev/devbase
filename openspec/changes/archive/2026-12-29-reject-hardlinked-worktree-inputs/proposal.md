# Proposal

## Why

On `9953931`, shared setup accepts a sibling `lefthook.yml` with two hard links.
Matching bytes do not establish that each input has a single filesystem name.

## What Changes

Reject multiply linked inputs on both sides before shared migration. Document
independent rehearsal, WIP handling, stock recognition and writable staged context.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: require one link per shared setup input.
- `skill`: require independent evidence before advancing consumer pins.

## Impact

Consumers must resolve conflicting paths with their owners before setup. No new
wrapper variants, installer, snapshot architecture, consumer edits or gate changes.
