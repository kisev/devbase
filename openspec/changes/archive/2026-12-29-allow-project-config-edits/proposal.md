# Proposal

## Why

DevBase 0.3.0 rejects a project changing the line length in ruff.toml. The project already has
Git, a Taskfile and native tool settings. Maintaining a second account of their contents makes
ordinary customization and updates unnecessarily difficult.

## What Changes

- **BREAKING** Retire the consumer `.devbase/` directory, including config, gates and manifest.
  Keep selection and the reviewed source pin in the root Taskfile. Offer native Task tiers as the optional
  core.gates component.
- Deliver selected templates at standard paths. Setup preserves existing settings. Explicit
  sync can refresh committed defaults for reconciliation in Git. Protect unrecoverable work.
- Check actual inputs and required behavior. Preserve source and execution integrity, offline
  checks, local overrides, existing merge requirements and nonblocking license reporting.
- Exclude automatic migration, semantic merging, a replacement state file, extra CLI, consumer
  edits, a second hook manager and changes to which presets are implicit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync`: Explicit template delivery, recoverable updates and verification without a manifest.
- `project-charter`: Explain ownership and repeat refreshes.
- `governance`: Use reviewed source references and Git history for provenance.
- `remote-includes`: Bind setup and offline execution to the root Taskfile.
- `gates`: Make the three tiers optional while preserving adopted checks and DevBase’s own full gate.
- `profiles`: Take selection from the project Taskfile.
- `bootstrap`: Generate projects with standard configuration paths.
- `ci`: Verify the selected source and run without updating the project.
- `skill`: Document selection, migration and Git review.
- `stacks`: Use native settings and Task inputs for stack checks.
- `docs-site`: Generate the docs site with the revised integration.
- `tauri`: Generate the desktop skeleton with the revised integration.
- `licenses`: Preserve explicit license inputs and advisory reporting.
- `security`: Keep selected security checks and tier coverage.

## Impact

Follows `modernize-devbase-testing` and preserves its test defaults for DevBase and the Python starter.
Applies to DevBase itself, new projects and consumers explicitly adopting this revision after
the prek transition. Older pins keep their original behavior. Updating requires moving the
project's choices and preserving its checks before retiring old files in a reviewed change.
