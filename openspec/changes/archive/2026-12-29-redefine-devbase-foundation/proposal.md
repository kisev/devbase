# Proposal

## Why

DevBase exists to improve an engineering practice once and distribute it across projects.
Today even a project that wants only Ruff inherits a core profile, and changing a delivered line length
can block setup. The product needs a clear basis for deciding which responsibilities belong in DevBase.

## What Changes

- Establish a product charter for a library of reusable engineering components and project templates.
- Set the direction for optional presets, individual selection, persistent exclusions and project ownership
  of installed configuration. Describe explicit Task updates reviewed through Git.
- Define when a small helper is justified and which work belongs to native tools and agent workflows.
- Explain the target and current limitations together in the English and Russian architecture guides.
  Use concrete cases to assess future proposals without presenting planned behavior as available.

## Out of Scope

No implementation of component resolution, file updates, command renames, gate changes or migrations.
No new CLI, rebranding, agent orchestration, amendments to other changes or edits to consuming projects.

## Capabilities

### New Capabilities

- `project-charter`: product purpose, ownership boundaries and criteria for reviewing future DevBase changes.

### Modified Capabilities

None. The charter governs product decisions. Current operational contracts remain in force until
separately approved changes revise them.

## Impact

The eventual deliverable is bilingual guidance in `docs/{en,ru}/explanation/architecture.md`.
Consumers keep their pinned revisions, installed files, checks and release procedures.
The design identifies conflicts with existing capabilities and pending proposals for later review.
No dependency, runtime interface, additional mandatory gate or new configuration file is introduced.
