# Update the base content

**Language:** English | [Русский](../../ru/how-to/update-base.md)

DevBase records a content-based `base_fingerprint` and a `base_source` (`url` and exact full commit SHA) in
`.devbase/manifest.json` for the supplied DevBase base.

A new git commit in DevBase alone never makes a pinned project stale. Changed base content or an explicit base-source
update does.

Remote consumers adopt DevBase with:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- the remote lefthook `remotes` config (`configs: [remote/lefthook.yml]`);
- `task dev:setup`.

No local DevBase checkout, symlink or `source` path is required.
In CI set `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` to the verified checkout and its `remote/taskfile.yml`.
With `CI=true`, DevBase tasks and direct engine invocations require both as a matching local pair and fail before
source or runtime access and writes when the pair is missing, incomplete or mismatched; direct operations require
matching `--devbase`, reject `--remote` and refuse `setup`. Project tasks that do not invoke DevBase are unaffected.

## Restore a clone

Run `task dev:setup` after cloning or if the Task include, external runtime or Lefthook launcher is missing.
Setup restores the exact manifest commit, even after `main` advances. It leaves tracked files untouched.
Setup publishes the shared Lefthook remote launcher under native Lefthook 2.3.3 ref encoding (`test-ref` becomes
`devbase-test--ref`); `main`, `0.2.0` and full 40/64-character SHA paths stay unchanged. Unsupported refs fail before
shared writes, and stale single-hyphen paths are left untouched.
Restore is not an update: use a verified local `DEVBASE_SOURCE`/`DEVBASE_TASKFILE` pair at the manifest commit,
or the old 0.2.0 loader/CLI with its existing restore contract; the new loader verifies the manifest commit and
matching include digest, does not pass new flags to the old CLI, and never applies a newer target. If the commit
is unavailable or the verified include bytes differ from the manifest, stop and check the manifest and refs.
Do not substitute a newer checkout. Transition an old project explicitly with a reviewed new `dev:sync --target-commit`
(coordinated root checksum and cache warm-up), then verify with locked `task --offline dev:check`.

Fresh adoption on a moving ref requires an explicit full target commit and reviewed include checksum:
`task dev:setup -- --target-commit <full SHA>`. The loader fetches exactly that commit; preview and apply never
resolve a moving ref again. A pre-verified local pair or raw SHA with matching Lefthook ref remains available.

The project and Task include can execute code before `runtime_sha256` is checked. Review the include and its
checksum before accepting changes. Pin the reviewed SHA-256 of `remote/taskfile.yml` with one YAML anchor used by
native Task `checksum` and `DEVBASE_TASKFILE_SHA256`; an unbacked variable or template in `checksum` is rejected.
Task 3.55.0 does not template `checksum`, so use `checksum: *alias` with a literal anchor. Remote apply and fresh
setup require verified include bytes; old cached loaders are refused with migration guidance rather than protected.
Serialize Task 3.55.0 loads that share a cache.
The root Taskfile is trusted project input: Task verifies native `includes.devbase.checksum` against the actual loaded
include before its commands run. The entrypoint additionally requires that the same `includes.devbase` declares
`flatten: true` and a canonical `taskfile` matching Task's `.TASKFILE` (literal or the documented `DEVBASE_TASKFILE`
default substitution); unrelated project includes remain allowed, ambiguous ones refuse before candidate execution.
The loader cannot establish trust inside already executing untrusted root code.
Keep `XDG_CACHE_HOME` outside the project. Its default is `~/.cache`. DevBase verifies every file under
`$XDG_CACHE_HOME/devbase/<commit>/<runtime_sha256>` before running cached code.
Unexpected files, links or modified bytes block execution. A valid runtime is reused without mutation. Same-key
publishers take a bounded lock (at most ten seconds); the kernel releases the lock when its process exits, and setup
does not infer a stale lock from its age or PID. A timeout is a refusal: wait for the other cooperating operation or
retry after checking whether it has finished.

For a damaged cache record, setup first makes a strict inventory and stages and verifies a complete replacement on the
same filesystem. Inventory/read/stat errors fail closed. A valid runtime must have exactly the expected ordinary files
and directory structure, private ownership and permissions, no unsupported entries, and no multiply-linked files.
Recovery accepts only subsets of the expected files and directories so missing known paths are repairable; extra
files/directories, symlinks, hard links, other entry types and unsafe cache/key paths are not. Unknown or unsafe
records stay at the original path, unchanged, for owner inspection. No cache cleanup or quarantine is performed
automatically.

Replacing an existing damaged record requires Linux `renameat2(RENAME_EXCHANGE)`. If the platform or filesystem does
not support atomic exchange, setup fails closed before changing the damaged record; it does not fall back to a
remove-then-rename sequence. A missing key can be published with one same-filesystem rename. Before launching the
cached engine, the remote Task wrapper independently checks the complete runtime content digest immediately before
execution; it does not take the publisher lock. Regression coverage runs that real wrapper while an exchange is
controlled and confirms that corrupted marker code is not launched. A process stopped before exchange leaves the
prior key in place; one stopped after exchange leaves the verified replacement at the key. Setup never exchanges the
damaged prior record back, including when post-exchange validation fails; the replacement stays at the key for
inspection/retry. A later setup retry can repair a known-only prior record or reuse the verified replacement.
Abandoned sibling staging data is not cleaned automatically. These guarantees are for cooperating local processes and
supported local filesystems, not arbitrary writers or network filesystems. See the
[CLI reference](../reference/cli.md#setup).

## Rehearse before changing project pins

Freeze local edits. Record HEAD, index entries, status, file modes and hashes privately.
Start with `git clone --no-local --no-hardlinks` at that exact commit in private storage.
Check that the Git directory, hooks and caches are independent. Create a second tree
with `git worktree add --detach` inside this test repository only.

For each tree, review `git diff --cached --binary HEAD` and `git diff --binary` locally.
Transfer only approved paths through private patches. Apply the first with `git apply --index`
and the second with `git apply` in the matching clone. Include deletions and renames.
Copy reviewed untracked additions from `git ls-files --others --exclude-standard -z`
as separate files with their modes. Exclude secrets, ignored data and external links.
Recreate dependencies privately. Compare both diffs and the file inventory again.
Stop on mismatches. Leave the original index, stash and hooks untouched.

Rehearse the following update and migration in the clone first. Require a second actual
`task dev:sync` to exit 0 with `No changes`. A dry run cannot establish completion.
Collect results from every regression owner, including [partial staging](../reference/stacks.md)
and CI binding. Keep the live manifest and CI pins frozen until all results agree and
owners authorize promotion. Stop on failure, interruption or a changed target.

## Migrate a pilot project

1. Save local edits. Replace both project-owned entrypoints using the [tutorial](../tutorials/getting-started.md).
   Preserve project tasks and jobs. Keep matching refs, `DEVBASE_TASKFILE`, `no_auto_install: true` and
   `task --offline dev:hook-check`. Review existing Git hooks and shared worktree settings before installation.

2. Run the following commands one at a time. Review the plan before applying it:

   ```bash
   task dev:sync -- --dry-run
   task dev:sync
   task dev:setup
   task --offline dev:hook-check
   task --offline dev:check
   task --offline full
   ```

3. Check that `.devbase/` contains only `config.toml`, `gates.toml` and `manifest.json`.
   Sync upgrades schema 1, 2 or 3 without runtime evidence. It retires the old engine, Taskfile, Lefthook file,
   license CLI and policy only if they are regular, owned files matching their recorded hashes.
   A conflict blocks migration even with `--resolve overwrite`. Save custom work separately and reconcile
   ownership, links and contents before retrying. Leave unrelated files intact.

4. Setup alone installs the Git preflight. If another hook or incompatible shared launcher blocks installation,
   coordinate with the worktree owners. Preserve their jobs and resolve the conflict before retrying setup.
   To roll back, restore the reviewed project revision with its matching setup. Never mix layouts.

## Migrate shared Git hooks

Check `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml` and `.devbase/manifest.json`
in every tree. Require identical bytes, regular files, no symbolic links in the path
and exactly one physical link per file (`st_nlink == 1`). An alias outside the project
also counts. Preserve conflicting files and coordinate with the owners.

To identify stock hooks without installing anything, render the reviewed Lefthook
`v2.3.3` source `internal/templates/hook.tmpl` with Go `text/template` in scratch space.
Use Linux x86-64, no executable suffix, no extra roots, the pinned mise executable path
and each configured hook name. Compare complete bytes and executable modes locally.
For the fixture, `_stock` normalizes the two identical binary paths and final hook name.
The expected SHA-256 is `98368b7a6b6962c6d95bc2c3c737f09864b55757727c4125a1ccadea769e9e44`.
Extra project roots add lookup commands. Treat those variants as unknown even at the
same version. Never run a candidate wrapper to identify it.

Before any shared setup, inspect `git worktree list --porcelain`, `git rev-parse --git-common-dir`
and `git rev-parse --git-path hooks`. Rehearse updates in an independent clone if any tree is
unprepared. A linked checkout shares hooks even when its branch or Task cache differs.

- `Unrecognized or unsafe Git hook`: preserve the file and mode. Approval cannot override this
  refusal. Ask the owner to review the full template against an independently generated copy
  in a disposable repository. A matching version, reported digest or command suffix is insufficient.
  Keep custom jobs under project ownership. Never remove a hook to make setup pass.
- `Incompatible shared worktree`: a required file differs or is missing, is linked on either side, or affected trees
  have different or unresolvable effective hooks directories or expected hook groups. Diagnostics name the tree,
  path, `core.hooksPath` origin/scope and reason. Each tree's effective hooks path must be the shared local hooks
  directory; explicit values resolving there are accepted, while arbitrary, relative or worktree paths that differ or
  fail to resolve are refused. Personal `lefthook-local.yml` that adds or removes a hook group or changes
  remote/extends metadata is refused; personal jobs inside an existing valid group are allowed. Coordinate changes
  with every owner or stay in independent clones.
- `Unexpected known DevBase Git hook wrapper` or `Unexpected known stock Lefthook Git hook wrapper`: an extra known
  wrapper exists for a hook no affected tree configures. Setup and hook-check refuse and name the path instead of
  succeeding silently. DevBase never deletes foreign files; preserve the file for owner review and remove or reconcile
  it explicitly. `Refusing linked Git hook for managed event` reports a symlink at a managed hook name without
  following it. Inspection is limited to managed events, bounded, and preserves foreign files and events such as a
  configured stock `post-commit` wrapper or unrelated backup.
- `Refusing LEFTHOOK_CONFIG override`: an external config override cannot establish shared compatibility; unset it and
  use the project configuration. `Lefthook cannot exclude mandatory DevBase pre-commit jobs` reports `exclude_tags`
  suppression of `devbase-guard`, `devbase-staged`, `devbase-runtime` or a selected nested staged job name;
  project-only exclusions remain allowed.
- `Refusing existing Lefthook checkout`: leave the shared cache intact for owner review.
  Resolving one conflict can reveal another. A successful rehearsal does not clear a live conflict.

After reviewed sync, check `git worktree list` and `git rev-parse --git-path hooks`. Stop other
Git operations. Align `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml` and the manifest in all
linked worktrees. Run this preview in each worktree to warm its Task cache and inspect each action:

```bash
DEVBASE_HOOK_MIGRATION=preview task dev:setup
```

Setup and preview refuse incompatible worktrees before shared launcher or wrapper writes and repeat the
compatibility check under the setup lock. Inventory anchors Git and Lefthook lookup to absolute paths from the
initiating tree, handles empty/relative `PATH` entries and never executes sibling tool directories. It reads Git
metadata and the offline merged Lefthook dump; it never runs another worktree's hooks, Taskfile or job commands and
disables network protocols. Duplicate actual Git directories or indexes among registered trees are refused by path
and existing device/inode identity, including before the first commit, while a verified staged snapshot (private
`_pre_commit` marker and index identity, not an ordinary copied `.git` tree) or alternate index still performs real
compatibility checks without changing the original index or wrappers. Unknown user hooks for unmanaged events are
preserved untouched. Preview runs normal setup through runtime and compatible launcher
preparation but leaves Git wrappers unchanged; it is not wholly read-only. Only the reviewed Lefthook 2.3.3 Linux
x86-64 template with matching binary paths and hook name qualifies. Resolve custom files, links, extra known
wrappers and old remote checkouts with their owners. Use independent clones for incompatible worktrees. Never run
the Lefthook installer over these hooks.

After all owners approve, stop all Git operations in every affected worktree and confirm with every owner that the
maintenance window is in effect. This confirmation is required only when approval replaces active stock wrappers;
preview and setup that only keeps or creates hooks do not require it. Run the first command once, then the second in
every worktree:

```bash
DEVBASE_HOOK_MIGRATION=approve DEVBASE_HOOK_MAINTENANCE=all-git-stopped task dev:setup
task --offline dev:hook-check
```

Before the first replacement Setup saves and verifies a separate copy of each old wrapper's bytes and mode under the
printed private backup directory in Git hooks. Keep that directory and all later backups until checks pass. On tested
Linux x86-64, replacement writes and verifies a complete wrapper in the same hooks directory and atomically replaces
only one active path. It requires that the executable hook and hooks directory are owned by the current user and not
writable by group or other users, a regular hook with one link, a hooks directory on verified local ext4-family or
tmpfs storage, the existing setup lock and the confirmed window. A typical `umask 022` creates accepted `0755`
modes; DevBase refuses broader modes without changing them. Only exact stock bytes containing the independently
verified path of the trusted pinned Lefthook 2.3.3 binary are migratable; DevBase never executes the path from the
candidate wrapper and preserves an unconfirmed or custom path with a refusal. Unknown, network, overlay or ambiguous
filesystems, unsupported platforms and unsafe links refuse before backup or replacement. A refusal or interruption
leaves each path with exact old or new bytes, but a multi-hook set is not atomic and may be mixed. DevBase does not
protect against arbitrary writers that ignore the lock and maintenance window and preserves foreign files that
appear concurrently. To roll back, stop Git operations, review the current wrappers, restore the saved files with
their modes and restore the matching project revision in every worktree. Preserve intervening edits separately.

The setup lock is a directory named `.git/devbase-setup.lock`. An interrupted process or any failure after backups or
replacements began, including an ordinary I/O error, leaves it in place and names the lock path with owner review
steps; repeat setup refuses while it exists. Preflight refusals before migration begins do not leave a new lock. Do
not remove it by PID or age. Let every owner verify that no hook installer or Git operation is active, inspect hook
paths and preserved backups, remove the empty lock explicitly, then repeat the approved setup. The repeat switches
remaining stock wrappers, keeps exact new wrappers and preserves existing backups; DevBase does not automatically
recover stale locks or a whole coordinated hook set.

## Update a migrated project

1. **Choose the DevBase ref in the remote includes.**

   - The default ref is `main`. Only `task dev:sync` updates the locked runtime.
   - For a moving ref, review the target commit and include bytes, update the root anchor `checksum`, then run
     `task dev:sync -- --dry-run --target-commit <full SHA>` and apply with the same
     `task dev:sync -- --target-commit <full SHA>`. Apply fetches exactly that commit, never re-resolves the moved
     ref; an empty commit with identical include bytes still requires the explicit target commit. A verified
     temporary `DEVBASE_TASKFILE`/`DEVBASE_SOURCE` pair and raw SHA URLs with checksum and matching Lefthook `ref`
     remain usable without a persistent checkout; raw SHA mode refuses a mismatched or missing Lefthook ref.
   - Without `--target-commit`, an existing manifest sync uses its locked manifest commit. Locked offline
     `dev:check` keeps working after upstream `main` advances while the reviewed include/checksum stays unchanged.
     Pinned CI `dev:sync --devbase <checkout>` is a separate exact-commit no-op mode and never writes project files.
   - Migration from an old cached loader requires reviewing the new include bytes, updating the anchor checksum and
     warming the Task cache before running setup/check/sync. Old loader bytes cannot enforce the new origin binding.
   - Release tags become the normal released form after a release.
   - A full commit SHA is optional.
   - Remote `task dev:sync` fetches the selected ref into a temporary directory or tool cache and passes
     `--devbase <checkout>` with `--remote`.
   - A tag or branch may resolve to a full commit at sync time. Only the resolved full 40-character lowercase commit
     SHA (64-character for SHA-256 repositories) is stored in `base_source.commit`. Moving refs are never stored.
   - Local self-hosted DevBase keeps `source = "."`.
   - `--devbase DIR` or `DEVBASE_SOURCE` is an optional override for CI, tests and DevBase development.

2. **Run `task dev:check`.**

   - Check the locked runtime offline with `task --offline dev:check`.
   - Modified or missing managed files, gate mapping errors and malformed or outdated manifests fail closed without
     writes.
   - For a pinned ref or explicit local checkout, `check` recomputes `base_fingerprint` from the supplied checkout. It
     reports `STALE_BASE recorded <fingerprint> current <fingerprint>` and outdated provenance fail-closed without
     writes. It never rewrites files.
   - Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are reported as outdated and
     require explicit sync.
   - Unknown or unsupported manifest schema versions fail closed naming the manifest path and version.
   - An offline manifest-only check without a base checkout is rejected.
   - Tool version differences are non-fatal warnings. A different diagnostic `base_revision` alone is not stale.

3. **Review the planned changes.** Run `task dev:sync -- --dry-run --target-commit <full SHA>` to review planned
   creates, updates and removals for a moving ref; without a target an existing manifest uses its locked commit.

4. **Run `task dev:sync -- --target-commit <full SHA>`** with the same reviewed target.

   - It obtains the selected base, materializes changes and records `schema_version = 3` in one reviewable manifest
     diff: `base_source` (`url = "https://github.com/kisev/devbase.git"` and the resolved full commit),
     `base_fingerprint` and diagnostic `base_revision`.
   - Use `task dev:sync -- --resolve overwrite` only for intentional resolution of local-edit conflicts.
   - In CI, pinned sync (`--devbase` without remote semantics) is permitted only as a clean no-op that prints
     `No changes`.
   - A mismatch fails closed and requires the explicit reviewed update flow (local sync or a dedicated update pull
     request), never auto-sync.
   - The optional `ci` profile's `devbase-setup` action checks out the exact public HTTPS `base_source.commit` with no
     token into a URL+commit keyed cache/temp directory and passes `--devbase <checkout>` to `dev:check`/`dev:sync`.
   - Managed `.github/workflows/devbase-*.yml` and `.github/actions/devbase-setup/action.yml` are never hand-edited.
     Project-owned `.github/workflows/ci.yml` is never written.
   - Remote setup tasks fetch an explicitly verified target commit (or restore the exact manifest commit), not a
     moving ref. The engine operates on a supplied checkout and does not fetch `base_source` itself. Hooks run offline
     against local config with tool-managed remote include caches.

5. **Verify and commit.**

   - Run each required project gate once on frozen inputs. Reserve `task dev:measure`
     for timing investigations. It repeats checks and cannot certify a gate.
   - Run the license policy check in `pre-push`/`full` with its offline Python `.venv`/Rust cargo cache prerequisites.
   - Commit the reviewed diff. Rollback is a normal `git revert`.

6. **Record governance updates.** If the update changes the gate mapping or introduces a deviation, update the
   project's OpenSpec change as described in [Governance](../explanation/governance.md).

7. **Run advisory verification when needed.** When the update touches OpenSpec artifacts or a change closeout, run the
   advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check. Fix CRITICAL findings and record
   the result. It does not replace `task full` or `openspec validate --all`.

   The copied guidance in `AGENTS.md` and your OpenSpec workflow is project-owned because sync does not manage
   `AGENTS.md`, docs or `openspec/config.yaml`. Enable the skill with `openspec config profile` and `openspec update` if
   it is missing.

Changed templates, scripts, hook snippets, component check contracts, license pack sources or canonical policy
(`packs/licenses/`) and tool metadata change the fingerprint and require this explicit sync. See
[Manifest reference](../reference/manifest.md) and [CLI reference](../reference/cli.md).
