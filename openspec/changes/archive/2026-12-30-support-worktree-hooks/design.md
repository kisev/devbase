# Design

## Context

DevBase 0.4.1 (`975e041321e054027debb054825610ad889c06821ee6f69d4764743733b1a20b`)
uses prek 0.6.2. In an isolated linked checkout, plain setup failed on Git 2.53.0.
On Git 2.56.1 it registered the hooks, but Git 2.53.0 could not see those registrations.
With the same private path, native `--git-dir` installation worked twice on both versions.
Each Git client ran the private pre-commit hook, the main checkout ran its original hook,
and the protected event refused a risky edit without changing mode 0600.

## Goals / Non-Goals

Keep one setup command and one native installer. Limit the change to selecting its destination.
Keep the existing project-owned YAML, offline execution and POSIX guard. No worktree manager,
file copying, Git upgrade, new pin or changes to which pushes trigger project jobs.

## Decisions

- Use Git's own worktree setting as the opt-in. Ask Git from the project root for the absolute
  Git directory, common directory, worktree-scoped `core.hooksPath` and effective hooks path.
  Compare Git directories to distinguish a linked checkout from an independent repository.
  A shared or global setting alone is not consent. With `extensions.worktreeConfig` disabled,
  `git config --worktree` can refer to shared configuration. Check actual scope.
- For the private route require the absolute `<current-git-dir>/hooks` path and effective
  destination to agree. Refuse ambiguous settings, links redirecting the destination and
  inspection failures. Never pass an arbitrary user-supplied path to the installer.
- Extend the existing install argument list with `--git-dir <current-git-dir>`. Pass the
  directory above `hooks`. Preserve the existing `--config` and POSIX `--hook-command`.
  Do this on both Git versions so one prepared worktree can be used by both clients.
  Preserve normal native installation outside the private route.
- Keep native failure handling. A separate probe confirmed that prek rejects installing
  a private script over its existing worktree registration. Surface the conflict. Do not
  uninstall, force, chain managers deliberately or retry with `--scope repo`.

## Risks / Trade-offs

- Changing Git's path before installation can temporarily leave a checkout without active
  hooks. Rehearse in a disposable clone, pause Git writes during the switch and restore the
  previous setting on failure. Verify actual events before resuming work.
- The worktree configuration extension affects the repository. The owner must review existing
  settings, including `core.bare`, `core.worktree` and current hook ownership, before enabling
  it. DevBase must never enable it silently or reconfigure neighboring trees.
- The existing file mode guard covers installed pre-commit and commit-msg events only.
  Preserve the 0.4.1 limits. No network or DevBase checkout is needed to run the installed hooks.

## Migration Plan

Document the one-time owner-approved Git preparation and reversal. Record current settings
and effective hooks first. After enabling worktree configuration where appropriate, set the
private path for the intended linked checkout only, pin the reviewed DevBase version and run
`task dev:setup`. Verify repeat setup, installed Git events, failure propagation and main's
original behavior. Keep the old manager in other trees untouched. Roll back by restoring the
recorded worktree setting and prior reviewed pins. Do not disable an extension used by siblings.
