# Design

## Context

The integrated shared-worktree compatibility check prepares and validates affected wrappers under
`.git/devbase-setup.lock`, but the original migration renamed the active path into a backup directory before creating
the DevBase wrapper. A process exit between those operations left no hook at that path. Preview and approval remain
required to protect custom files, and the lock is an empty directory shared by cooperating setup processes. Both an
abrupt process exit and an ordinary failure after mutation begins can leave backups, wrappers and that lock behind.

Only the stock Lefthook 2.3.3 Linux x86-64 template is migratable. The current wrapper publication uses a complete
temporary file and a non-overwriting hard link, which preserves a file that appears first at a missing path. That
behavior must remain for initial installation.

## Goals / Non-Goals

**Goals:** verify separate copies of old bytes and modes before any switch; atomically replace one active wrapper path
with a complete verified file on checked local storage; require explicit maintenance-window confirmation only when
replacing active hooks; accept only a trusted pinned stock binary path; preserve foreign files and detectable
concurrent changes; retain the existing lock on started failures while removing preflight locks; converge safely
after explicit owner lock removal.

**Non-Goals:** atomic multi-file publication, a maintenance-mode command, a transaction manager, automatic rollback,
automatic stale-lock recovery, backup deletion, whole-install recovery, arbitrary filesystem or platform support,
arbitrary writer exclusion, consumer changes and network access.

## Decisions

- Require `DEVBASE_HOOK_MAINTENANCE=all-git-stopped` only when `DEVBASE_HOOK_MIGRATION=approve` would replace active
  stock wrappers. The operator confirms that every worktree owner stopped all Git operations for the window. Preview
  remains the review step without wrapper writes, and ordinary setup that keeps or creates wrappers without an active
  replacement keeps existing requirements. A dedicated maintenance-mode command or transaction manager is rejected as
  a larger interface and state machine.
- Keep `.git/devbase-setup.lock` and `.git/devbase-previous-*` paths. Track whether backup or replacement mutation
  began. On a started migration failure, including an ordinary `OSError` such as `EIO` or another exception, retain
  the lock, wrap the error with its path and owner verification procedure, and require the owner to verify no hook
  installer or Git operation is active, inspect hooks and backups, then remove the empty lock explicitly. Preflight
  refusals before backup begins remove the lock installed for that attempt. Never reclaim a lock by PID, age or
  heuristic.
- Before backup or switch, require tested Linux x86-64, inspect the actual hooks directory with `fstatfs` through
  standard-library `ctypes`, and allow only local ext4-family and tmpfs magic values actually exercised by tests.
  Refuse network, overlay, unknown and ambiguous filesystem types. Require the hooks directory and executable target
  to be owned by the effective user with no group or other write bits, the target regular and single-linked, and a
  typical `umask 022` stock wrapper/hooks directory mode accepted. Never chmod foreign files or directories to make a
  check pass. The maintenance confirmation covers stopped cooperating Git operations; the advisory lock does not
  exclude arbitrary writers.
- Resolve the trusted Lefthook command independently from the anchored PATH, resolve links to its installed binary
  path, confirm the pinned 2.3.3 Linux x86-64 path shape and run that trusted binary's version command. Migration
  compares the two embedded paths in the candidate wrapper to that trusted path without executing, opening or
  resolving a path taken from the candidate wrapper. Unconfirmed paths or failed trusted resolution preserve and
  refuse the candidate. Keep broader stock recognition for extra unconfigured wrappers required by the shared
  compatibility check, which never deletes them.
- Copy each old wrapper into a new private backup directory with `O_NOFOLLOW` and exclusive creation, preserve exact
  permission bits, flush the file and directory, then reread and verify bytes, mode and regular-file identity. Create
  all backups before the first replacement. Keep old paths untouched during backup so failure here leaves every
  wrapper active.
- For each stock wrapper, prepare the complete new wrapper in a temporary file in the same hooks directory, set its
  executable mode, flush and fsync it, and verify its bytes and mode. Immediately before switching, recheck the
  original path's recorded device, inode, size, modification time, bytes and mode. Replace only that one path with
  `os.replace`, fsync the directory and verify the new wrapper. Remove a leftover temporary file on handled errors; an
  abrupt exit may leave it, and retry must not treat it as a hook.
- Missing expected hooks continue to use no-clobber publication, current wrappers are verified and kept, and unknown
  or linked candidates refuse before backup or switch. An interruption can leave a mix of exact old and new hooks;
  retry classifies each path independently and switches only remaining stock wrappers. Rollback and recovery of a
  complete coordinated set remain point 17.

## Risks / Trade-offs

- An arbitrary writer that ignores the lock and maintenance confirmation can change a path between the final identity
  check and `os.replace`. Standard replacement has no compare-and-swap condition. The window is narrowed, ownership
  and confirmation are required, and documentation states the non-cooperating writer boundary.
- `os._exit` exercises process interruption and simulated `EIO` exercises ordinary started failures, but not power
  loss or every filesystem fault. File and directory flushing improve durability without proving atomicity beyond
  tested local ext4-family and tmpfs paths; other filesystems and platforms refuse migration.
- A started failure intentionally leaves the existing directory lock and possibly a prepared temporary file.
  Automatic cleanup could remove another installer's state or another owner's file, so an owner must verify and
  remove the lock explicitly.
- Personal hooks and jobs can differ while compatibility checks allow them; replacement preserves each individual
  active path but cannot make a mixed-generation set semantically uniform. Point 17 owns coordinated recovery.

## Migration Plan

Run targeted disposable-repository tests with abrupt-exit injection before and after every wrapper replacement
including `commit-msg`, simulated `EIO`, trusted and custom binary paths, group/other mode refusal, real available
tmpfs and ext4-family storage, negative filesystem magics, lock contention and owner-cleared retry. Then refresh the
self-hosted manifest with local sync, run targeted checks, `fast` and OpenSpec validation. Do not change consumers,
real installed hooks or active Git state. Rollback of the implementation is a normal operator-managed source revert,
with preserved backup directories left for explicit owner use.
