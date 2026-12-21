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

## Procedure

1. **Choose the DevBase ref in the remote includes.**

   - The default ref is `main`, so consumers receive updates while DevBase is in development.
   - Release tags become the normal released form after a release.
   - A full commit SHA is optional.
   - Remote `task dev:sync` fetches the selected ref into a temporary directory or tool cache and passes
     `--devbase <checkout>` with `--remote`.
   - A tag or branch may resolve to a full commit at sync time. Only the resolved full 40-character lowercase commit
     SHA (64-character for SHA-256 repositories) is stored in `base_source.commit`. Moving refs are never stored.
   - Local self-hosted DevBase keeps `source = "."`.
   - `--devbase DIR` or `DEVBASE_SOURCE` is an optional override for CI, tests and DevBase development.

2. **Run `task dev:check`.**

   - Remote `check` obtains the selected base temporarily. A newer upstream `main` commit is expected and does not fail
     the check by itself.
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
