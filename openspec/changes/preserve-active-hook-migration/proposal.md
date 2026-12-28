# Proposal

## Why

Stock Lefthook migration currently moves an active Git hook away and publishes the DevBase wrapper
afterwards. An interruption leaves Git without that hook, so commits can pass without the configured
checks. The existing setup lock and preview/approval modes do not make replacing an active file continuous.

## What Changes

- Preserve each active stock hook in a separate, verified backup with its exact bytes and mode before replacing it.
- Publish the complete DevBase wrapper from the same hooks directory with one atomic replacement, only when the
  target and hooks directory are owned by the current user without group or other write permission, the target is a
  regular executable file with one link, the actual hooks filesystem is verified local ext4-family or tmpfs on
  tested Linux x86-64, the wrapper references the verified trusted pinned Lefthook 2.3.3 binary path, cooperating
  setup holds the existing lock, and the operator has confirmed a maintenance window with all Git operations stopped
  by every worktree owner.
- Keep preview as a no-wrapper-write review. Require explicit maintenance confirmation only for an approved
  replacement; ordinary setup that creates no replacement keeps its existing requirements.
- Refuse before replacement without matching ownership, modes, filesystem, trusted stock path, platform support,
  confirmation or unchanged source bytes. Preserve foreign files that appear concurrently and keep initial
  missing-hook publication non-overwriting.
- Keep the existing directory setup lock, its stale-lock refusal and preview checks. A failure after backup or
  replacement begins, including an ordinary exception, retains the lock with its path and owner review procedure;
  preflight refusal leaves no new lock. DevBase does not reclaim a lock by PID, age or automatic recovery.

Out of scope: atomic replacement of a multi-hook set, a maintenance-mode command or transaction manager,
automatic rollback or backup cleanup, automatic stale-lock recovery, whole-install recovery from point 17,
private worktree installation, untested operating systems or filesystems, network or overlay storage, consumer
changes and publication.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: hook setup continuity, maintenance-window confirmation and bounded replacement guarantees.

## Impact

`scripts/devbase_hooks.py`, `tests/test_runtime_hooks.py`, English and Russian hook-update and CLI documentation,
the DevBase skill reference, bilingual Unreleased changelog entries and the self-hosted manifest refreshed through
the normal local sync. Existing setup, preview, approval, compatibility checks, wrapper bytes and preflight behavior
are preserved. Consumers must confirm stopped Git operations before approving a migration of active stock wrappers.
