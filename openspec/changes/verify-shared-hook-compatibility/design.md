# Design

## Context

DevBase wrappers and Lefthook launchers live in the shared Git common hooks/info directories. Linked worktrees share
those directories but have separate personal Lefthook configuration and can inherit different effective Git hook paths
through `core.hooksPath`. Existing setup checks only the initiating tree's paths and expected wrapper names, and
`hook-check` rejects only missing or conflicting wrappers in its expected set. Existing stock migration and strict
sibling file checks remain in place.

## Goals / Non-Goals

Goals: refuse incompatible shared installations before shared writes, repeat verification under the setup lock, make
read-only `hook-check` reflect shared compatibility, preserve compatible trees and user events, and keep diagnostics
precise without executing foreign code or using the network.

Non-goals: hook continuity during replacement (point 4a), isolated/private worktree installation, changing wrapper bytes
or default jobs, deleting foreign hooks, resolving arbitrary `core.hooksPath` values, automatic repair, consumer
changes, archive or publication.

## Decisions

- Enumerate worktrees from `git worktree list --porcelain -z` and include the initiating tree. For each tree inspect
  Git metadata with repository bindings cleared: actual common directory, top-level root and effective hooks path, plus
  all `core.hooksPath` entries with origin/scope for diagnostics. Require every affected tree's effective hooks path to
  equal the shared local hooks directory and reject linked or unresolvable directories. Explicit settings that resolve
  to the same shared hooks directory are accepted; arbitrary or relative paths that differ are refused with their
  origin and scope.
- Derive expected hook groups from each tree's effective merged Lefthook dump with `lefthook dump --format json`, using
  the existing launcher validation on every tree. Run inventory dumps with `GIT_ALLOW_PROTOCOL=none`,
  `GIT_TERMINAL_PROMPT=0`, verbose tracing removed and repository bindings cleared; never run hooks, Taskfile commands
  or job commands, and never fetch remotes. Missing remote cache is rendered without network as Lefthook does. Require
  effective groups, remote/extends metadata and pre-commit guard filters to match across all trees; personal
  configuration that adds or removes a hook group, filters pre-commit or changes remote/extends metadata is refused.
  Personal jobs that only add entries inside an existing valid group remain allowed.
- Verify the launcher target read-only before lock and under lock: reject linked cache directories, existing foreign
  checkout and conflicting bytes while allowing a missing target to be installed later. That prevents preview or
  normal setup from writing a shared launcher for an incompatible tree. Keep existing launcher conflict messages.
- Validate expected hook candidates and mode constraints before writing the launcher as well as during installation.
  Stock wrappers remain reviewable with preview/approval; unknown wrappers, links and missing expected files are refused
  before shared writes. Extra files in the shared hooks directory matching a known DevBase wrapper or stock Lefthook
  template for an unconfigured hook name are diagnosed and refused by setup and hook-check, never deleted. Unknown user
  hooks for other events are preserved untouched and do not block compatible installation.
- Anchor every inventory tool invocation to absolute `PATH` entries resolved against the initiating tree, including
  empty and relative elements and child Git calls inside `lefthook dump`. Never inherit a sibling working directory
  for tool lookup, never mutate project task environments and refuse ambient `LEFTHOOK_CONFIG` overrides before shared
  writes; internal rendered staged config remains a private child environment.
- Verify expected pre-commit jobs cannot be suppressed through `exclude_tags` targeting mandatory dispatchers
  `devbase-guard`/`devbase-staged`, the injected `devbase-runtime` tag or any job name selected from the project's
  recorded components and runtime hook templates, without a manual component list, task execution or blocking
  project-only exclusions. Resolve relative/absolute overrides before following symlink or task paths.
- Recognize a staged snapshot only through a private marker written by `_pre_commit` beside the temporary view,
  recording the source tree, exact `.git` gitdir binding, private index path and device/inode of the index and temp
  parent, with restrictive ownership/mode checks. Do not authorize ordinary copied `.git` trees by path name,
  `DEVBASE_ACTIVE_HOOK`, `GIT_INDEX_FILE` presence or `.git` alone; compare snapshot configuration with real trees and
  reject actual git-dir/index path or `(st_dev, st_ino)` duplicates (allowing missing index before the first commit)
  without breaking single/linked partial-index or alternate-index flows.
- Limit managed wrapper inspection to real DevBase-managed events, reject managed-event symlinks without following
  them, bound reads before comparing, and inspect each candidate once. Preserve foreign events such as configured stock
  `post-commit`, unreadable foreign files and unrelated executable backups.
- Keep `_siblings` strict and re-run it together with the compatibility inventory under lock. `hook-check` runs the
  shared path/group/extra-wrapper compatibility checks read-only (reusing the current tree's validated launcher dump),
  so a broken shared wrapper or path returns non-zero instead of false success. A single compatible tree does not
  require duplicate dumps and keeps ordinary setup and hooks working.

## Risks / Trade-offs

- Inventory is metadata/configuration inspection at a point in time. A change after the under-lock check or during
  publication is handled only by existing locks and later checks; point 4a remains separate.
- Personal configuration is loaded by the pinned Lefthook dump as data, not executed; malformed config, unavailable
  remote metadata or unexpected remote/extends differences fail closed with the tree path. Network is disabled.
- Existing unknown hooks for unmanaged events could be broken by other owners, but DevBase does not manage or remove
  them. Extra known wrappers require explicit owner review to avoid silently deleting prior installations.
- Preview still prepares runtime/cache/launcher for compatible trees; this change does not claim preview is entirely
  read-only. It refuses compatible-incompatible shared writes before mutation.

## Migration Plan

Review sync and run targeted compatibility regressions on disposable repositories (including both audit failures,
race, single project and repeated setup). Refresh the self-hosted manifest with standard local sync, run fast checks
and validate OpenSpec. No consumer edits or automatic cleanup are performed.
