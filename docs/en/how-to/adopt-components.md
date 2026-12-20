# Adopt components

**Language:** English | [Русский](../../ru/how-to/adopt-components.md)

Components are the first-class attachable units. Profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`,
`typescript`, `go`, `ci`, `security`) are additive presets that bundle their profile's components; `core` is always
applied.
Profiles and
components are defined by the centralized foundation catalog. Projects select presets with `profiles`, attach individual
components with `components`, and remove non-mandatory components with `exclude_components` in `.devbase/config.toml`.

## Attach a single component

Add a component without selecting its whole preset. This example selects the `core` preset and only `docs.ryl`:

```toml
[devbase]
profiles = ["core"]
components = ["docs.ryl"]
exclude_components = []
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

After `task dev:sync`, only core artifacts (including `LICENSE` from `core.license` and the generated
`dev:check-core-license-policy` task from `core.license-policy`, supplied by the `packs/licenses/` pack) plus
`.ryl.toml`, the generated `dev:check-docs-ryl-check` and `dev:check-docs-ryl-format` tasks and the `docs.ryl` hook
jobs are materialized. No other docs artifacts, tasks or hook jobs appear.

## Exclude a component from a preset

Remove a non-mandatory component from a selected preset:

```toml
[devbase]
profiles = ["core", "docs"]
components = []
exclude_components = ["docs.tombi"]
source = "../devbase"
extensions = []

[license]
copyright_holder = "Example Organization"
copyright_year = "2026"
```

Tombi artifacts, checks and hook jobs are omitted while the other docs components remain. Excluding a mandatory runtime
component (`core.sync`, `core.taskfile`) or an unknown component fails before writing any file.

## Expanded stack components and collisions

The `python` preset expands to `python.ruff`, `python.ty`, `python.uv` (`uv lock --check` plus a staged-file hook) and
`python.pytest` (`uv run pytest` in `pre-push`/`full`, no hook). The `rust` preset expands to `rust.rustfmt`,
`rust.clippy`, `rust.nextest` (`cargo nextest run`) and `rust.deny` (`cargo deny --offline check bans sources` with
`deny.toml` limited to `[bans]`/`[sources]`; `core.license-policy` remains authoritative). The optional `typescript`
profile provides `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and `typescript.vitest` on Node LTS
`22.24.0` with npm as the pinned default; prefer one Oxc stack plus `tsc --noEmit` and Vitest. Bun is optional,
user-installed and not pinned (`NOASSERTION`/LGPL caveat); `bun.lock`/`bun.lockb` fail closed in license policy. The
optional `go` profile provides `go.fmt`, `go.vet`, `go.staticcheck` and full-only `go.govulncheck`, preferring the Go
standard library and `flag` package and documenting the `govulncheck` database/network caveat. Each component is
individually selectable with `components` and removable with `exclude_components`.

The legacy `node` profile stays unchanged. Because `node.oxlint`/`node.oxfmt` and
`typescript.oxlint`/`typescript.oxfmt` both materialize `.oxlintrc.json`/`.oxfmtrc.json`, selecting colliding
components (including `node` plus `typescript`) fails closed before writes with an error naming destination and
components; resolve it by selecting one profile or excluding a conflicting component. See
[Stack profiles and preferred dependencies](../reference/stacks.md) for checks, tiers, hooks, pins, backends and
licenses.

The optional `ci` profile contains `ci.actionlint`, `ci.zizmor` and `ci.github`. Both `actionlint` and `zizmor` checks
are mandatory in `fast`/`full`, map under `[profile_checks]` as `ci.actionlint`/`ci.zizmor`, pin
`"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` (MIT aqua backends) and run
deterministic offline file-scoped hooks. `ci.github` materializes the managed `devbase-*.yml` workflows and
`devbase-setup` action; project-owned `.github/workflows/ci.yml` and its triggers remain yours, and managed outputs are
never hand-edited. `ghalint` is optional guidance only. See the [CI reference](../reference/ci.md).

## Optional security profile

The optional `security` profile adds the check-only `security.secrets` and `security.vulnerabilities` components. It is
opt-in and `core` alone never selects it; select the preset or individual components explicitly:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = []
```

After `task dev:sync`, only `dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`) and
`dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`)
are generated; both run in `full` only (not `fast`/`pre-push`), map under `[profile_checks]` as `security.secrets` and
`security.vulnerabilities` and must appear in `full`. They add no artifacts, hooks or duplicate secret hook (the existing
`core.lefthook` staged `secret-scan` hook remains the only secret hook). `security.vulnerabilities` requires a
pre-populated offline Trivy cache (`TRIVY_CACHE_DIR`; run
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in a separate online setup step) and fails closed when
the database/cache is missing. Exclude one component to remove only its own task and gate
requirement:

```toml
[devbase]
profiles = ["core", "security"]
components = []
exclude_components = ["security.secrets"]
```

Selected `core.license-policy` and `packs/licenses/` remain authoritative and unchanged; security checks never run
license scans (`--scanners license` is forbidden), invoke the license pack or add new tool pins. See the
[Security reference](../reference/security.md).

## Existing license and license policy components

The `core` preset includes two non-mandatory license components from the separate `packs/licenses/` pack: `core.license`
(light artifact-only MIT `LICENSE`, using `[license] copyright_holder` and `copyright_year` through generic
`@@CONFIG:<path>@@` placeholders; no `spdx` field is required or validated) and `core.license-policy` (offline
dependency license check and generated `dev:check-core-license-policy` task in `pre-push`/`full` only, with no
`pre-commit` hook). A project that already has its own `LICENSE` can keep it by excluding `core.license`; then
`[license]` holder/year may be omitted and sync does not report a `LICENSE` conflict:

```toml
[devbase]
profiles = ["core"]
components = []
exclude_components = ["core.license"]
source = "../devbase"
extensions = []
```

If `LICENSE` is unmanaged and `core.license` remains selected, sync reports `CONFLICT LICENSE` and never overwrites it
until you either keep the file via the exclusion above or explicitly run `task dev:sync -- --resolve overwrite` to adopt
MIT. Excluding `core.license-policy` removes its generated task, pack requirement and gate requirement; unlike `trivy`,
the component itself is excludable (Trivy is a required tool while the component is selected). The pack reads
`[license.policy] allow/deny` and `[[license.policy.exceptions]]` from `.devbase/config.toml`; those overrides are
documented in [Choose license policy](choose-license-policy.md) and
[License policy reference](../reference/license-policy.md).

## Base source and reproducibility

`source = "../devbase"` points at a supplied local DevBase checkout; `--devbase DIR` overrides it with another local
checkout (for example an exact-commit CI checkout). The engine and hooks never fetch the base source or configuration
over the network. After `task dev:sync`, `.devbase/manifest.json` uses `schema_version = 3` and records
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-char lowercase commit SHA>" }`
alongside `base_fingerprint` and diagnostic `base_revision`. A tag may be resolved to a full commit at sync time, but
only the resolved commit is stored; moving refs are never stored. SHA-256 repositories use the full 64-character
lowercase commit SHA. Local self-hosted DevBase keeps `source = "."` and
resolves `base_source` from its local checkout.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are reported as outdated and
require explicit local `task dev:sync` to upgrade; unknown or unsupported versions fail closed naming the manifest path
and version. `dev:check` recomputes `base_fingerprint` from the supplied checkout and reports `STALE_BASE`/outdated
provenance fail-closed without writes. Local explicit `dev:sync` is the reviewed update flow that writes updated managed
files/provenance; pinned CI sync (`--devbase`) fails closed before writes on mismatch or drift and requires a clean
no-op. An offline manifest-only check is rejected because it cannot detect base drift or recompute the fingerprint.

The optional `ci` profile's `ci.github` component materializes `.github/actions/devbase-setup/action.yml`, which
resolves the canonical public HTTPS `base_source.url` with no token, checks out the exact full `base_source.commit`
into a cache/temp directory keyed by URL and commit, verifies the commit, and passes `--devbase <checkout>` to
`dev:check` and `dev:sync`. Pinned CI `sync` prints exactly `No changes` or fails closed before writes on
commit/fingerprint mismatch or drift; a mismatch requires the explicit reviewed update flow, not auto-sync, and sync
never writes project-owned `.github/workflows/ci.yml`.

## OpenSpec verify workflow guidance

Adopted projects copy the advisory OpenSpec verify workflow into their own `AGENTS.md` and OpenSpec closeout: run
`openspec-verify-change` (`opsx verify`) before archiving, fix CRITICAL findings and record the result. It is
advisory, not a required gate or CI step; `task full` and `openspec validate --all` remain mandatory. If the skill is
missing, enable it with `openspec config profile` and `openspec update`. Sync does not manage `AGENTS.md`, docs or
`openspec/config.yaml`, so copy the copyable fragments from `templates/planning-rules/` and see
[Governance](../explanation/governance.md).

## Presets and validation

Selecting a profile preset is equivalent to selecting all of its components: `core` gives `core.sync`,
`core.taskfile`, `core.lefthook`, `core.editorconfig`, `core.license` and `core.license-policy`; `docs` gives
`docs.ryl`, `docs.tombi`, `docs.markdownlint` and `docs.mdformat`; `shell` gives `shell.shellcheck` and `shell.shfmt`;
`python` gives `python.ruff`, `python.ty`, `python.uv` and `python.pytest`; `rust` gives `rust.rustfmt`, `rust.clippy`,
`rust.nextest` and `rust.deny`; `node` gives only `node.oxlint` and `node.oxfmt`, with `oxfmt` as the required formatter;
`typescript` gives `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and `typescript.vitest`; `go` gives
`go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`; `ci` gives `ci.actionlint`, `ci.zizmor` and `ci.github`;
optional `security` gives check-only `security.secrets` and `security.vulnerabilities` (opt-in, `full`-only checks).
Every required check of a selected component must be mapped
under `[profile_checks]` in `.devbase/gates.toml`, including `"core.license-policy" = "dev:check-core-license-policy"`
in `pre-push`/`full` and every selected stack check in `full`; see [Gates reference](../reference/gates.md),
[Components reference](../reference/components.md),
[Stack profiles and preferred dependencies](../reference/stacks.md), the [Security reference](../reference/security.md)
and the [CI reference](../reference/ci.md).
