# Choose a license policy

**Language:** English | [Русский](../../ru/how-to/choose-license-policy.md)

DevBase defaults new projects to MIT through the light `core.license` component and enforces dependency licenses with
`core.license-policy`. The license domain lives in the separate `packs/licenses/` pack (`license_policy.py` standalone
standard-library CLI, `license-policy.toml` canonical table, `LICENSE.tmpl`), not in core logic. Use this guide to
choose the project license configuration, add reviewed policy overrides, and resolve license check failures without
editing the canonical policy table.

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

`core.license` is light and artifact-only: the pack's `LICENSE.tmpl` uses generic core config placeholders
(`@@CONFIG:license.copyright_holder@@` and `@@CONFIG:license.copyright_year@@`) for the canonical MIT license text. No
`spdx` field is required or validated: core does not validate the `[license]` schema, holder emptiness/single-line shape
or a four-digit year. When `core.license` is effectively selected, the generic placeholder renderer fails `sync` and
`check` before writes and names the missing or non-scalar config path when `license.copyright_holder` or
`license.copyright_year` is missing or not scalar; this fail-closed behavior does not write files. The year is never
inferred from the clock or git identity. On the first sync, `core.license` materializes an MIT `LICENSE` with
`Copyright (c) 2026 Example Organization` and records it as a managed file in `.devbase/manifest.json`.

If an existing project already has its own `LICENSE`, sync reports `CONFLICT LICENSE` and leaves it untouched. Either
keep the existing license by excluding the component (`exclude_components = ["core.license"]`), or review the diff and
run `task dev:sync -- --resolve overwrite` to adopt the generated MIT file. When `core.license` is excluded, the
`copyright_holder` and `copyright_year` fields may be omitted. A managed `LICENSE` edited locally conflicts like any
other managed file; changing holder or year in `[license]` updates it on sync when the current file matches the
manifest hash. See [Manage drift](manage-drift.md).

## Dependency policy defaults

`core.license-policy` runs the offline license pack check and fails closed. It runs only in `pre-push` and `full` (not
`fast`) and has no `pre-commit` hook, so commits and the inner loop do not depend on installed dependency metadata. By
default it allows permissive/public-domain licenses such as `MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`,
`0BSD`, `Zlib`, `Unlicense` and `CC0-1.0`; rejects strong-copyleft licenses (GPL/AGPL/SSPL and similar) as
`deny-strong`; rejects weak copyleft (LGPL/MPL/EPL/EUPL/CDDL and similar) as `deny-weak`; and rejects missing,
malformed or unlisted licenses as `UNKNOWN`. See the full tier table and SPDX AND/OR/WITH rules in
[License policy reference](../reference/license-policy.md).

Make sure the offline prerequisites are available before running the check in `pre-push`/`full`:

- Node `package-lock.json` inventory uses Trivy `0.77.0` offline (Node `package-lock.json` v2/v3 is the primary
  supported case).
- Python metadata comes from the project `.venv` dist-info; run `uv sync` first when Python manifests exist. Missing
  metadata fails `pre-push`/`full` with an explicit `uv sync` prerequisite and does not affect commit or `fast`.
- Rust metadata comes from `cargo metadata --offline` or the local crate registry cache; run `cargo fetch --locked`
  first when `Cargo.toml`/`Cargo.lock` exists. Missing metadata fails `pre-push`/`full` with an explicit
  `cargo fetch --locked` prerequisite and does not affect commit or `fast`.

`bun.lock` and `bun.lockb` remain unsupported and fail closed with the unsupported-manifest error; they are not turned
into a false green. Bun is optional and user-installed only, is not pinned by DevBase, and carries a
`NOASSERTION`/statically linked LGPL license caveat outside the permissive allow-tier rule; use Node LTS with npm and
`package-lock.json` instead. `rust.deny` (`cargo deny --offline check bans sources`) stays limited to bans/sources and
never replaces `core.license-policy`.

## Add a reviewed policy override

Keep overrides in `.devbase/config.toml`; the license pack reads `[license.policy]` from there and never edits the
canonical policy table. Record overrides as deviations in the project's OpenSpec change. Project `deny` wins over allow
and exceptions; exceptions require a package identity, exact license (or `UNKNOWN`) and a non-empty reason. The pack
validates `[license.policy]` overrides and exceptions with clear errors when the check runs in `pre-push`/`full`; core
`sync` and `check` do not validate policy shape or fail on malformed entries during sync, and invalid policy fails
closed at check time:

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = ["Unicode-3.0", "Unicode-DFS-2016"]
deny = ["CC0-1.0"]

[[license.policy.exceptions]]
package = "npm:example-package@1.2.3"
license = "GPL-3.0-only"
reason = "Approved legal exception for internal compatibility; review 2026-12-19"
```

- `allow` accepts reviewed SPDX IDs or expressions while canonical deny and unknown rules remain in force.
- `deny` adds stricter project denials; a project denial applies before allow and exceptions.
- `[[license.policy.exceptions]]` matches `package` (`ecosystem:name@version` or an explicitly written wildcard such as
  `pypi:legacy-*`) and exact `license` token (`GPL-3.0-only`, an SPDX expression, or `UNKNOWN`). Missing, blank or
  non-string `package`, `license` or `reason` is rejected by the pack's validation with clear errors when the check runs
  in `pre-push`/`full`, not during sync.
- Exceptions override canonical `deny-strong`, `deny-weak` and `unknown` for that package/license pair only; they cannot
  override a project `deny`.

Overrides are reviewable config changes; they do not weaken the check, remove it from `full`, or move it from
`pre-push`/`full` into `fast` or a commit hook. If a component is not needed, exclude `core.license-policy` explicitly,
which removes its generated task, pack requirement and gate requirement.

## Run and read the check

```bash
task dev:check-core-license-policy
python3 .devbase/packs/licenses/license_policy.py licenses --project . --format text
python3 .devbase/packs/licenses/license_policy.py licenses --project . --format json
```

The command lives in the license pack, not in `.devbase/devbase.py`. It writes no files and makes no network requests.
Text output is deterministic and sorted by package identity with `ALLOWED`, `DENIED`, `UNKNOWN` or `EXCEPTION`
decisions, package identity, license expression, tier and reason. `--format json` emits `schema_version = 1`, `ok`,
`no_manifest` and a `findings` array. Exit code `0` means compliant, a clean no-manifest project
(`OK no dependency manifests found`), or dependency-free manifests (`OK no dependency packages found`); non-zero means a
violation/`UNKNOWN`, invalid config/policy, scanner failure or missing `uv sync`/`cargo fetch --locked` prerequisite, or
one of the fail-closed manifest cases:

- unsupported root manifests (`bun.lock`, `bun.lockb`, `deno.lock`, `composer.json`, `composer.lock`, `Gemfile`,
  `Gemfile.lock`, `Package.resolved`, `mix.lock`, `go.work`, or `package.json` without a supported JavaScript lockfile)
  exit `1` with `unsupported dependency manifest: <file>; license policy cannot verify this ecosystem yet` per sorted
  file, or JSON `error = "unsupported dependency manifests"`, `ok = false`, `no_manifest = false`,
  `unsupported_manifests = [...]`, `findings = []`. `package.json` beside a supported JavaScript lockfile
  (`package-lock.json`, `npm-shrinkwrap.json`, `pnpm-lock.yaml`, `yarn.lock`) remains valid;
- recognized manifests that declare dependencies but yield empty inventory exit `1` with
  `dependency inventory is empty for manifest: <file>; license policy cannot verify dependencies` per manifest, or JSON
  `error = "dependency inventory is empty"`, `ok = false`, `no_manifest = false`, `inventory_manifests = [...]`,
  `findings = []`.

Record every license override or intentional deviation in the project OpenSpec change with the base fingerprint,
reason and compensating verification, as described in [Governance](../explanation/governance.md).
