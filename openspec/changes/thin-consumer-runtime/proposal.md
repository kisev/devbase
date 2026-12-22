# Proposal

## Why

Each project tracks another engine, license pack and generated Task and Lefthook configuration.
Missing copies can silently disable checks. Pilot projects can switch together to a single runtime contract.

## What Changes

- **BREAKING** Keep only `config.toml`, `gates.toml` and `manifest.json` under `.devbase/`.
  Require runtime integrity evidence in schema 3. Replace copied executables with verified external inputs.
- Keep native Task includes for main, tags and full commits. Restore the locked revision with `task dev:setup`
  and apply reviewed changes with `task dev:sync`.
- **BREAKING** Retain native Lefthook `remotes` with automatic fetching disabled. Install a Git preflight
  before Lefthook because a missing remote currently allows it to skip the entire group successfully.
- Generate selected checks and jobs at execution time. Keep actual project tool configurations,
  optional reusable workflows and `LICENSE` as managed outputs.
- Bind CI to exact verified inputs. Use the same entrypoints in DevBase with its local source.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync`: thin state, cache integrity, restoration and conflict protection.
- `remote-includes`: Task acquisition, verified Lefthook remote launch and trust boundaries.
- `bootstrap`: generated entrypoints and offline smoke contract.
- `profiles`: executable checks resolve through the runtime.
- `licenses`: standalone pack runs outside the project.
- `ci`: verified source execution and selected task and hook contracts.
- `security`: full-only checks use the runtime.
- `stacks`: replace floating compatibility with revision-bound staged checks.

## Impact

Change DevBase engine, templates, local entrypoints, CI, tests and bilingual guidance. Pilots must replace
their own hook entrypoint and explicitly migrate. Align the DevBase skill and its examples with this migration.
No consumer edits, automatic publication, new dependencies, policy changes or reduced gate coverage.
