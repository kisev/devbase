# remote-includes

## ADDED Requirements

### Requirement: Shared setup verifies every affected worktree before writing

DevBase MUST verify all affected worktrees before writing a shared launcher or wrapper and MUST repeat verification
under the shared setup lock. It MUST refuse incompatible or unresolved state with exact path, origin/scope and reason
without changing shared files.

#### Scenario: Personal group mismatch

- **WHEN** one worktree's personal Lefthook configuration adds a pre-push group and another worktree does not
- **THEN** setup refuses before creating or replacing the shared launcher or wrapper, names the tree and group
  difference, and leaves all shared files unchanged

#### Scenario: Shared relative hooks path in linked tree

- **WHEN** a shared relative `core.hooksPath` resolves to the initiating tree's hooks but fails or resolves elsewhere
  in a linked worktree
- **THEN** setup refuses before shared writes, names the linked tree, actual path or resolution error and the
  `core.hooksPath` origin/scope, and hook-check does not report success

#### Scenario: Extra known wrapper and user events

- **WHEN** a known DevBase or stock wrapper exists for a group no affected tree configures, or a user hook exists for
  an unmanaged event
- **THEN** setup and hook-check refuse the extra known wrapper with its path and reason, never delete foreign files,
  and compatible setup preserves user hooks and repeated shared bytes

#### Scenario: Race and compatible singles

- **WHEN** compatibility changes between early verification and lock acquisition, or a single compatible project
  runs setup twice
- **THEN** the under-lock check refuses with zero shared changes for the race, while the compatible repeat preserves
  bytes and modes

#### Scenario: Inventory isolation and mandatory dispatchers

- **WHEN** inventory runs with empty/relative `PATH` or ambient `LEFTHOOK_CONFIG`, or personal/shared settings use
  `exclude_tags` to suppress `devbase-guard`, `devbase-staged`, `devbase-runtime` or a selected nested staged job
- **THEN** no sibling tool directory or job is used, overrides and suppression are refused before shared writes and
  from staged/check paths, while project-only exclusions still allow real mandatory dispatch

#### Scenario: Verified staged snapshots and unique object identities

- **WHEN** hook-check runs from an internal staged snapshot or alternate index, an ordinary copied `.git` tree exists,
  or two registered worktrees share an actual Git directory or index by path or existing device/inode
- **THEN** only the privately marked internal snapshot performs real single/linked checks preserving the original
  index and wrappers, while unregistered copies and duplicate actual identities are refused even with missing indexes
  before the first commit

#### Scenario: Managed hook files and foreign events

- **WHEN** a managed event path is a symlink, an extra known managed wrapper is large, or foreign files and a configured
  stock `post-commit` wrapper exist
- **THEN** reads stay bounded to managed events without following links, foreign events and files are preserved, and
  stock `post-commit` configured in effective dumps is not rejected
