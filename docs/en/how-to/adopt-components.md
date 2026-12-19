# Adopt components

**Language:** English | [Русский](../../ru/how-to/adopt-components.md)

Components are the first-class attachable units. Profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`) are
presets that bundle their profile's components; `core` is always applied. Profiles and components are defined by the
centralized foundation catalog. Projects select presets with `profiles`, attach individual components with `components`,
and remove non-mandatory components with `exclude_components` in `.devbase/config.toml`.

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

The future optional CI pack (not shipped by core in this change) resolves the public HTTPS `base_source.url` with no
token, checks out the exact `base_source.commit` into a cache/temp directory keyed by URL and commit, verifies the
commit, and passes `--devbase <checkout>` to `dev:check` and `dev:sync`. CI `sync` is permitted only when the recomputed
fingerprint matches the manifest; a mismatch fails closed and requires the explicit reviewed update flow, not
auto-sync.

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
`python` gives `python.ruff` and `python.ty`; `rust` gives `rust.rustfmt` and `rust.clippy`; `node` gives only
`node.oxlint` and `node.oxfmt`, with `oxfmt` as the required formatter. Every required check of a selected component
must be mapped under `[profile_checks]` in `.devbase/gates.toml`, including
`"core.license-policy" = "dev:check-core-license-policy"` in `pre-push`/`full`; see
[Gates reference](../reference/gates.md) and [Components reference](../reference/components.md).
