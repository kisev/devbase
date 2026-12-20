# Manage drift

**Language:** English | [Русский](../../ru/how-to/manage-drift.md)

DevBase owns only destinations recorded in `.devbase/manifest.json`. Drift is any difference between the project and the
selected component output: a modified or missing managed file, an invalid gate mapping or a stale base fingerprint.

## Detect drift

Run `task dev:check` or `python3 .devbase/devbase.py check --project .`. It exits non-zero when drift exists and never
modifies files:

- a missing or hand-edited managed file is named in the report and rejected by the next sync;
- gate mapping errors name the missing check or unmapped selected component check, including
  `core.license-policy` -> `dev:check-core-license-policy`;
- before reporting, `check` recomputes `base_fingerprint` from the supplied local/CI checkout and fails closed on
  mismatch with recorded and current fingerprints before any write or `OK`, never modifying files; an offline
  manifest-only check without the base checkout is rejected because it cannot detect base drift or recompute the
  fingerprint;
- `STALE_BASE recorded <recorded> current <current>` means the content fingerprint changed (including changes to the
  `packs/licenses/` pack inputs); follow [Update the base content](update-base.md);
- manifest provenance problems fail closed: `schema_version = 3` requires `base_source` with public HTTPS
  `url = "https://github.com/kisev/devbase.git"`, a full 40-character lowercase `commit` SHA (64-character for
  SHA-256 repositories) and diagnostic `base_revision` (tags are resolved at sync time; moving refs are never stored);
  legacy `schema_version = 1` and `schema_version = 2`
  manifests without `base_source` are outdated and require explicit `task dev:sync` to upgrade, while unknown or unsupported
  versions fail closed naming the manifest path and version;
- local self-hosted DevBase uses `source = "."` and resolves `base_source` from its local checkout; engine and hooks
  never fetch the base source or configuration over the network. The optional `ci` profile's `devbase-setup` composite
  action checks out the exact public HTTPS commit with no token into a cache/temp directory keyed by URL and commit and
  passes `--devbase <checkout>` to `dev:check`/`dev:sync`; pinned CI `sync` prints `No changes` or fails closed before
  writes on mismatch/drift, otherwise the explicit reviewed update flow is required instead of auto-sync. Managed
  `.github/workflows/devbase-*.yml` and `.github/actions/devbase-setup/action.yml` are never hand-edited, and
  project-owned `.github/workflows/ci.yml` is never written by sync;
- tool version drift against `core/tools.toml` is a non-fatal warning and does not rewrite `mise.toml`;
- missing or non-scalar `[license] copyright_holder`/`copyright_year` paths required by generic `@@CONFIG:<path>@@`
  placeholders while `core.license` renders `LICENSE.tmpl` fail `sync`/`check` before writes and name the config path
  and placeholder; core does not validate the `[license]` schema, non-empty/single-line holder text or a four-digit
  `copyright_year`, and `spdx` is ignored. `[license.policy]` validation is owned by `packs/licenses/license_policy.py`
  and fails with clear errors when the license check runs in `pre-push`/`full`, not during sync; core `sync`/`check`
  do not validate policy shape, and invalid policy remains fail-closed.

## License file migration and conflicts

An existing unmanaged `LICENSE` is never silently overwritten: `task dev:sync` reports `CONFLICT LICENSE` and leaves the
file unchanged. Choose one of these paths:

- keep the existing license with `exclude_components = ["core.license"]`; then `[license]` holder/year may be omitted
  and no license artifact or gate requirement for `core.license` is expected;
- review the rendered MIT text and explicitly resolve with `task dev:sync -- --resolve overwrite`.

A managed `LICENSE` follows normal drift rules: a local edit conflicts, while a change to `copyright_holder` or
`copyright_year` in `[license]` updates the file on sync when the current file still matches the recorded manifest hash.
The license pack reads `[license.policy]` overrides from `.devbase/config.toml`; they do not cause managed-file drift.
The license check (`dev:check-core-license-policy` /
`python3 .devbase/packs/licenses/license_policy.py licenses --project .`) runs only in `pre-push` and `full` (not `fast`,
with no `pre-commit` hook) and exits non-zero on denied or `UNKNOWN` dependencies, invalid policy config, unsupported
manifests (including `bun.lock` and `bun.lockb`), empty inventory for declaring manifests or missing
`uv sync`/`cargo fetch --locked` prerequisites and names the package or prerequisite; it writes no project files.
Missing dependency metadata does not affect commit or `fast`; it fails `pre-push`/`full` with an explicit prerequisite
and never reports a false green. See [License policy reference](../reference/license-policy.md).

## Local edits and resolution

If a managed file was edited locally, `task dev:sync` refuses to overwrite it and lists the conflicting path. Review the
change first. To explicitly restore the DevBase-rendered content, run:

```bash
task dev:sync -- --resolve overwrite
```

This replaces only the conflicting managed destination; project-owned files are never written. For a legitimate
project change, adjust the component selection or `.devbase/config.toml` overrides in DevBase-compatible way, then
re-sync and commit the reviewed diff. See [CLI reference](../reference/cli.md) and
[Manifest reference](../reference/manifest.md).
