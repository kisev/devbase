# Proposal

## Why

The public DevBase repository uses SHA-256. A fresh Git 2.53.0 client initializes a SHA-1 repository by default,
so `task dev:setup` fails before sync. The CI setup action uses the same initialization pattern.

## What Changes

Use the upstream object format for temporary and pinned checkouts independently of consumer defaults.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: acquire branches, tags and full commits with either Git object format.
- `ci`: initialize the checkout using the validated manifest commit length and verify the exact revision.

## Impact

Update the remote Taskfile, setup template, synced output, tests and bilingual guidance. Consumers keep their
current Git configuration. Repository conversion, release work, consumer edits and changing pin policy are out of scope.
