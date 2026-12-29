# Proposal

## Why

Both second pilots passed setup and offline verification in clean clones while Git could invoke
only pre-commit. Restoring an obsolete wrapper also escaped detection.

## What Changes

- Install and verify executable Git entrypoints for pre-commit and configured commit-msg and pre-push.
- Preserve offline preflight, Git inputs and project jobs. Reject recursion and propagate failures.
- Require review for stock wrapper migration and protect other users of shared Git directories.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: extend native Lefthook installation, verification and migration guarantees.

## Impact

Consumers rerun setup after reviewed sync. Invalid installations now fail verification. Changes cover
the hook runtime, isolated integration tests, operator guides, skill and changelog. Consumer edits,
other hook types, license policy, release operations and changes to gate selection are out of scope.
