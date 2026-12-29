# Proposal

## Why

Explicit gate validation accepts mapping a selected component check to another check's generated `dev:check-*` task,
for example `core.license-policy` to `dev:check-core-sync-check`, and does not enforce the selected license policy's
`pre-push`/`full` boundary. A project wrapper must stay legal, but the generated task must run in `pre-push` and `full`
and never in `fast`, even when it is scheduled separately from the mapping.

## What Changes

- Reject a selected check's `[profile_checks]` target when it is another check's generated `dev:check-*` task in both
  compact and explicit gate forms, before any task starts, while accepting project wrappers and the check's own task.
- Declare strict tier placement on the core license check through an optional `strict_tiers = true` contract field.
  Validation applies the declared tiers to the effective mapping target and to any separately scheduled own generated
  task; no other check's explicit array placement is constrained.
- Report the gates file, check key, target and tiers in diagnostics; never rewrite project gate files.
- Document migration for rejected declarations and add tests for foreign generated targets, wrappers, separately
  scheduled generated tasks, independent explicit lists and an integration wrapper that invokes the real license task.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gates`: reject foreign generated targets for selected check mappings and enforce opt-in strict tier declarations in
  explicit and compact validation without changing other explicit list semantics.
- `licenses`: require the selected license check's effective mapping and separately scheduled task in `pre-push` and
  `full` only.

## Impact

The engine, core check declaration, affected gate tests and fixtures, localized references, changelog and skill change.
Legitimate project wrappers, order, repetition and independent explicit tiers remain supported. Out of scope: automatic
gate rewrites, general tier equality for all profiles, consumer repositories, publication and archive.
