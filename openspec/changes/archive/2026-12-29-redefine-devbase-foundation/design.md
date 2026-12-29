# Design

## Context

See [the proposal](proposal.md) and [the charter delta](specs/project-charter/spec.md).
The reference consumer revision is DevBase 0.2.0
(`c1269b5d00a8eeb22df4606cc57e8970813f74489c3b02f8e0cfe32cd4ba5e27`).
The implementation review used `c8477a9` and distinguished uncommitted proposals from shipped behavior.

The problem is visible in two small examples. In `scripts/devbase.py`, component selection always includes
`core`. Even a single-component request inherits its defaults. In a disposable project, changing only
`ruff.toml` from 100 to 120 columns caused `check`, repeat setup and pinned CI sync to fail.
The current contract tests and drift guide describe this behavior correctly.

## Goals / Non-Goals

Give a new maintainer one place to answer what belongs in DevBase and how a proposed change affects a
consumer. Preserve the existing operating instructions alongside a clearly labeled target.
The charter is a basis for reviewing later changes. It does not revise runtime requirements, transfer
ownership of existing files, grant approval for other work or cancel open proposals.

## Decisions

### D1. Publish one product direction in both architecture guides

The existing English and Russian pages already describe presets, delivery and ownership.
Place a concise charter before the version-specific explanation. Keep the current commands and limitations
clearly labeled. A new handbook or separate process for maintaining it would duplicate these pages.
Use the scenarios as review cases. Avoid new tests for exact prose.

### D2. Treat a preset as a maintained selection

Offer individual components, presets and their combination with additions and exclusions.
A project can choose only Ruff settings and its hook. The project still needs the tools for those jobs.
A Python preset can gain a new linter at the next explicit update. Show that addition in the update result.
Honor explicit exclusions and independent additions. A copied, permanently frozen list would lose improvements.
A floating update during an ordinary hook would bypass review and offline operation.

### D3. Use native includes and a reviewable update

A project adds a Task include. An included task installs the selected configuration and any necessary
native references, including Lefthook when chosen. Prefer upstream includes where supported.
For files that must be copied, the project owns its working configuration.
A subsequent explicit Task update delivers upstream changes for review. No permanent manual DevBase checkout
or separately installed CLI is part of this direction. Keep referring to today's update as `task dev:sync`.

Use a worked example. The delivered Ruff limit was 100, the project committed 120, and the next
template updates the Python target. Show the previous and incoming template change alongside the Git diff.
The reviewer keeps 120 and accepts the target update after validating it. Include newly created paths in
the review. A repeat at unchanged inputs leaves the reconciled result alone.

A possible implementation compares the previous and incoming rendered hashes already available to sync.
This can skip unchanged deliveries without imposing byte equality on local settings. It cannot infer
intent or reconstruct old text. Avoid an automatic merge engine or a language for every local customization.
Protect unrelated, staged, unstaged, ignored and untracked work. Do not equate a missing file with consent
to delete or recreate it. Future operational changes must define removal and migration behavior.

### D4. Require concrete evidence for additional machinery

Review a proposed helper against a real failure, the simplest native approach and an observable success
and failure case. For example, `thin-consumer-runtime/design.md` records a skipped remote hook returning
success. A targeted presence check may be warranted. This evidence does not justify another task scheduler.
Keep agent coordination and general skill distribution in Skills. DevBase can explain how to use its components.

## Risks / Trade-offs

- **Readers mistake the target for a supported command.** Keep current usage in place, reference the synced
  revision and distinguish the charter from the release guide in both languages.
- **A customization hides a lost check.** Distinguish editable settings from executable integrity, required
  checks and project obligations. Never weaken a gate, fetch on commit or trust a changed include to ease adoption.
- **A new preset member affects builds.** Surface the change on explicit update. Preserve a reviewable result,
  offline operation after preparation and the ability to exclude the member.
- **Two active plans give different instructions.** Use the map below to flag affected decisions for the owner.
  No other artifact is amended by this change.

## Migration Plan

Only documentation is affected at application time. Review both locales together. Rollback removes the
charter sections together without changing consumer data. The following comparisons guide later reviews.
They do not authorize a migration.

| Area | Existing contract or open plan | Decision for later review |
| --- | --- | --- |
| Selection | `profiles`, `bootstrap`, `skill` and core defaults | Allow Ruff alone while preserving the explicit choices of existing installations. |
| Ownership | `sync`, `retain-project-tombi-config` | Separate local settings from delivery history and genuine path collisions. |
| Provenance | `governance`, `ci`, `guard-ci-pair-before-engine`, `verify-update-source` | Keep exact source verification and read-only CI. Distinguish pending delivery from valid local differences. |
| Execution | `gates`, `remote-includes`, `thin-consumer-runtime` | Retain checks, staged input correctness and offline hooks. Require evidence before adding a dispatcher. |
| Team process | `project-charter` | Separate agent instructions from technical checks. Review overlaps with the Skills proposal `spec-parallel-delivery`. |
