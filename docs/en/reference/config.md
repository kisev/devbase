# Configuration

**Language:** English | [Русский](../../ru/reference/config.md)

Project configuration lives in `.devbase/config.toml` and belongs to the project. DevBase never writes it. Paths in
`source` point at the local DevBase checkout; `--devbase DIR` overrides it on the command line, for example with an
exact-commit CI checkout. The engine and hooks never fetch the base source over the network.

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
source = "../devbase"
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

- `profiles` — additive profile presets (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`,
  `security`). `core` always applies. An unknown profile fails `sync` and `check` before writing any file. Profiles stay
  additive presets over components: `python` expands to `python.ruff`/`python.ty`/`python.uv`/`python.pytest`, `rust` to
  `rust.rustfmt`/`rust.clippy`/`rust.nextest`/`rust.deny`, `typescript` to its four components, `go` to its four
  components, optional `ci` to `ci.actionlint`/`ci.zizmor`/`ci.github` and optional `security` to the check-only
  `security.secrets`/`security.vulnerabilities` (opt-in, never selected by `core` alone); legacy `node` stays unchanged.
  Selected CI components require `ci.actionlint`/`ci.zizmor` mappings and `actionlint`/`zizmor` pins as documented in
  the [CI reference](ci.md). Selected security components require `security.secrets`/`security.vulnerabilities`
  mappings in `full` with no hooks or artifacts, an offline Trivy cache prerequisite and the unchanged
  `core.license-policy` boundary; see [Security profile and checks](security.md).
- `components` — individual component ids to attach; they may come from unselected profiles. Unknown ids fail before
  writing.
- `exclude_components` — non-mandatory components to remove from the effective selection. Unknown ids and mandatory
  runtime components (`core.sync`, `core.taskfile`) fail before writing. Non-mandatory core components including
  `core.license` and `core.license-policy` can be excluded explicitly.
- `source` — path to the local DevBase checkout (relative to the project or absolute); `--devbase` overrides it. Local
  self-hosted DevBase uses `source = "."`. The manifest records the resolved checkout as `schema_version = 3`
  `base_source` (`url = "https://github.com/kisev/devbase.git"` and a full 40-character lowercase
  `commit` resolved at sync time, or a 64-character lowercase commit for SHA-256 repositories; moving tag/branch refs
  are never stored), alongside the content-based
  `base_fingerprint` and diagnostic `base_revision`. `dev:check` recomputes `base_fingerprint` from the supplied local
  checkout and reports `STALE_BASE`/outdated provenance fail-closed without writes. Local explicit `dev:sync` is the
  reviewed update flow that writes updated managed files and provenance; pinned CI sync (`--devbase`) fails closed before
  writes on fingerprint/commit mismatch or drift and requires a clean no-op. An offline manifest-only check without the
  base checkout is rejected. Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are
  reported as outdated requiring explicit local sync, and unknown or unsupported versions fail closed naming the manifest
  path and version.
- `extensions` — declared project extensions; they must not weaken required checks.

## Optional security profile

Select the optional `security` profile or individual security components explicitly; `core` alone never selects them:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

The security components materialize no artifacts or hooks, generate only `dev:check-security-secrets` and
`dev:check-security-vulnerabilities` in `full` (not `fast`/`pre-push`), reuse the existing `gitleaks = "8.30.1"` and
`trivy = "0.77.0"` pins without adding pins, require a pre-populated offline Trivy cache (`TRIVY_CACHE_DIR`) and never
replace or bypass `core.license-policy` or `packs/licenses/`. Excluding `security.secrets` or
`security.vulnerabilities` through `exclude_components` removes only that component's task and gate requirement. See
[Security profile and checks](security.md).

## `[license]` keys

The project-owned `[license]` table supplies deterministic holder and year values for the MIT `LICENSE` rendered by the
light artifact-only `core.license` component. Core has no license-specific validation or `spdx` logic: it renders
generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml` (the license pack template uses
`@@CONFIG:license.copyright_holder@@` and `@@CONFIG:license.copyright_year@@`). `spdx` is not required and is not
validated; the project license artifact is the MIT template from `packs/licenses/LICENSE.tmpl`.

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

- `copyright_holder` — scalar value substituted through the generic `@@CONFIG:license.copyright_holder@@` placeholder
  when component `core.license` is effectively selected. Core does not validate non-empty or single-line shape; keep
  the explicit value deterministic and single-line by convention.
- `copyright_year` — scalar value substituted through `@@CONFIG:license.copyright_year@@` when component
  `core.license` is effectively selected. Core does not validate a four-digit year; the explicit value is deterministic
  and never inferred from the wall clock, git metadata or host identity.
- No `spdx` field is required or validated; core does not validate the `[license]` schema. The canonical
  `packs/licenses/LICENSE.tmpl` artifact is the MIT license; projects with another license exclude `core.license` and
  keep their own file.
- When `core.license` is selected, a missing dotted path or non-scalar value (for example missing
  `license.copyright_holder` or `license.copyright_year`, or an array/table value) fails generic placeholder rendering
  before any write and names the config path and placeholder; the failure is fail-closed during `sync`/`check` without
  writing. When `core.license` is excluded, `LICENSE.tmpl` is not rendered and those fields may be omitted.
- The table round-trips deterministically through config loading/dumping, preserving defaults and arrays.

## `[license.policy]` keys

`[license.policy]` lives in `.devbase/config.toml` and is read by the separate license pack CLI
(`packs/licenses/license_policy.py`), not by core logic. Core `sync`/`check` do not validate policy shape or interpret
policy tiers; the standalone pack validates its own overrides and exceptions with clear errors when the license check
runs in `pre-push`/`full`, not during sync.

- `allow` — array of non-empty SPDX IDs or expressions added to the canonical allow tier for this project while
  canonical deny and unknown rules stay intact.
- `deny` — array of non-empty SPDX IDs or expressions denied for this project; project `deny` wins over allow and
  exceptions.
- `exceptions` — array of tables (`[[license.policy.exceptions]]`) with required non-empty `package`, `license` and
  `reason` strings. `package` is the inventory identity `ecosystem:name@version` (a wildcard matches only when
  explicitly written); `license` is the exact SPDX ID/expression or `UNKNOWN`. Missing, blank or non-string fields are
  rejected by the pack's validation with clear errors when the license check runs in `pre-push`/`full`, not during
  sync. Exceptions override canonical `deny-strong`, `deny-weak` and `unknown` for that package/license pair but never
  a project `deny`. Record overrides as deviations in the project's OpenSpec change.

See [License policy reference](license-policy.md) for tiers, SPDX AND/OR/WITH evaluation, offline metadata, the
`packs/licenses/` pack boundary and the `licenses` CLI.

## `[overrides]` keys

- `exclude` — path exclusions applied alongside component file filters.
- `excluded_tools` — opt out of optional tools only; excluding a required tool fails validation.
- `paths.<tool>` — per-tool path filters (for example `ruff`, `ty`); the component rule set is retained and
  required checks are not silently removed.

`mise.toml` remains project-owned: pin tool versions there; DevBase compares pins with `core/tools.toml` (including
qualified keys such as `"aqua:owenlamont/ryl"` and `"npm:markdownlint-cli2"`) and reports drift as a non-fatal warning
without rewriting the file. Unselected components produce no artifacts, generated tasks or hook jobs.

## Base source and CI checkout contract

The engine operates only on the local base checkout supplied by `source` or `--devbase DIR`; it never fetches
`base_source` or configuration over the network, and hooks never fetch either. For self-hosted DevBase with
`source = "."`, the local checkout supplies both files and the exact commit recorded in `base_source`; uncommitted
local content is represented by `base_fingerprint` while `base_source.commit` remains the exact HEAD, and advancing
`HEAD` with unchanged content does not make the project stale.

The optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`, which
consumes this contract: it validates the canonical public HTTPS `base_source.url` with no token or secret and the exact
full `base_source.commit`, checks out that commit into a cache/temp directory keyed by URL and commit, verifies the
checked-out commit, and passes `--devbase <checkout>` to `dev:check` and `dev:sync`. Missing, legacy or malformed
provenance and commit/fingerprint mismatches fail closed before writes. Pinned CI sync (`--devbase`) is permitted only
as a clean no-op that prints `No changes`; any planned file or manifest change fails closed and requires the explicit
reviewed update flow (local sync or a dedicated update pull request) instead of auto-sync. Tags may be resolved to full
commits at sync time, but moving refs must not be stored. Project-owned `.github/workflows/ci.yml` and its triggers are
never written by sync. See [Manifest reference](manifest.md) and [CI reference](ci.md).

## Generic config placeholders

Core templates may use generic `@@CONFIG:<path>@@` placeholders that resolve dotted paths in `.devbase/config.toml`
(for example `@@CONFIG:license.copyright_holder@@`). This keeps core free of license-specific logic: the license pack
owns `LICENSE.tmpl` and its placeholders, while core only performs generic config-path substitution.

## Errors

Unknown profiles, unknown components, mandatory exclusions, required tool exclusions, destination collisions, missing or
non-scalar config paths required by generic `@@CONFIG:<path>@@` placeholders (for example missing
`license.copyright_holder` or `license.copyright_year` while `core.license` renders `LICENSE.tmpl`) and invalid gate
mappings fail before writing any file and name the offending item. Selecting effective components that materialize the
same destination fails closed with a destination collision error naming the destination and both components: selecting
`node` with `typescript`, `node.oxlint` with `typescript.oxlint`, or `node.oxfmt` with `typescript.oxfmt` collides on
`.oxlintrc.json`/`.oxfmtrc.json` and never silently overwrites, merges or shares the destination. Resolve it by selecting
one profile or excluding the conflicting component with `exclude_components`. Core does not validate the `[license]`
schema (a `copyright_year` is not four-digit validated and `spdx` is ignored) or `[license.policy]`; the standalone pack
validates policy during the `pre-push`/`full` license check and fails closed there with clear errors. See
[Components](components.md), [Stack profiles and preferred dependencies](stacks.md), [License policy](license-policy.md),
[Gates](gates.md) and [CLI](cli.md).
