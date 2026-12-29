# CLI

**Language:** English | [Русский](../../ru/reference/cli.md)

Use the [reviewed include](config.md) from the Git project root. Prepare Task, Python, prek and
[selected tools](toolchain.md). Check for existing Git hooks and review Taskfile code before running it.

## Setup

`task dev:setup` fetches the exact commit, verifies the include and publishes a verified runtime in
the external user cache. It fills missing defaults, preserves existing settings and runs
`prek install --config .pre-commit-config.yaml` with a POSIX `--hook-command` for selected local jobs.
Review existing hooks before installation because prek can chain them.
Only setup installs hooks. A clone needs setup again
before offline use. A persistent DevBase checkout is unnecessary.

On POSIX, the installed pre-commit and commit-msg hooks check tracked files with unstaged edits
before prek runs. If recreating a file under the current umask could change its permissions,
the commit stops and identifies the path. This includes files outside the job filters.
Inspection errors and Git warnings, including line-ending conversion warnings, also stop
the commit. Safe partial commits still use staged content. The check uses Git and the setup
Python interpreter offline. It covers only pre-commit and commit-msg. Other events, including
prepare-commit-msg, post-commit and pre-push, run without it.
See [updating hooks](../how-to/update-base.md) for activation, recovery and limits.

In a [prepared linked worktree](../how-to/update-base.md), set the worktree-specific
`core.hooksPath` to the absolute hooks directory under that worktree's own Git directory.
Setup then passes the Git directory to `prek install --git-dir` and keeps the POSIX check.
This works with Git 2.53 and with newer clients. A shared setting alone does not opt in.
Other checkouts keep native installation behavior. On failure, setup never retries in shared scope.

## Sync

Preview then apply the same reviewed inputs.

```bash
task dev:sync -- --dry-run
task dev:sync
git status --short
git diff
```

`CREATE` includes new paths that Git diff can miss. `UPDATE` can replace committed edits.
Reapply project choices before testing. Explicit sync can offer the same defaults again.
Identical files stay unchanged. Sync leaves the Taskfile, existing hook configuration and
deselected files alone.

A conflict blocks the entire refresh. Check HEAD, the index and actual working bytes and modes.
Resolve staged or unstaged edits, tracked deletions, links, ignored or untracked destinations
before retrying. `--resolve overwrite` cannot bypass these protections or replace a different
`LICENSE`. Exclude `core.license` to keep it. See [conflicts](../how-to/manage-drift.md).

## Offline checks

- `task --offline dev:check` validates source, selected inputs and required bindings. It preserves
  valid project edits. Run the tools to check their semantics.
- `task --offline dev:check-python-ruff-check` invokes a selected check. Unknown or unselected
  checks fail, as do missing required tools and failed commands.
- `task --offline dev:check-core-license-policy` runs the [advisory report](license-policy.md).
  Its adapter calls `licenses --project .` using the Taskfile's license inputs.
- `task --offline dev:gates` validates [tier bindings](gates.md). `task --offline --silent dev:measure`
  measures the adopted tiers. A standalone check requires neither tiers nor measurement.

A zero exit indicates success. Missing Task cache entries, changed runtime files or invalid source
bindings fail before cached code runs. Use `task dev:setup` to restore missing inputs. Stop and
inspect unexpected files or links before recovery. Never trust a checksum from the cache itself.
In [CI](ci.md) setup is disabled and sync only verifies the selected checkout.
