# Update the base content

**Language:** English | [Русский](../../ru/how-to/update-base.md)

DevBase records a content-based `base_fingerprint` and a `base_source` (`url` and exact full commit SHA) in
`.devbase/manifest.json` for the supplied DevBase base.

A new git commit in DevBase alone never makes a pinned project stale. Changed base content or an explicit base-source
update does.

Remote consumers adopt DevBase with:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- project-owned `.pre-commit-config.yaml` for prek;
- `task dev:setup`.

No local DevBase checkout, symlink or `source` path is required.
In CI set `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` to the verified checkout and its `remote/taskfile.yml`.
With `CI=true`, DevBase tasks and direct engine invocations require both as a matching local pair and fail before
source or runtime access and writes when the pair is missing, incomplete or mismatched; direct operations require
matching `--devbase`, reject `--remote` and refuse `setup`. Project tasks that do not invoke DevBase are unaffected.

## Restore a clone

After cloning or losing the Task include or runtime, review hook ownership as described below.
On a prepared checkout `task dev:setup` restores the exact manifest commit, even after `main` advances.
It leaves tracked files untouched.
Restore is not an update: use a verified local `DEVBASE_SOURCE`/`DEVBASE_TASKFILE` pair at the manifest commit,
or the old 0.2.0 loader/CLI with its existing restore contract; the new loader verifies the manifest commit and
matching include digest, does not pass new flags to the old CLI, and never applies a newer target. If the commit
is unavailable or the verified include bytes differ from the manifest, stop and check the manifest and refs.
Do not substitute a newer checkout. Transition an old project explicitly with a reviewed new `dev:sync --target-commit`
(coordinated root checksum and cache warm-up), then verify with locked `task --offline dev:check`.

Fresh adoption on a moving ref requires an explicit full target commit and reviewed include checksum:
`task dev:setup -- --target-commit <full SHA>`. The loader fetches exactly that commit; preview and apply never
resolve a moving ref again. A verified local pair or a raw SHA URL with checksum also works.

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

## Migrate from Lefthook to prek

1. **Identify active hooks before setup.** Review `git worktree list --porcelain`,
   `git config --show-origin --get-all core.hooksPath` and `git rev-parse --git-path hooks`.
   Check the effective directory and scripts with each owner, including linked worktrees and local overrides.
   Save the previous reviewed revision, pins, configuration, executable scripts and modes privately.
   Stop if ownership is unclear. Installing over a script can move it to a legacy path and chain both,
   running a check twice. DevBase provides no automatic removal, migration or repair.

2. **Prepare the project.** Follow the [tutorial](../tutorials/getting-started.md) to update the Task
   include, checksum and `DEVBASE_TASKFILE` override. Keep project tasks and gates. Replace the old bundle
   and check with `core.prek` and `"core.prek-validate" = "prek-validate"`. Pin `"aqua:j178/prek" = "0.6.2"`
   (MIT). Prepare the selected tools and keep the previous manager available for removal and rollback.
   Review the plan before applying the same target.

   ```bash
   task dev:sync -- --dry-run --target-commit <full SHA>
   task dev:sync -- --target-commit <full SHA>
   ```

   Sync upgrades old manifests and retires only unchanged, regular, manifest-owned legacy files.
   Resolve conflicts manually even with `--resolve overwrite`. Keep only `config.toml`, `gates.toml` and
   `manifest.json` under `.devbase/`.

3. **Reconcile jobs.** Sync creates a missing root `.pre-commit-config.yaml` from selected snippets.
   This pre-commit compatible file belongs to the project. Compare it with `templates/hooks/` at the
   reviewed revision on upgrades and selection changes. Preserve local jobs, translating globs into regex
   filters and groups into explicit `stages`. Remove calls to `dev:hook`, `dev:hook-check` and `dev:staged`.
   Staged Tombi runs native lint and format only. The optional `overrides.tombi_uv` schema check remains
   in `fast` and `full`.

4. **Switch managers.** For confirmed stock Lefthook only, review the affected events and run
   `lefthook uninstall` with the previous configuration still available. For legacy DevBase wrappers
   or custom scripts, have the owner retire only identified hooks explicitly. Leave unrelated hooks
   intact. Now retire the old `lefthook.yml`. Never force installation. On a prepared checkout with
   ownership resolved, run these steps.

   ```bash
   prek validate-config .pre-commit-config.yaml
   task dev:setup
   task --offline dev:check
   task --offline full
   ```

5. **Verify through Git.** In the disposable clone test a valid and invalid commit, partial staging and
   each configured event. Include a rejected message and a push of an empty commit to a local bare remote
   if enabled. Verify each expected check runs once, failures block Git and pending edits return.
   For rollback, uninstall only the newly installed events with `prek uninstall`, restore the saved
   revision, matching manifest, settings and pins together, then restore the previous native installation
   or the owner's saved scripts and modes. Repeat the event tests.

## Update a migrated project

1. **Choose the DevBase ref in the remote includes.**

   - The default ref is `main`. Only `task dev:sync` updates the locked runtime.
   - For a moving ref, review the target commit and include bytes, update the root anchor `checksum`, then run
     `task dev:sync -- --dry-run --target-commit <full SHA>` and apply with the same
     `task dev:sync -- --target-commit <full SHA>`. Apply fetches exactly that commit, never re-resolves the moved
     ref; an empty commit with identical include bytes still requires the explicit target commit. A verified
     temporary `DEVBASE_TASKFILE`/`DEVBASE_SOURCE` pair or raw SHA URL with checksum works without a
     persistent checkout. The URL commit must match the target commit.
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
     against local config. Compare the selected hook snippets with the project file on each update.

5. **Verify and commit.**

   - Run each required project gate once on frozen inputs. Reserve `task dev:measure`
     for timing investigations. It repeats checks and cannot certify a gate.
   - Review license warnings in `pre-push` and `full`. Check [project-owned blockers](choose-license-policy.md).
   - Commit only with approval. Revert tracked changes with `git revert` and restore hook installation separately.

6. **Record governance updates.** If the update changes the gate mapping or introduces a deviation, update the
   project's OpenSpec change as described in [Governance](../explanation/governance.md).

7. **Run advisory verification when needed.** When the update touches OpenSpec artifacts or a change closeout, run the
   advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check. Fix CRITICAL findings and record
   the result. It does not replace `task full` or `openspec validate --all`.

   The copied guidance in `AGENTS.md` and your OpenSpec workflow is project-owned because sync does not manage
   `AGENTS.md`, docs or `openspec/config.yaml`. Enable the skill with `openspec config profile` and `openspec update` if
   it is missing.

Changed templates, scripts, hook snippets, component check contracts, selected license pack inputs
(`packs/licenses/`) and tool metadata change the fingerprint and require this explicit sync. See
[Manifest reference](../reference/manifest.md) and [CLI reference](../reference/cli.md).
