# Proposal

## Why

Shared setup can install a wrapper that a neighboring worktree cannot use, and `hook-check` can return success for that
broken shared state. Personal Lefthook configuration in one tree can add a hook group that another tree lacks, shared
relative `core.hooksPath` can resolve differently in a linked worktree, and a leftover known wrapper is not reported.
Preview and normal setup may also create the shared launcher before discovering incompatible hooks.

## What Changes

- Before any shared launcher or wrapper write, verify every affected worktree: actual Git hooks directory, effective
  `core.hooksPath` value with origin and scope, expected Lefthook hook groups from the merged effective dump, personal
  configuration, conflicting launcher state, extra known DevBase or stock wrappers, and preservation of user events.
- Refuse with the exact tree, path, configuration origin/scope and reason when effective hooks paths or expected groups
  differ or cannot be resolved. Never execute another worktree's hooks, Taskfile or job commands and never use the
  network for inventory; load only declarative Lefthook configuration with network protocols disabled.
- Repeat the strict sibling and compatibility verification under the shared setup lock, and validate expected hook
  candidates before writing the launcher. Keep strict `_siblings` checks and compatible setup behavior unchanged.
- Make offline `hook-check` apply the same shared path, expected-group and extra-known-wrapper checks instead of
  returning success for a shared installation that cannot work in an affected tree.
- Preserve unknown user hooks for unmanaged events and never automatically delete extra known wrappers or foreign
  files; report them for owner review. Document the boundaries and add isolated regressions, including single-tree
  compatibility, both audit failures, zero shared changes on refusal, deterministic race refusal and compatible
  repeated setup.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: strengthen shared setup and hook-check compatibility verification for affected worktrees, paths,
  groups, personal configuration, launchers and hook files.

## Impact

Hook runtime, isolated runtime-hook tests, English/Russian CLI and update-base guides, skill reference where needed,
changelog and the self-hosted manifest through standard local sync. Out of scope: hook continuity during replacement
(point 4a), independent/private worktree installation, changing wrapper bytes or default jobs, automatic repair or
removal of foreign hooks, arbitrary `core.hooksPath` support, consumer repositories, archive, release or publication.
