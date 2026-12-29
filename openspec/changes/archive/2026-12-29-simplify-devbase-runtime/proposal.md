# Proposal

## Why

Each simple selected check currently makes Python render a one-use Taskfile and starts Task again. The
repository no longer ships the managed Taskfile template that much of this renderer was designed for.
The optional pre-Task tool separately maintains a component catalog and a partial Git reader.
Its 0.3.0 static report can pass a malformed Taskfile and return unknown for healthy sibling worktrees.

The 0.3.0 hook layer also coordinates shared installation, remote cache checks, migration,
index snapshots and push dispatch. A single native hook manager can handle the intended workflow.

## What Changes

- Keep the remote Task entrypoint and verified selection. Invoke literal tool commands once without
  constructing another Taskfile.
- Retain native Task semantics for commands needing shell features. Remove the obsolete managed Taskfile
  generation path and its production-only duplication.
- Test real invocation, failure propagation, staged hooks and legacy migration instead of asserting generated
  YAML for simple calls.
- **BREAKING** Retire `scripts/diagnose.py`, its JSON v1 protocol, dedicated tests and standalone guides.
  Keep native errors, `dev:check`, hook validation and short troubleshooting guidance.
- **BREAKING** Replace Lefthook and the DevBase hook runtime with prek and a project-owned
  `.pre-commit-config.yaml` compatible with pre-commit. Deliver selected jobs directly and use
  native installation, file selection, staging and execution. Retire the custom hook commands.
- Keep optional uv schema validation in fast and full. Staged Tombi runs native lint and format only.
- Out of scope are a second hook manager, automatic migration, changes to the advisory license audit,
  consumer edits and changes to verified Task loading. Task configuration and sync state move separately.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `profiles`: Single execution of simple checks from the selected catalog, with equivalent outcomes.
- `diagnostics`: Retire the separate pre-Task interface and preserve existing operational diagnostics.
- `remote-includes`: Keep Task acquisition verified independently of native hook installation.
- `project-charter`: Prefer native hook behavior over custom extensions.
- `gates`: Verify selected native hooks through Git, preserving project checks.
- `stacks`: Adapt hook files, filters and staged scope to native behavior.
- `sync`: Deliver pre-commit configuration to its standard location.
- `bootstrap`: Align starter files, task mappings and tool pins.
- `docs-site`: Update the site template for native hooks.
- `tauri`: Update the Tauri template for native hooks.
- `skill`: Explain setup, upgrades and the supported boundary.

## Impact

A supporting release changes tool pins, root hook configuration, selected checks and the synced
runtime fingerprint. Projects upgrading from 0.3.0 must review custom jobs, existing installations
and retired interfaces. Previously pinned revisions keep their behavior. No live project is migrated.
