# Choose a license policy

**Language:** English | [Русский](../../ru/how-to/choose-license-policy.md)

DevBase defaults new projects to MIT through the light `core.license` component. It enforces dependency licenses with
`core.license-policy`.

The license domain lives in the separate `packs/licenses/` pack, not in core logic. The pack contains:

- `license_policy.py`, a standalone standard-library CLI;
- `license-policy.toml`, the canonical table;
- `LICENSE.tmpl`, the MIT template.

Use this guide to choose the project license configuration, add reviewed policy overrides, and resolve license check
failures without editing the canonical policy table.

## Default project license

For a new project using the `core` preset, set the deterministic MIT holder and year in `.devbase/config.toml`:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []
```

`core.license` is light and artifact-only. The pack's `LICENSE.tmpl` uses generic core config placeholders
(`@@CONFIG:license.copyright_holder@@` and `@@CONFIG:license.copyright_year@@`) for the canonical MIT license text.

A `spdx` field is not required or validated. Core does not validate the `[license]` schema, holder emptiness or
single-line shape, or a four-digit year.

When `core.license` is effectively selected, the generic placeholder renderer fails `sync` and `check` before writes.
It names the missing or non-scalar config path when `license.copyright_holder` or `license.copyright_year` is missing
or not scalar. This fail-closed behavior does not write files.

The year is never inferred from the clock or git identity.

On the first sync, `core.license` materializes an MIT `LICENSE` with
`Copyright (c) 2026 Example Organization`. It records the file as a managed file in `.devbase/manifest.json`.

If an existing project already has its own `LICENSE`, sync reports `CONFLICT LICENSE` and leaves it untouched. Choose
one path:

- keep the existing license by excluding the component with `exclude_components = ["core.license"]`;
- review the diff and run `task dev:sync -- --resolve overwrite` to adopt the generated MIT file.

When `core.license` is excluded, the `copyright_holder` and `copyright_year` fields may be omitted.

A managed `LICENSE` edited locally conflicts like any other managed file. Changing holder or year in `[license]`
updates it on sync when the current file matches the manifest hash. See [Manage drift](manage-drift.md).

## Dependency policy defaults

`core.license-policy` runs the offline license pack check and fails closed. It runs only in `pre-push` and `full`, not
`fast`, and has no `pre-commit` hook. Commits and the inner loop therefore do not depend on installed dependency
metadata.

Default tiers:

- allows permissive and public-domain licenses such as `MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`,
  `0BSD`, `Zlib`, `Unlicense` and `CC0-1.0`;
- rejects strong-copyleft licenses (GPL/AGPL/SSPL and similar) as `deny-strong`;
- rejects weak copyleft (LGPL/MPL/EPL/EUPL/CDDL and similar) as `deny-weak`;
- rejects missing, malformed or unlisted licenses as `UNKNOWN`.

See the full tier table and SPDX AND/OR/WITH rules in
[License policy reference](../reference/license-policy.md).

### Offline prerequisites

Make sure the offline prerequisites are available before running the check in `pre-push`/`full`:

- Node `package-lock.json` inventory uses Trivy `0.77.0` offline. Node `package-lock.json` v2/v3 is the primary
  supported case.
- Python metadata comes from the project `.venv` dist-info. Run `uv sync` first when Python manifests exist. Missing
  metadata fails `pre-push`/`full` with an explicit `uv sync` prerequisite and does not affect commit or `fast`.
- Rust metadata comes from `cargo metadata --offline` or the local crate registry cache. Run `cargo fetch --locked`
  first when `Cargo.toml`/`Cargo.lock` exists. Missing metadata fails `pre-push`/`full` with an explicit
  `cargo fetch --locked` prerequisite and does not affect commit or `fast`.

### Prepare independent projects

Run `uv sync --locked` in each directory with its own `uv.lock`. For a shared workspace run
`uv sync --locked --all-packages` at the workspace root. Enable required extras and groups during setup.
For example, `uv.lock` may pin `httpx@0.29.0` while `scripts/uv.lock` pins `httpx@0.28.1`.
Keep `scripts/.venv` separate from `.venv`.

For a missing version, find its `[[package]]` entry in that owner's `uv.lock`. During setup, review the
origins and download every file in `wheels` for that entry to a local `wheelhouse` directory, or obtain
the files from a trusted mirror. From the lock directory, stage them by digest after `uv sync --locked`:

```bash
(
  set -e
  mkdir -p .venv/devbase-wheels
  for wheel in wheelhouse/*.whl; do
    digest=$(sha256sum < "$wheel")
    cp "$wheel" ".venv/devbase-wheels/${digest%% *}.whl"
  done
)
```

Keep both directories out of version control. The offline check verifies the files against the lock.
Repeat per owner after lock changes or environment recreation. A single platform wheel is insufficient
when the lock lists several for the missing version.

Alternatively, including for source-only versions or missing SHA-256 pins, prepare that same lock on the
target platform. Copy installed `*.dist-info` directories into the matching layout under the owner's
`.venv/<target>`, for example
`scripts/.venv/win32/Lib/site-packages`. Refresh these copies when the lock changes. Resolve conflicting
metadata by rebuilding from the same lock. Keep all versions in scope.

Run `cargo fetch --locked` per Cargo workspace and `pnpm install --frozen-lockfile` per pnpm project during
setup. Use the `lock` path in findings to locate the affected project. The check itself stays offline.

For pnpm v9, compare `scope=project` with all development, transitive and platform entries. Trivy includes
development dependencies automatically. Review `scope=package-manager` separately: Trivy 0.77.0 supplies no
licenses for this document. `UNKNOWN` blocks the default policy even with complete project coverage.

For missing terms, stage the original `.tgz` after installation in each directory containing a
`pnpm-lock.yaml`. Set `archive` to an existing local tarball. Copy only packages with a matching
SHA-512 integrity entry and one top-level directory containing a regular `package.json` directly.

```bash
mkdir -p node_modules/.devbase-archives
digest=$(sha512sum < "$archive")
cp "$archive" "node_modules/.devbase-archives/${digest%% *}.tgz"
```

Rerun the offline license check. Confirm `source=pnpm-archive`, the owner, scope and digest.
The check never downloads or extracts files. A missing Trivy project entry still fails inventory.

For `no locked wheels`, inspect every incoming marker and review the resolution with the lock owner. A missing
cache file instead requires the named wheel. Keep all versions in scope. Review ambiguous bundled notices and
check the path, owner and `RECORD` evidence of each `BUNDLED_FIXTURE`. Other installations still count.

### Bun and other tools

`bun.lock` and `bun.lockb` remain unsupported and fail closed with the unsupported-manifest error. They are not turned
into a false green.

Bun is optional and user-installed only. DevBase does not pin Bun. Bun carries a `NOASSERTION`/statically linked LGPL
license caveat outside the permissive allow-tier rule. Use Node LTS with npm and `package-lock.json` instead.

`rust.deny` (`cargo deny --offline check bans sources`) stays limited to bans/sources and never replaces
`core.license-policy`.

## Add a reviewed policy override

Keep overrides in `.devbase/config.toml`. The license pack reads `[license.policy]` from there and never edits the
canonical policy table. Record overrides as deviations in the project's OpenSpec change.

Project `deny` wins over allow and exceptions. Exceptions require a package identity, exact license (or `UNKNOWN`) and
a non-empty reason. The reserved `UNKNOWN` marker cannot be enabled through project `allow` or a `--policy` table
`allow`; it is rejected before scanning, so use a package-specific exception with a reason.

The pack validates `[license.policy]` overrides and exceptions with clear errors when the check runs in
`pre-push`/`full`. Core `sync` and `check` do not validate policy shape. Malformed entries are reported when the check
runs, not during sync. Invalid policy fails closed at check time:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = ["Unicode-DFS-2016"]
deny = ["CC0-1.0"]

[[license.policy.exceptions]]
package = "npm:example-package@1.2.3"
license = "GPL-3.0-only"
reason = "Approved legal exception for internal compatibility; review 2026-12-19"
```

- `Unicode-3.0` is already allowed. The example assumes a separate project review of `Unicode-DFS-2016`.
- `allow` accepts reviewed SPDX IDs or expressions while canonical deny and unknown rules remain in force. The
  reserved `UNKNOWN` marker, including whitespace-padded forms, is rejected before scanning in project and `--policy`
  table `allow`.
- `deny` adds stricter project denials. A project denial applies before allow and exceptions.
- `[[license.policy.exceptions]]` matches `package` (`ecosystem:name@version` or an explicitly written wildcard such as
  `pypi:legacy-*`) and exact `license` token (`GPL-3.0-only`, an SPDX expression, or `UNKNOWN`).
- Missing, blank or non-string `package`, `license` or `reason` is rejected by the pack's validation with clear errors
  when the check runs in `pre-push`/`full`, not during sync.
- Exceptions override canonical `deny-strong`, `deny-weak` and `unknown` for that package/license pair only. They cannot
  override a project `deny`.

Overrides are reviewable config changes. They do not weaken the check, remove it from `full`, or move it from
`pre-push`/`full` into `fast` or a commit hook.

If a component is not needed, exclude `core.license-policy` explicitly. That removes its runtime task, pack
requirement and gate requirement.

## Run and read the check

```bash
task --offline dev:check-core-license-policy
```

Task sets `DEVBASE_RUNTIME` for its subprocesses. The internal CLI supports these output formats:

```text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project . --format text
python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project . --format json
```

The command lives in the license pack, not in `scripts/devbase.py`. It writes no files and makes no network requests.

Text output is deterministic and sorted by package identity. It includes `ALLOWED`, `DENIED`, `UNKNOWN` or `EXCEPTION`
decisions, package identity, license expression, tier and reason. `--format json` emits `schema_version = 1`, `ok`,
`no_manifest` and a `findings` array.

Exit code `0` means one of:

- compliant dependencies;
- a clean no-manifest project (`OK no dependency manifests found`);
- dependency-free manifests (`OK no dependency packages found`).

Non-zero means one of:

- a violation or `UNKNOWN`;
- invalid config or policy;
- a scanner failure;
- a missing `uv sync`/`cargo fetch --locked` prerequisite;
- one of the fail-closed manifest cases below.

### Fail-closed manifest cases

Unsupported root manifests include:

- `bun.lock`, `bun.lockb`, `deno.lock`;
- `composer.json`, `composer.lock`;
- `Gemfile`, `Gemfile.lock`, `Package.resolved`;
- `mix.lock`;
- `go.work`;
- `package.json` without a supported JavaScript lockfile.

They exit `1`:

- text mode prints
  `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` per sorted file;
- JSON mode prints `error = "unsupported dependency manifests"`, `ok = false`, `no_manifest = false`,
  `unsupported_manifests = [...]`, `findings = []`.

`package.json` beside a supported JavaScript lockfile (`package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`,
`yarn.lock`) remains valid.

Recognized manifests that declare dependencies but yield an empty inventory exit `1`:

- text mode prints
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies` per manifest;
- JSON mode prints `error = "dependency inventory is empty"`, `ok = false`, `no_manifest = false`,
  `inventory_manifests = [...]`, `findings = []`.

Record every license override or intentional deviation in the project OpenSpec change with the base fingerprint,
reason and compensating verification, as described in [Governance](../explanation/governance.md).
