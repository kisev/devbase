# Proposal

## Why

DevBase 0.4.2 protects two installed Git events from [prek issue 3226](https://github.com/j178/prek/issues/3226).
An update to an existing remote branch and seven other events also reproduced the change from
`0600` to `0664` on an unrelated tracked file with unstaged edits.

## What Changes

- **BREAKING** Apply the existing POSIX mode check before every Git event installed by DevBase.
  An unsafe event stops before prek starts, even if prek would skip the job.
- Keep event selection and push scheduling with prek. Verify ordinary and empty commits, mixed
  updates and operations without new commits against a named local remote.
- Document activation, refusal and recovery, the limits of post-event checks and the separate
  release requirement for a successful full check of the exact revision.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: Deliver the same protection for every selected event in normal and private
  worktree installations, preserving hook arguments and input.
- `stacks`: Extend the existing permission check to every installed hook.

## Impact

Consumers must adopt the reviewed pin and repeat `task dev:setup`. Existing installations,
direct `prek run` and plain `prek install` remain outside the new protection. The change adds
no hook events, ref parser, wrapper, dependency or CI job. It does not update live installations,
change release policy or edit consuming projects.
