# Configuration

**Language:** English | [Русский](../../ru/reference/config.md)

Project configuration lives in `.devbase/config.toml` and belongs to the project. DevBase never writes it.

Remote adoption requires no local DevBase checkout, symlink or `source` path. The remote Taskfile fetches the selected
ref temporarily.

`source` is optional and points at a local DevBase checkout when used. `--devbase DIR` or `DEVBASE_HOME` overrides it
on the command line, for example with an exact-commit CI checkout. `DEVBASE_SOURCE` is an optional remote-task override
for offline tests and DevBase development.

The engine does not fetch `base_source` or configuration itself. Hooks run offline, and remote includes use
tool-managed caches.

## Example

```toml
[devbase]
profiles = ["core", "ci"]
components = [
  "docs.ryl",
  "docs.tombi",
  "docs.markdownlint",
  "docs.mdformat",
  "python.ruff",
  "python.ty",
]
exclude_components = []
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []

[overrides]
exclude = []

[overrides.paths]
ruff = [".devbase"]
ty = []
```

## `[devbase]` keys

### `profiles`

Additive profile presets: `core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci` and `security`.
`core` always applies. An unknown profile fails `sync` and `check` before writing any file.

Profiles stay additive presets over components:

- `python` expands to `python.ruff`/`python.ty`/`python.uv`/`python.pytest`;
- `rust` expands to `rust.rustfmt`/`rust.clippy`/`rust.nextest`/`rust.deny`;
- `typescript` expands to its four components;
- `go` expands to its four components;
- optional `ci` expands to `ci.actionlint`/`ci.zizmor`/`ci.github`;
- optional `security` expands to check-only `security.secrets`/`security.vulnerabilities`;
- legacy `node` stays unchanged.

`security` is opt-in and never selected by `core` alone.

Selected CI components require `ci.actionlint`/`ci.zizmor` mappings and `actionlint`/`zizmor` pins. See the
[CI reference](ci.md).

Selected security components require `security.secrets`/`security.vulnerabilities` mappings in `full`. They add no
hooks or artifacts. They need an offline Trivy cache prerequisite and keep the unchanged `core.license-policy`
boundary. See [Security profile and checks](security.md).

### `components`

Individual component ids to attach. They may come from unselected profiles. Unknown ids fail before writing.

### `exclude_components`

Non-mandatory components to remove from the effective selection.

Unknown ids fail before writing. Mandatory runtime components (`core.sync`, `core.taskfile`) also fail before writing.

Non-mandatory core components can be excluded explicitly, including `core.license` and `core.license-policy`.

### `source`

Optional path to a local DevBase checkout, relative to the project or absolute. It is used for local overrides.
Remote adoption omits it and uses the remote Taskfile `dev:setup`/`dev:sync`/`dev:check` flow. That flow fetches the
selected ref temporarily with no local DevBase checkout, symlink or source path required.

- The default ref is `main`.
- Release tags become normal after a release.
- A full commit SHA is optional.
- `--devbase` or `DEVBASE_HOME` overrides the base.
- Local self-hosted DevBase uses `source = "."`.
- `DEVBASE_SOURCE` is an optional remote-task override for offline tests and DevBase development.

The manifest records the resolved checkout as `schema_version = 3` `base_source`:

- `url = "https://github.com/kisev/devbase.git"`;
- a full 40-character lowercase `commit` resolved at sync time, or a 64-character lowercase commit for SHA-256
  repositories;
- moving tag/branch refs are never stored.

The manifest also records content-based `base_fingerprint` and diagnostic `base_revision`.

Remote `--remote` checks treat a newer upstream `main` commit as normal. They still report modified or missing managed
files.

For a pinned ref or explicit local checkout, `dev:check` recomputes `base_fingerprint` from the supplied checkout. It
reports `STALE_BASE` or outdated provenance fail-closed without writes.

Explicit `dev:sync` is the reviewed update flow that writes updated managed files and provenance. Pinned CI sync
(`--devbase` without remote semantics) fails closed before writes on fingerprint or commit mismatch or on drift. It
requires a clean no-op.

An offline manifest-only check without the base checkout is rejected.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are reported as outdated and
require explicit sync. Unknown or unsupported versions fail closed naming the manifest path and version.

### `extensions`

Declared project extensions. They must not weaken required checks.

## Optional security profile

Select the optional `security` profile or individual security components explicitly. `core` alone never selects them:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

The security components materialize no artifacts or hooks. They generate only `dev:check-security-secrets` and
`dev:check-security-vulnerabilities` in `full`, not `fast`/`pre-push`.

They reuse existing `gitleaks = "8.30.1"` and `trivy = "0.77.0"` pins without adding pins. They require a pre-populated
offline Trivy cache (`TRIVY_CACHE_DIR`) and never replace or bypass `core.license-policy` or `packs/licenses/`.

Excluding `security.secrets` or `security.vulnerabilities` through `exclude_components` removes only that component's
task and gate requirement. See [Security profile and checks](security.md).

## `[license]` keys

The project-owned `[license]` table supplies deterministic holder and year values for the MIT `LICENSE` rendered by the
light artifact-only `core.license` component.

Core has no license-specific validation or `spdx` logic. It renders generic `@@CONFIG:<path>@@` placeholders from
`.devbase/config.toml`. The license pack template uses `@@CONFIG:license.copyright_holder@@` and
`@@CONFIG:license.copyright_year@@`.

`spdx` is not required and is not validated. The project license artifact is the MIT template from
`packs/licenses/LICENSE.tmpl`.

```toml
[license]
copyright_holder = "Example Organization"
copyright_year = "2026"

[license.policy]
allow = []
deny = []

[[license.policy.exceptions]]
package = "npm:example-package@1.2.3"
license = "GPL-3.0-only"
reason = "Approved legal exception for internal compatibility; review 2026-12-19"
```

- `copyright_holder` is a scalar value substituted through the generic `@@CONFIG:license.copyright_holder@@`
  placeholder when component `core.license` is effectively selected. Core does not validate non-empty or single-line
  shape. Keep the explicit value deterministic and single-line by convention.
- `copyright_year` is a scalar value substituted through `@@CONFIG:license.copyright_year@@` when component
  `core.license` is effectively selected. Core does not validate a four-digit year. The explicit value is deterministic
  and never inferred from the wall clock, git metadata or host identity.
- Core does not validate the `[license]` schema. A `spdx` field is not required and is not validated.
- The canonical `packs/licenses/LICENSE.tmpl` artifact is the MIT license. Projects with another license exclude
  `core.license` and keep their own file.
- When `core.license` is selected, a missing dotted path or non-scalar value fails generic placeholder rendering before
  any write. Examples include missing `license.copyright_holder` or `license.copyright_year`, or an array/table value.
  The failure names the config path and placeholder. It is fail-closed during `sync`/`check` without writing.
- When `core.license` is excluded, `LICENSE.tmpl` is not rendered and those fields may be omitted.
- The table round-trips deterministically through config loading and dumping, preserving defaults and arrays.

## `[license.policy]` keys

`[license.policy]` lives in `.devbase/config.toml` and is read by the separate license pack CLI
(`packs/licenses/license_policy.py`), not by core logic.

Core `sync`/`check` do not validate policy shape or interpret policy tiers. The standalone pack validates its own
overrides and exceptions with clear errors when the license check runs in `pre-push`/`full`, not during sync.

- `allow` is an array of non-empty SPDX IDs or expressions added to the canonical allow tier for this project. Canonical
  deny and unknown rules stay intact.
- `deny` is an array of non-empty SPDX IDs or expressions denied for this project. Project `deny` wins over allow and
  exceptions.
- `exceptions` is an array of tables (`[[license.policy.exceptions]]`) with required non-empty `package`, `license` and
  `reason` strings.
  - `package` is the inventory identity `ecosystem:name@version`. A wildcard matches only when explicitly written.
  - `license` is the exact SPDX ID/expression or `UNKNOWN`.
  - Missing, blank or non-string fields are rejected by the pack's validation with clear errors when the license check
    runs in `pre-push`/`full`, not during sync.
  - Exceptions override canonical `deny-strong`, `deny-weak` and `unknown` for that package/license pair. They never
    override a project `deny`.
  - Record overrides as deviations in the project's OpenSpec change.

See [License policy reference](license-policy.md) for tiers, SPDX AND/OR/WITH evaluation, offline metadata, the
`packs/licenses/` pack boundary and the `licenses` CLI.

## `[overrides]` keys

- `exclude` applies path exclusions alongside component file filters.
- `excluded_tools` opts out of optional tools only. Excluding a required tool fails validation.
- `paths.<tool>` sets per-tool path filters, for example `ruff` or `ty`. The component rule set is retained and
  required checks are not silently removed.

`mise.toml` remains project-owned. Pin tool versions there. DevBase compares pins with `core/tools.toml`, including
qualified keys such as `"aqua:owenlamont/ryl"` and `"npm:markdownlint-cli2"`. It reports drift as a non-fatal warning
without rewriting the file.

Unselected components produce no artifacts, generated tasks or hook jobs.

## Base source and CI checkout contract

Consumers add the remote Taskfile include
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`. They also add the remote
lefthook `remotes` entry with `git_url: https://github.com/kisev/devbase.git`, `ref: main` and
`configs: [remote/lefthook.yml]`. Then they run `task dev:setup`.

Remote `dev:setup`/`dev:sync`/`dev:check` fetch the selected ref into a temporary directory or tool cache. They pass
`--devbase <checkout>` with `--remote`. Remote adoption needs no local DevBase checkout, symlink or `source` path.

The engine operates only on the supplied base checkout (`source`, `--devbase DIR` or `DEVBASE_HOME`). It does not fetch
`base_source` or configuration itself. Hooks run offline against local config, and lefthook keeps its remote config
clone in git metadata rather than project-owned files.

For self-hosted DevBase with `source = "."`, the local checkout supplies both files and the exact commit recorded in
`base_source`. Uncommitted local content is represented by `base_fingerprint` while `base_source.commit` remains the
exact HEAD. Advancing `HEAD` with unchanged content does not make the project stale.

### CI setup action

The optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`. It consumes
this contract.

It validates the canonical public HTTPS `base_source.url` with no token or secret. It also validates the exact full
`base_source.commit`. It checks out that commit into a cache/temp directory keyed by URL and commit, verifies the
checked-out commit, and passes `--devbase <checkout>` to `dev:check` and `dev:sync`.

Missing, legacy or malformed provenance and commit/fingerprint mismatches fail closed before writes.

Pinned CI sync (`--devbase` without remote semantics) is permitted only as a clean no-op that prints `No changes`. Any
planned file or manifest change fails closed and requires the explicit reviewed update flow, local sync or a dedicated
update pull request, instead of auto-sync.

Tags may be resolved to full commits at sync time. Moving refs must not be stored. Project-owned
`.github/workflows/ci.yml` and its triggers are never written by sync. See [Manifest reference](manifest.md) and
[CI reference](ci.md).

## Generic config placeholders

Core templates may use generic `@@CONFIG:<path>@@` placeholders. They resolve dotted paths in `.devbase/config.toml`,
for example `@@CONFIG:license.copyright_holder@@`.

This keeps core free of license-specific logic. The license pack owns `LICENSE.tmpl` and its placeholders. Core only
performs generic config-path substitution.

## Errors

These fail before writing any file and name the offending item:

- unknown profiles or components;
- mandatory exclusions;
- required tool exclusions;
- destination collisions;
- missing or non-scalar config paths required by generic `@@CONFIG:<path>@@` placeholders;
- invalid gate mappings.

A missing placeholder path includes `license.copyright_holder` or `license.copyright_year` while `core.license` renders
`LICENSE.tmpl`.

Selecting effective components that materialize the same destination fails closed with a destination collision error.
The error names the destination and both components. Colliding examples:

- `node` with `typescript`;
- `node.oxlint` with `typescript.oxlint`;
- `node.oxfmt` with `typescript.oxfmt`.

The collision is on `.oxlintrc.json`/`.oxfmtrc.json`. DevBase never silently overwrites, merges or shares the
destination. Resolve it by selecting one profile or excluding the conflicting component with `exclude_components`.

Core does not validate the `[license]` schema or `[license.policy]`. A `copyright_year` is not four-digit validated,
and `spdx` is ignored. The standalone pack validates policy during the `pre-push`/`full` license check and fails closed
there with clear errors.

See [Components](components.md), [Stack profiles and preferred dependencies](stacks.md), [License policy](license-policy.md),
[Gates](gates.md) and [CLI](cli.md).
