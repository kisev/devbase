# Proposal

## Why

With DevBase 0.4.0, prek 0.6.2 can change Unix permissions while hiding and restoring unstaged edits,
even on a tracked file outside the selected hook's filters. A check inside a hook job runs too late
to prevent [prek issue 3226](https://github.com/j178/prek/issues/3226).

## What Changes

- Keep one explicit `task dev:setup` and the existing prek pin. Use the native installer's hook
  command to check for permission changes before prek can touch the worktree.
- **BREAKING** On POSIX, refuse an affected commit if a tracked file with unstaged edits could
  change mode. Identify the path and give a safe next step. Allow ordinary partial commits.
- Keep project jobs, staged content selection and restoration with prek. Retire this temporary
  check once a verified upstream fix covers the regression.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: Deliver the temporary check through native installation and explain its limits.
- `stacks`: Distinguish safe partial commits from those requiring refusal before execution.

## Impact

Projects adopt the change by updating the reviewed pin and repeating setup on a prepared checkout.
Existing hooks and direct invocations of `prek run` remain unchanged until explicitly addressed.
There is no new dependency, settings file, hook manager or CI job. The change excludes automatic
hook migration, worktree configuration, permission repair, edits to consumers and changes to
their verification policies.
