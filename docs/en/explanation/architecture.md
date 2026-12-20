# Architecture

**Language:** English | [Русский](../../ru/explanation/architecture.md)

DevBase is a thin, spec-driven shared development layer, not an orchestrator. It materializes managed files from a local
checkout and never fetches configuration at hook time, so commits and sync work offline.

## Components and presets

Components are the first-class attachable units; profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`,
`typescript`, `go`, `ci`, `security`) are additive presets over components. The profile/component catalog is centralized
in the foundation engine and the profile template/check files under `stacks/<profile>/`. `core` always applies.
Selecting a profile preset is equivalent to selecting all of its components; projects may add individual components with
`components` and exclude non-mandatory ones with `exclude_components`. Mandatory runtime components (`core.sync`,
`core.taskfile`) cannot be excluded. The `python` preset expands to `python.ruff`, `python.ty`, `python.uv` and
`python.pytest`; `rust` expands to `rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`; optional `typescript`
and `go` profiles contain four components each; optional `ci` expands to `ci.actionlint`, `ci.zizmor` and
`ci.github`; optional `security` expands to check-only `security.secrets` and `security.vulnerabilities`; legacy `node`
remains unchanged. Before writes, sync and check validate the effective selection and
reject destination collisions fail-closed with an error naming the destination and both components, for example
`node` plus `typescript` on `.oxlintrc.json`/`.oxfmtrc.json`. See [Components reference](../reference/components.md) and
[Stack profiles and preferred dependencies](../reference/stacks.md).

## Materialization and managed boundary

Source templates, hook snippets and executable checks live only under `stacks/<profile>/` and `templates/hooks/`. Active
project config files in the root (`.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`,
`.mdformat.toml`, `ruff.toml`, `ty.toml`, `.oxlintrc.json`, `.oxfmtrc.json`, `deny.toml`, `LICENSE`) and selected
`ci.github` managed workflows/action (`.github/workflows/devbase-{fast,pre-push,full,security,docs-site}.yml`,
`.github/actions/devbase-setup/action.yml`) are materialized managed files recorded in `.devbase/manifest.json`, not
template sources. DevBase owns only declared managed destinations;
root `taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`, `.devbase/gates.toml`, `mise.toml`, project source, tests,
docs and project-owned `.github/workflows/ci.yml` callers stay project-owned. `task dev:sync` writes managed files;
`task dev:check` reports drift without writing.

Core has no license-specific logic. It renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`
and materializes declared artifacts from external packs. The license domain lives in the separate `packs/licenses/`
pack: the standalone standard-library CLI `license_policy.py`, the canonical policy table `license-policy.toml` and
the `LICENSE.tmpl` template. Selected license components materialize the pack under `.devbase/packs/licenses/`.
`core.license` is a light artifact-only component using `[license] copyright_holder`/`copyright_year` (no `spdx` field
is required or validated); policy evaluation, tier tables and overrides belong to the pack. See
[License policy reference](../reference/license-policy.md).

## Default license and dependency policy

The `core` preset includes two non-mandatory license components. `core.license` renders the MIT `LICENSE` from the
license pack template through generic config placeholders and uses normal managed conflict protection; an existing
project can exclude it to keep its own license or explicitly resolve `CONFLICT LICENSE`. `core.license-policy` runs the
offline dependency license check through the standalone pack CLI
(`python3 .devbase/packs/licenses/license_policy.py licenses --project .`) against `packs/licenses/license-policy.toml`
(allow / deny-strong / deny-weak / unknown fail-closed). It runs only in `pre-push` and `full`, not `fast`, and provides
no `pre-commit` hook; commits and `fast` remain usable without Python/Rust dependency metadata. The pack reads
`[license.policy]` allow/deny/exceptions from `.devbase/config.toml`.

Inventory and metadata are offline: Trivy `0.77.0` supplies Node `package-lock.json` inventory, Python licenses come
from `.venv` dist-info (`uv sync` prerequisite), and Rust licenses come from `cargo metadata --offline` or the local
registry cache (`cargo fetch --locked` prerequisite). Missing metadata fails `pre-push`/`full` with an explicit
prerequisite and never reports a false green; `bun.lock`/`bun.lockb` remain unsupported fail-closed. The narrowed
standard-library evaluator plus Trivy inventory is preferred over Grant/Syft or ecosystem-specific scanners to avoid
toolchain sprawl and keep the tier/SPDX/override contract in one place; no new tool pin is added. Stack profiles follow
the same permissive/offline boundary: Node LTS `22.24.0` with npm is the pinned TypeScript default, Bun is
optional/unpinned (`NOASSERTION` plus statically linked LGPL components) and Bun lockfiles stay fail-closed; Rust
`cargo-deny` is scoped to offline bans/sources only and never replaces `core.license-policy`; Go `govulncheck` is
`full`-only with its vulnerability-database/network caveat; all pins have explicit backends and clean-install/baseline
evidence. See [Stack profiles and preferred dependencies](../reference/stacks.md) and
[License policy reference](../reference/license-policy.md).

## Optional security profile

The optional `security` profile is opt-in and additive over the check-only `security.secrets` and
`security.vulnerabilities` components; `core` alone never selects it and DevBase dogfooding keeps
`profiles = ["core", "ci"]` without security tasks. Both checks are `full`-only, generate
`dev:check-security-secrets` (`gitleaks dir . --redact --no-banner --exit-code 1`) and
`dev:check-security-vulnerabilities`
(`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`),
map under `[profile_checks]` in `full` and add no artifacts, hooks or duplicate secret hook; the existing staged
`secret-scan` hook in `core.lefthook` stays the only secret hook. The secret check keeps redaction mandatory and never
prints secret values. The vulnerability check needs a separately provisioned offline Trivy cache (`TRIVY_CACHE_DIR` with
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in an online setup step) and fails closed when the
database/cache is missing. Existing
`gitleaks = "8.30.1"` and `trivy = "0.77.0"` pins are reused with no new pin, and Trivy `0.77.0` stays the single
scanner pin while `packs/licenses/` and `core.license-policy` remain authoritative and unchanged; security commands never
scan licenses or invoke the license pack. CI workflow files and cache orchestration stay a `ci-pack` integration
boundary, stack-specific security checks belong to `stack-expansion`, and the security profile adds no CI workflow to
core. See [Security profile and checks](../reference/security.md).

## Provenance and base source

Manifest `schema_version = 3` records selected `components`, `base_source`, `base_fingerprint` and diagnostic
`base_revision`. `base_source` pins the canonical public HTTPS `url` (`https://github.com/kisev/devbase.git`, no
credentials or tokens) and the exact full 40-character lowercase `commit` SHA of the supplied checkout
(64-character for SHA-256 repositories): tags may be resolved to a full commit at sync time, but only the resolved
commit is stored and moving refs are never stored.
`base_fingerprint` is a deterministic content hash of selected base inputs: template and script sources, selected hook
snippets, selected `stacks/<profile>/checks.toml` contracts, selected license pack sources and policy table under
`packs/licenses/`, and `core/tools.toml`. `base_revision` is diagnostic git HEAD metadata only.

Before reporting a result, the engine resolves the supplied local base checkout (`source` or `--devbase DIR`),
validates the source commit and recomputes `base_fingerprint`. `dev:check` reports `STALE_BASE`/outdated provenance
fail-closed without writes; local explicit `dev:sync` is the reviewed update flow that writes updated managed
files/provenance; pinned CI sync (`--devbase`) fails closed before writes on fingerprint/commit mismatch or drift and
requires a clean no-op. An offline manifest-only check without the base checkout is rejected because it cannot detect
base drift or recompute the fingerprint. Legacy `schema_version = 1` and `schema_version = 2` manifests without
`base_source` are read as outdated requiring explicit local sync; unknown or unsupported versions fail closed naming the
manifest path and version. Local self-hosted DevBase uses `source = "."`; its local checkout supplies the exact stored
commit and fingerprint, uncommitted content is represented by the fingerprint while `base_source.commit` remains the
exact HEAD, and a commit that changes only `HEAD` with unchanged content does not produce `STALE_BASE`.

The engine and hooks never fetch `base_source` or configuration over the network. The optional `ci` profile's
`ci.github` component materializes `.github/actions/devbase-setup/action.yml`, which consumes the checkout contract:
with no token it validates the public HTTPS URL and full commit, checks out the exact commit into a cache/temp directory
keyed by URL and commit, verifies the commit, passes the directory via `--devbase <checkout>` to `dev:check`/`dev:sync`,
and fails closed on missing/legacy/malformed provenance or commit/fingerprint mismatch. Pinned CI `sync` is permitted
only as a consistent no-op that prints `No changes`; any mismatch or drift requires the explicit reviewed update flow
instead of auto-sync. Managed `.github/workflows/devbase-*.yml` and the setup action are never hand-edited and
project-owned `.github/workflows/ci.yml` is never written by sync. See [Manifest reference](../reference/manifest.md) and
[CI reference](../reference/ci.md).

## Gates and hooks

Every required check of a selected component is generated as `dev:check-<profile>-<id>` and mapped under
`[profile_checks]` to a task in `full`; this includes `dev:check-core-license-policy` for the selected
`core.license-policy` component. `fast`, `pre-push` and `full` partition checks without dropping required ones; `full`
is mandatory before merge. The license policy check belongs to `pre-push`/`full` only and is not a `fast` check; it has
no staged `pre-commit` hook. Selected `ci.actionlint`/`ci.zizmor` checks are mandatory in `fast`/`full`, map to
`dev:check-ci-actionlint`/`dev:check-ci-zizmor`, rely on required non-excludable tools and offline file-scoped hooks,
and `ghalint` is optional guidance only. The separate optional security profile's checks stay `full`-only with no hook,
and its `ci-pack` security workflow boundary consumes only its generated tasks with an explicit offline Trivy cache and
never duplicates `core.license-policy`; no security workflow is part of core or the profile. The docs-site
workflow builds static Node LTS/npm Pages output without a Bun pin, VitePress core pin or server runtime. Commit hooks
are deterministic and file-scoped; generative LLM/OCR review runs in a separate stage and never as a blocking
`pre-commit` or `pre-push` hook. See [Gates reference](../reference/gates.md).
