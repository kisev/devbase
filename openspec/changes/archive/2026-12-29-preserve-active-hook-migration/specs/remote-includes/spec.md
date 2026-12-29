# remote-includes

## ADDED Requirements

### Requirement: Active stock hooks have verified backups before replacement

Before replacing an active stock Lefthook wrapper, DevBase MUST save a separate copy of every old wrapper with
its exact bytes and permission mode, verify each copy, and keep those backups after success or failure. It MUST NOT
move or remove the active path to create a backup.

#### Scenario: Backups complete before the first switch

- **WHEN** approved migration starts with stock `pre-commit`, `commit-msg` and `pre-push` wrappers
- **THEN** three verified backup files retain each old wrapper's bytes and mode before any wrapper path changes,
  and every old wrapper path remains executable at its original location

#### Scenario: Interruption during switching

- **WHEN** the process exits with status 79 immediately before or after each wrapper replacement
- **THEN** every previously active hook path still exists and is executable with exact old or verified new bytes,
  and the backup files retain the exact original bytes and modes

### Requirement: Replacement preserves a continuous active hook path

Approved migration MUST publish a fully written and verified new wrapper from the same hooks directory using one
atomic replacement of the active path. It MUST require a regular executable target and hooks directory owned by the
current user without group or other write permission, plus the existing shared setup lock. It MUST refuse before
replacement when ownership, mode, target identity or platform guarantees are absent.

#### Scenario: Approved migration with safe target

- **WHEN** preview has been reviewed, cooperating setup owns the shared lock, and the target still has the verified
  stock bytes, ownership and owner-only write modes
- **THEN** the active wrapper changes atomically to the verified DevBase bytes without a missing-path interval

#### Scenario: Unsafe target or platform

- **WHEN** the hook or hooks directory is linked, writable by group or other users or has another owner, the hook is
  multiply linked, or Linux x86-64 is not the current platform
- **THEN** setup refuses before replacing or backing up wrappers, leaves all paths, bytes and modes intact and
  changes no file modes

#### Scenario: Ordinary setup without replacement

- **WHEN** setup only checks current wrappers or installs missing hooks and no active stock wrapper is replaced
- **THEN** it does not require maintenance confirmation and preserves existing wrapper bytes and modes

### Requirement: Replacement requires a verified local filesystem

Before backup or replacement, DevBase MUST inspect the actual filesystem of the hooks directory and accept only the
tested local filesystem types on Linux x86-64. It MUST refuse network, overlay, unknown or ambiguous filesystems
before changing hooks.

#### Scenario: Verified tmpfs or ext4-family hooks directory

- **WHEN** the hooks directory is on tested local tmpfs or ext4-family storage with safe ownership and modes
- **THEN** replacement performs one complete same-directory atomic wrapper switch on that filesystem

#### Scenario: Network, overlay or unknown filesystem

- **WHEN** the actual hooks directory is on a network, overlay, unknown or ambiguous filesystem
- **THEN** setup refuses before backup or replacement and leaves hooks, modes and lock unchanged

### Requirement: Approved replacement requires a stopped-Git maintenance window

Approved migration MUST require explicit operator confirmation, in addition to preview and approval, that every
affected worktree owner stopped all Git operations for the maintenance window.

#### Scenario: Confirmed window replaces active hooks

- **WHEN** preview has been reviewed and approval includes explicit confirmation that all owners stopped Git
  operations
- **THEN** setup may replace verified stock wrappers using verified backups and atomic per-path switches

#### Scenario: Approval without confirmation

- **WHEN** approval would replace an active stock hook but confirmation that all owners stopped Git operations is
  absent or incorrect
- **THEN** setup refuses before backup or replacement and leaves every hook path, byte and mode unchanged

### Requirement: Migration accepts only the verified trusted stock binary path

DevBase MUST migrate only exact stock wrapper bytes whose two embedded binary paths equal the independently resolved
path of the trusted pinned Lefthook 2.3.3 binary verified by version. It MUST NOT execute, open or resolve a binary
path taken from the inspected wrapper. Unconfirmed paths MUST be preserved and refused with a reason.

#### Scenario: Custom embedded binary path

- **WHEN** a stock-looking wrapper replaces both embedded binary paths with another path that preserves the
  normalized stock digest
- **THEN** migration refuses with the wrapper path, leaves its bytes and mode unchanged and creates no backup or
  lock, while ordinary pinned stock migration still succeeds

#### Scenario: Unconfigured extra known wrapper detection

- **WHEN** an extra known stock or DevBase wrapper exists for an unconfigured managed event
- **THEN** shared compatibility still diagnoses and refuses it without deleting the foreign file

### Requirement: Concurrent or foreign files are never overwritten

DevBase MUST preserve a foreign file that appears where an expected hook was missing or changed during migration.
Initial publication of a missing hook MUST NOT replace an existing path, and replacement MUST stop when the target
identity or bytes no longer match the verified stock wrapper.

#### Scenario: Foreign hook appears before initial publication

- **WHEN** another file appears at a missing expected hook path before DevBase publishes its wrapper
- **THEN** DevBase refuses with that path and preserves the foreign bytes and mode

#### Scenario: Target changes before replacement

- **WHEN** the stock hook is changed or replaced after its backup and before its switch
- **THEN** DevBase does not replace or delete that path and reports its state for owner review

### Requirement: Failed switching preserves decisions for safe retry

A failure after backup or replacement begins, including an ordinary exception, MUST retain the shared setup lock and
report its path and owner verification procedure. Preflight refusal before migration begins MUST leave no new lock.
Repeat MUST refuse while the lock remains and MUST NOT reclaim it by PID, age or automatic recovery.

#### Scenario: I/O error after first wrapper switch

- **WHEN** the second replacement fails with an I/O error after the first wrapper changed and backups exist
- **THEN** the lock remains with its path and owner review steps, wrappers retain exact new, old, old bytes and modes,
  backups stay intact, and repeat refuses until an owner verifies no installer or Git operation is active and removes
  the empty lock explicitly

#### Scenario: Retry after owner verification

- **WHEN** an interrupted migration leaves mixed exact old and new wrappers plus the existing lock, and an owner
  later removes that lock without removing other files
- **THEN** repeat approval refuses under the lock, then after lock removal completes only remaining stock switches
  or refuses any unknown target while retaining every backup and foreign file

### Requirement: Replacement guarantees are limited to one path and cooperating writers

DevBase MUST NOT claim atomicity for a multi-hook set, protection from arbitrary non-cooperating writers, or
support for unverified platforms and filesystems. A mixed old/new set during recovery MUST remain explicitly allowed
until whole-install recovery is designed separately.

#### Scenario: Crashing between wrapper switches

- **WHEN** an interrupted migration has switched one hook but not the others
- **THEN** each hook path remains independently executable with old or new verified bytes while DevBase reports no
  whole-set atomicity guarantee
