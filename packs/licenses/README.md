# License pack

Optional standalone dependency-license pack materialized by the
`core.license-policy` component. It keeps license-specific logic out of the
DevBase core engine and out of the generated `devbase.py`.

## Evidence-based assessment

See the [MIT preparation workflow](../../docs/en/reference/license-policy.md#opt-in-mit-compatibility).
`licenses --prepare` reconstructs a candidate review from ordinary inputs without reading delivery files.
Review facts at the project boundary. Never approve a digest without checking authorship, tool execution,
complete targets, original notices and all delivery channels. The gate recomputes evidence offline.

For exceptional standalone runtime roots with no dependencies, `compliance/components.json` maps each
unscoped npm root name to `SOURCE` or `EXECUTABLE`. The recipient tree `dist/vendor/<name>/source/`
must reproduce the original installed package including terms. The narrow rules recognize the full
supported MIT form and the complete MPL 2.0 text with exhibits in LICENSE or COPYING files. Other
layouts need review. Verify independently that this is the complete preferred source.
For each executable, including a confirmed GPL combination, review the source and artifact pair
independently of the current build. `compliance/binaries.json` maps the component name to
`source_sha256` (SHA-256 of the sorted compact JSON source map, ASCII escapes, no trailing LF)
and `binary_sha256` (SHA-256 of the approved binary bytes). The review pin includes that mapping.
Never derive approval from the current build record alone. A changed pair requires a fresh review.
For an unchanged MPL-2.0 executable, provide `build/<name>` and the reviewed
build record `build/<name>.json` with `source` (relative file names to SHA-256) and `binary` (SHA-256).
Ship those binary bytes as `binary` alongside `source/` and `SOURCE` with the exact line
`Corresponding source and terms are in source/ at no additional charge.` plus LF. The record ties a
reviewed build to actual bytes. It cannot prove how an untrusted build was produced.

Only after independent confirmation of a single covered GPL-3.0-only combination or MPL-only source
with exclusive MIT recipient terms, use `GPL_COMBINATION_MIT_ONLY` or `MPL_SOURCE_MIT_ONLY` respectively.
The checker verifies the corresponding delivery and `TERMS` line
`This entire work is licensed solely under MIT.` plus LF before reporting conflict.
Other output forms require review. Never infer license coverage from package edges alone.

## Pack contract

The `core.license-policy` component copies these files as raw managed artifacts:

- `packs/licenses/license_policy.py` -> `.devbase/packs/licenses/license_policy.py`
- `packs/licenses/license-policy.toml` -> `.devbase/packs/licenses/license-policy.toml`

The canonical tier table is `packs/licenses/license-policy.toml` (schema
version 1). It defines `allow`, `deny_strong` and `deny_weak`; missing,
malformed or unlisted licenses fail closed as `UNKNOWN`. The pack script is
Python 3.12+ standard-library only, runs offline, and does not import the
DevBase core engine.

`packs/licenses/LICENSE.tmpl` is the fixed MIT license template for
`core.license`. It contains no SPDX validation: the core renderer resolves the
generic `@@CONFIG:license.copyright_year@@` and
`@@CONFIG:license.copyright_holder@@` placeholders from `.devbase/config.toml`
and fails before writing when a configured path is missing.

## CLI

Run the pack from a project root:

```sh
python3 .devbase/packs/licenses/license_policy.py licenses --project .
python3 .devbase/packs/licenses/license_policy.py licenses --project . --format json
python3 .devbase/packs/licenses/license_policy.py licenses --project . --policy PATH
```

`--policy` defaults to the `license-policy.toml` sibling of
`license_policy.py`. `--format` accepts `text` or `json`. Exit status is `0`
only when every package is allowed or explicitly excepted; denied, unknown or
unsupported cases return non-zero with deterministic output.

## Project configuration

The pack reads `.devbase/config.toml` `[license.policy]`:

```toml
[license.policy]
allow = []
deny = []
exceptions = []

[[license.policy.exceptions]]
package = "npm:example@1.2.3"
license = "GPL-3.0-only"
reason = "Reviewed exception"
```

Project `deny` wins over exceptions; project `allow` extends the canonical
allow tier. The reserved `UNKNOWN` marker, including whitespace-padded forms,
is rejected before scanning in project and custom `--policy` table `allow`
arrays; use a package-specific exception with a reason for unknown metadata.
The pack implements SPDX AND/OR/WITH expression evaluation,
package identity reconciliation (`ecosystem:name@version`) and exception
reason reporting.

`BlueOak-1.0.0` is allowed. Distribute copies or portions with the
[license text](https://blueoakcouncil.org/license/1.0.0.md) or a link to it.

Only [Unicode-3.0](https://spdx.org/licenses/Unicode-3.0.html) is allowed in its family. Include the copyright
and permission notice with every copy of the data files or software, or in the associated documentation.
Outside that notice, advertising or promotion using the holder's name requires prior written authorization.

## Prerequisites and fail-closed behavior

Optional `[license.inventory]` in `.devbase/config.toml` accepts only `required_locks`, a nonempty list of
unique canonical project-relative lock paths. Every listed lock must be discovered and the combined inventory
must contain packages. Additional locks remain in scope. See the [example](../../docs/en/reference/license-policy.md#required-lock-files).

- Node / other lockfiles: Trivy `0.77.0` produces an offline JSON license
  inventory; scanner absence, failure or invalid JSON fails closed.
- Each root or nested `uv.lock`, `Cargo.lock`, `package-lock.json` and `pnpm-lock.yaml` has a
  separate inventory. Findings include the relative `lock` path. Prepare
  each workspace at its lock root. For uv platform forks, supplement the
  primary `.venv` with installed metadata under `.venv/<target>` using
  the target's site-packages layout. Conflicting metadata fails closed.
  Alternatively, for each missing version, copy every wheel listed by
  that lock to `.venv/devbase-wheels/<sha256>.whl` using its lowercase
  digest. The pack verifies each hash, reads one root dist-info `METADATA`
  (up to 1 MiB) and requires matching identities and consistent licenses.
  It never downloads, extracts or executes wheels. Installed versions
  take precedence even when their license is unknown.
- npm: each lock must match its own Trivy target, including development
  and optional packages. Verify local workspace links before excluding
  their identities. An identical graph in another lock cannot supply evidence.
- pnpm v9: Trivy includes development dependencies. Project `packages`
  and `snapshots` must reconcile by name and version. Package-manager
  documents have separate findings with `UNKNOWN` licenses.
- Missing uv evidence includes available incoming and resolution markers.
  Even a contradictory edge leaves the locked version in scope. Review
  bundled license labels separately from the grant. Only a setuptools
  test egg at the exact test path with local RECORD digest, size and
  owner proof appears under `bundled_fixtures` in JSON.
- Python: metadata comes from project `.venv` `*.dist-info/METADATA`; missing
  metadata names `uv sync` as the prerequisite.
  Legacy PSFL, modified BSD and mixed BSD/Apache grants require matching
  classifiers and a complete reviewed license text in the same distribution.
  Verify installed files against RECORD or read the locked wheel directly.
  Multiple classifiers never establish an alternative grant on their own.
- Rust: metadata comes from `cargo metadata --offline` or the local cargo
  registry cache; missing metadata names `cargo fetch --locked`.
  Only Cargo metadata accepts the complete alternative pairs `MIT/Apache-2.0`, `Apache-2.0/MIT`,
  `Unlicense/MIT` and `BSD-3-Clause/MIT`, with optional spaces or tabs around `/`.
- Unsupported dependency manifests, including `bun.lock`, `bun.lockb` and
  `package.json` without a supported JavaScript lockfile, fail closed with
  deterministic text/JSON errors.
- Recognized manifests that declare dependencies but produce an empty
  inventory fail closed instead of reporting a clean result.

## Gate and hook placement

`core.license-policy` contributes `dev:check-core-license-policy` with command
`python3 .devbase/packs/licenses/license_policy.py licenses --project .` only
in the `pre-push` and `full` tiers. It is not part of `fast` and has no
`pre-commit` hook job; commit hooks stay deterministic, file-scoped and
offline.
