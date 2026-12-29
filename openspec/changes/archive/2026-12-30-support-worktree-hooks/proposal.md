# Proposal

## Why

DevBase 0.4.1 cannot install prek hooks in a linked worktree on Git 2.53.0 even when
Git already routes that worktree to its own hooks directory. Installing shared hooks
can disrupt a sibling checkout that still uses a different manager.

## What Changes

- Let `task dev:setup` use the current linked worktree's private hooks directory when
  the owner has explicitly selected it in that worktree's Git configuration.
- Install through prek's native `--git-dir` option, keeping the 0.4.1 file mode protection
  and the project's selected hook events. Support repeat setup and both older and newer Git clients.
- Document the one-time Git preparation, verification and rollback. Preserve normal installation
  for the main checkout, independent clones and linked worktrees without a private selection.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: Support isolated native hook installation in a prepared linked worktree.

## Impact

Projects with incompatible branches can prepare one worktree without replacing the hooks used
by the others. No changes to Git configuration by DevBase, new project keys, mandatory Git
upgrade, hook copies, custom wrappers or automatic migration. Changes to push policy, updates
to actual consuming projects and live hook activation are out of scope.
