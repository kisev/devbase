# Update the base content

**Language:** English | [Русский](../../ru/how-to/update-base.md)

DevBase records a content-based `base_fingerprint` and a pinned `base_source` (`url` and exact full commit SHA) in
`.devbase/manifest.json` for the supplied DevBase checkout. A new git commit in DevBase alone never makes a project
stale; changed base content or an explicit base-source update does.

## Procedure

1. Update the supplied local DevBase checkout (normal pull/rebase in DevBase, or a checkout of the desired tag/commit).
   Tags and branches may be resolved to a full commit at sync time, but only the resolved full 40-character lowercase
   commit SHA (64-character for SHA-256 repositories) is stored in `base_source.commit`; moving refs are never stored.
   Local self-hosted DevBase keeps `source = "."` and resolves `base_source` from its local checkout.
2. Run `task dev:check`. It recomputes `base_fingerprint` from the supplied local/CI checkout and reports
   `STALE_BASE recorded <fingerprint> current <fingerprint>` and outdated provenance fail-closed without writes; it
   never rewrites files. Local explicit `task dev:sync` below is the reviewed update flow; pinned CI sync
   (`--devbase`) fails closed unless commit, fingerprint and tree/manifest form a clean no-op.
   Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are reported as outdated
   requiring explicit sync, and unknown or unsupported manifest schema versions fail closed naming the manifest path and
   version. An offline manifest-only check
   without the base checkout is rejected. Tool version differences are non-fatal warnings; a different diagnostic
   `base_revision` alone is not stale.
3. Run `task dev:sync -- --dry-run` to review the planned creates, updates and removals.
4. Run `task dev:sync`. It materializes the changes and records `schema_version = 3`, `base_source`
   (`url = "https://github.com/kisev/devbase.git"` and the resolved full commit), the new `base_fingerprint` and
   diagnostic `base_revision` in one reviewable manifest diff. Use `task dev:sync -- --resolve overwrite` only for intentional
   resolution of local-edit conflicts. In CI, sync is permitted only when the recomputed fingerprint matches the
   manifest; a mismatch fails closed and requires the explicit reviewed update flow (local sync or a dedicated update
   pull request), never auto-sync. The optional `ci` profile's `devbase-setup` action checks out the exact public HTTPS
   `base_source.commit` with no token into a URL+commit keyed cache/temp directory and passes `--devbase <checkout>` to
   `dev:check`/`dev:sync`; managed `.github/workflows/devbase-*.yml` and `.github/actions/devbase-setup/action.yml` are
   never hand-edited and project-owned `.github/workflows/ci.yml` is never written. The engine and hooks never fetch
   the base source or configuration over the network.
5. Re-run `task dev:measure` and the project gates (including the license policy check in `pre-push`/`full` with its
   offline Python `.venv`/Rust cargo cache prerequisites), then commit the reviewed diff. Rollback is a normal
   `git revert`.
6. If the update changes the gate mapping or introduces a deviation, update the project's OpenSpec change as described in
   [Governance](../explanation/governance.md).
7. When the update touches OpenSpec artifacts or a change closeout, run the advisory `openspec-verify-change`
   (`opsx verify`) implementation-vs-artifacts check, fix CRITICAL findings and record the result; it does not replace
   `task full` or `openspec validate --all`. The copied guidance in `AGENTS.md` and your OpenSpec workflow is
   project-owned because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`; enable the skill with
   `openspec config profile` and `openspec update` if it is missing.

Changed templates, scripts, hook snippets, component check contracts, license pack sources or canonical policy
(`packs/licenses/`) and tool metadata change the fingerprint and require this explicit sync. See
[Manifest reference](../reference/manifest.md) and [CLI reference](../reference/cli.md).
