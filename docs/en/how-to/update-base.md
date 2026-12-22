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

## Restore a clone

Run `task dev:setup` after cloning or if the Task include, external runtime or Lefthook launcher is missing.
Setup restores the exact manifest commit, even after `main` advances. It leaves tracked files untouched.
If the commit is unavailable or conflicts with an explicit SHA, stop and check the reviewed manifest and refs.
Do not substitute a newer checkout.

The project and Task include can execute code before `runtime_sha256` is checked. Review the include and its
checksum before accepting changes. Serialize Task 3.55.0 loads that share a cache.
Keep `XDG_CACHE_HOME` outside the project. Its default is `~/.cache`. DevBase verifies every file under
`$XDG_CACHE_HOME/devbase/<commit>/<runtime_sha256>` before running cached code.
Unexpected files, links or modified bytes block execution. Use setup to recover a damaged entry.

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

Before any shared setup, inspect `git worktree list --porcelain`, `git rev-parse --git-common-dir`
and `git rev-parse --git-path hooks`. Rehearse updates in an independent clone if any tree is
unprepared. A linked checkout shares hooks even when its branch or Task cache differs.

- `Unrecognized or unsafe Git hook`: preserve the file and mode. Approval cannot override this
  refusal. Ask the owner to review the full template against an independently generated copy
  in a disposable repository. A matching version, reported digest or command suffix is insufficient.
  Keep custom jobs under project ownership. Never remove a hook to make setup pass.
- `Incompatible shared worktree`: a required file differs, is missing or is linked on either side.
  Coordinate an update with every owner or stay in independent clones.
- `Refusing existing Lefthook checkout`: leave the shared cache intact for owner review.
  Resolving one conflict can reveal another. A successful rehearsal does not clear a live conflict.

After reviewed sync, check `git worktree list` and `git rev-parse --git-path hooks`. Stop other
Git operations. Align `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml` and the manifest in all
linked worktrees. Run this preview in each worktree to warm its Task cache and inspect each action:

```bash
DEVBASE_HOOK_MIGRATION=preview task dev:setup
```

Preview runs normal setup through runtime and native launcher preparation but leaves Git wrappers
unchanged. Only the reviewed Lefthook 2.3.3 Linux x86-64 template with matching binary paths and
hook name qualifies. Resolve custom files, links and old remote checkouts with their owners.
Use independent clones for incompatible worktrees. Never run the Lefthook installer over these hooks.

After all owners approve, run the first command once. Run the second in every worktree:

```bash
DEVBASE_HOOK_MIGRATION=approve task dev:setup
task --offline dev:hook-check
```

Setup prints the private backup directory under Git hooks. Keep it until checks pass. To roll back,
stop Git operations, review the current wrappers, restore the saved files with their modes and
restore the matching project revision in every worktree. Preserve intervening edits separately.

## Update a migrated project

1. **Choose the DevBase ref in the remote includes.**

   - The default ref is `main`. Only `task dev:sync` updates the locked runtime.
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

3. **Review the planned changes.** Run `task dev:sync -- --dry-run` to review planned creates, updates and removals.

4. **Run `task dev:sync`.**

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
   - Remote setup tasks acquire the selected ref explicitly. The engine operates on a supplied checkout and does not
     fetch `base_source` itself. Hooks run offline against local config with tool-managed remote include caches.

5. **Verify and commit.**

   - Re-run `task dev:measure` and the project gates.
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
