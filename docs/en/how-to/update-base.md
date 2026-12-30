# Update DevBase safely

**Language:** English | [Русский](../../ru/how-to/update-base.md)

To restore a clone at its current revision, check hook ownership and run `task dev:setup`.
It restores the verified runtime, installs selected hooks and fills missing settings.
For an update, first agree on the new revision and any project deviations in OpenSpec.

## Rehearse in an independent clone

Freeze the live Taskfile and CI pins. Record HEAD, status, file modes, hashes and index entries privately.
Use `git clone --no-local --no-hardlinks` at the same commit with independent Git metadata, hooks and caches.
If a second tree is needed, use `git worktree add --detach` inside that clone only.

Review `git diff --cached --binary HEAD` and `git diff --binary` locally. Transfer approved paths, renames
and deletions through private patches, applying the staged patch with `git apply --index` and then the working
patch with `git apply`. Copy reviewed untracked files from `git ls-files --others --exclude-standard -z`
separately, preserving modes. Exclude secrets, ignored data and external links. Recreate required writable
ignored paths and dependencies privately. Compare both diffs and the file inventory again. Stop on mismatch.
Leave the original index, stash and hooks intact.

## Migrate a project using the old layout

Projects pinned to older releases keep their original workflow. To move from 0.3.0, review the old
`.devbase/config.toml`, `gates.toml` and `manifest.json` in the clone.

1. Copy the selection, filters, license inputs and required locks into the
   [root Taskfile variables](adopt-components.md). Preserve native settings, mise pins and local jobs.
2. Transfer required checks and their order into named Task calls. Keep the existing merge policy,
   CI callers and project-specific checks. [Review workflow dependencies](configure-ci.md).
3. Identify the old generated destinations. Remove retired `.devbase/` files explicitly after reviewing
   their contents and preserving local work. New commands reject an incomplete transition.
4. Replace the old loader and pin as a unit using the [reviewed include](../tutorials/getting-started.md).
   Review the exact public commit, its raw URL and the SHA-256 of `remote/taskfile.yml`.
   Use the same reviewed inputs for preview and application. A newer branch tip cannot advance this pin.

## Refresh and reconcile

On a migrated project update `DEVBASE_COMMIT`, the raw URL and `DEVBASE_TASKFILE_SHA256` together.
Review workflow references separately. In the clone, run the preview, inspect its paths and only then apply.

```bash
task dev:sync -- --dry-run
task dev:sync
git status --short
git diff
```

Review new files separately because `git diff` omits untracked additions. Suppose your committed
`ruff.toml` sets `line-length = 120`. The update offers 100 and changes `target-version` from
`"py312"` to `"py313"`. Restore 120 from the old version while retaining `"py313"`.
Do the same for any customized settings. Compare selected hook snippets with the existing
`.pre-commit-config.yaml` manually. See [conflicts](manage-drift.md).

```bash
task --offline dev:check
task --offline dev:check-python-ruff-check
task --offline dev:check-python-ruff-format
```

Run all other required checks, including `task --offline full` for tier adopters.
With identical template bytes, a second actual sync reports `No changes`. After you commit your
preferences another explicit sync may offer the same defaults again. Setup and CI preserve valid edits.
Keep live pins frozen until all independent regression owners confirm success on the same inputs,
including CI and partial staging. An interrupted or failed run or a preview alone is insufficient.
Promote and commit only with explicit authorization.

## Keep hooks private to a linked worktree

Use this route if the main checkout needs to keep its current hooks. Leave shared Lefthook
hooks installed and skip the uninstall instructions in the next section. Rehearse in an
independent clone first. From the linked checkout, inspect Git's settings and record the
previous values and hook scripts. An unset key normally returns status 1.

```bash
git worktree list --porcelain
git config --show-origin --show-scope --get-all core.hooksPath
git config --show-origin --get-regexp '^(extensions\.worktreeconfig|core\.(bare|worktree))$'
git rev-parse --path-format=absolute --git-dir --git-common-dir --git-path hooks
```

Confirm the first two paths differ. Check the effective hooks of each checkout, including any
registered through Git configuration. Use a private directory with no redirections, shared files
or competing hooks. Enabling `extensions.worktreeConfig` affects the repository. Review
`core.bare` and `core.worktree` with its owner before enabling it. If needed and approved, run
`git config --local extensions.worktreeConfig true` once. DevBase never changes these settings.

After approval, update the reviewed pin and pause other Git writes. Changing the path can
temporarily leave the linked checkout without hooks. Run these commands there, stopping on error.

```bash
git config --worktree core.hooksPath "$(git rev-parse --absolute-git-dir)/hooks"
git rev-parse --path-format=absolute --git-path hooks
task dev:setup
```

Verify the path, repeat setup and test real Git events in the clone. Check partial commits,
rejected messages and a push with an outgoing commit to a local bare remote. Confirm each selected
job runs once, failures block Git and main still runs its original hooks. Test every Git client in use.

If installation conflicts with a prior registration, stop and review ownership. Never force a shared
install. To roll back, restore the previous worktree value or run `git config --worktree --unset core.hooksPath`
if there was none. Restore the matching pins and verify Git events again. Leave the extension
enabled if other worktrees depend on it.

## Move from Lefthook to prek

Inspect active Git hooks before installing anything. An unset `core.hooksPath` normally returns status 1.

```bash
git worktree list --porcelain
git config --show-origin --get-all core.hooksPath
git rev-parse --git-path hooks
```

Identify the effective directory and owner of each event. Save scripts, executable modes, config and old
pins privately. For confirmed stock Lefthook use `lefthook uninstall` with its old config still present.
Retire custom wrappers individually with owner approval. Leave unrelated hooks intact. Installing over a
script can chain both versions and run a check twice.

Pin `"aqua:j178/prek" = "0.6.2"` in `mise.toml`. Review the selected jobs, regex filters and stages,
preserving local checks. Run `prek validate-config .pre-commit-config.yaml` and `task dev:setup`.
Never force installation. Test accepted and rejected commits, partial staging and every configured event
through Git in the clone. If enabled, test a rejected message and push an empty commit to a local bare remote.
Confirm each check runs once, failures block Git and pending edits return.

## Protect unstaged files on POSIX

After upgrading from 0.4.2 or earlier, review the active hooks and repeat `task dev:setup`
in each prepared checkout, including private worktrees. Updating the pin, sync, check and CI
do not change installed hooks. Direct `prek run` and a plain
`prek install` bypass the temporary protection for [prek issue 3226](https://github.com/j178/prek/issues/3226).
Setup protects every selected Git event. A refusal stops prek before it hides pending edits.
For a `post-*` event, Git has already performed the operation. Check the result and address
the missed job separately.

For example, restoring a tracked file with unstaged edits could change
its mode from `0600` to `0664` under umask `002`. If the hook refuses to run, inspect
the reported path. Finish that edit separately or use an isolated checkout. Do not stage
unrelated work or relax permissions to get past the check. Resolve inspection errors first.

Git filters and line-ending conversion can change file contents during restoration even when
permissions are safe. Warnings from the inspection command stop the hook. Run `git diff`,
review `.gitattributes` and `core.autocrlf`, and verify the restored bytes in the clone.

The check covers ordinary Unix permission bits. ACLs, unusual filesystems, concurrent
edits and changes by the jobs themselves can affect the outcome. It cannot repair existing changes.
Before retiring the check, verify the upstream fix with native prek alone in a disposable clone.
Check contents, modes and staged entries across all supported events with unrelated and
partially staged edits. After approval, update the pin and repeat setup.

## Check pre-push behavior

Use a named local bare remote and push twice. The second push must advance an existing branch.
The first push alone can miss the permission issue. An unsafe edit can block even a deletion-only
push because the check runs before prek reads stdin.

With safe files and current remote-tracking refs, an unconditional job runs once for outgoing
commits, including an empty commit or a push that also deletes a branch. A no-op, deletion or
new branch at a known published commit can skip the job. Advancing an existing branch to a
commit already on another branch can still trigger it. DevBase keeps prek's selection.

Verify on a clean candidate. When prek hides edits, a job can see the Taskfile from the index.
A skip proves nothing about the revision, and one run cannot certify every pushed ref.
Require a successful full check of the exact release commit before publishing.

## Roll back

Restoring an older installation can reintroduce the permission issue. Keep affected operations
on hold if the previous revision is unsafe.

Restore the previous reviewed Git snapshot, matching Taskfile, CI pins, configurations and any older
release files together. For a committed update use a reviewed `git revert`. Review new files separately.
If hooks changed, uninstall only the newly installed events with `prek uninstall` and restore the old
manager or saved scripts and modes. Restore the runtime using that revision's setup procedure.
Repeat the Git event tests and required checks.
