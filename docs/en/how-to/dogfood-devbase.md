# Dogfood DevBase

**Language:** English | [Русский](../../ru/how-to/dogfood-devbase.md)

DevBase consumes its own component model through `.devbase/config.toml` and syncs itself from its local checkout.
Source templates and executable checks live only under `stacks/<profile>/` (`files/` templates, hook snippets and
`stacks/<profile>/checks.toml` with a `component` field) plus the separate license pack under `packs/licenses/`
(`license_policy.py`, `license-policy.toml`, `LICENSE.tmpl`). Active project config files in the repository root —
`.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`, `.mdformat.toml`, `ruff.toml`, `ty.toml`,
`LICENSE` and the `.devbase/` managed files including `.devbase/packs/licenses/` — are **materialized managed files**
recorded in `.devbase/manifest.json`, not template sources.

## DevBase's own selection

DevBase dogfoods component selection with the `core` and `ci` presets plus explicit docs and python components it
actually uses, and `exclude_components = []`. It omits shell components because the repository has no shell scripts:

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
source = "."
extensions = []

[license]
copyright_holder = "<copyright holder>"
copyright_year = "2026"

[license.policy]
allow = []
deny = []
```

The stack-expansion change adds the expanded Python/Rust components and optional TypeScript/Go stack profiles, while
the CI pack adds the optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github`. DevBase dogfoods the
explicit docs and python component set (`docs.*`, `python.ruff`, `python.ty`) and selects `profiles = ["core", "ci"]`;
it does not select `python.uv`, `python.pytest`, `rust.*`, `typescript.*`, `go.*` or shell components, and the explicit
docs/python component set is unchanged. Engine, check, pin and docs changes alter `base_fingerprint`, so the explicit
`task dev:sync` resync updates `.devbase/devbase.py`, `.devbase/manifest.json` and the selected managed outputs without
changing the selected component set. See [Stack profiles and preferred dependencies](../reference/stacks.md) and the
[CI reference](../reference/ci.md).

Because `core` always applies, the effective selection includes `core.license` and `core.license-policy`. Core has no
license-specific logic: it renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`, while the
`packs/licenses/` pack supplies `LICENSE.tmpl`, the standalone `license_policy.py` CLI and `license-policy.toml`.
`core.license` is light and artifact-only, using `[license] copyright_holder` and `copyright_year` with no `spdx` field
required or validated; it materializes the root `LICENSE`. The root `.devbase/gates.toml` maps
`"core.license-policy" = "dev:check-core-license-policy"` in `required`, `pre-push` and `full` only (not `fast`), and
that check runs `python3 .devbase/packs/licenses/license_policy.py licenses --project .` with no `pre-commit` hook. It
also maps the selected CI checks `"ci.actionlint" = "dev:check-ci-actionlint"` and
`"ci.zizmor" = "dev:check-ci-zizmor"` with both generated tasks in `required`, `fast`, `pre-push` and `full`. The
source tree uses this selection to materialize the active root configs, license, managed pack files, managed
`.github/workflows/devbase-*.yml` workflows and `.github/actions/devbase-setup/action.yml`; project-owned
`.github/workflows/ci.yml` is never created or managed. To check the self-hosted state:

```bash
task dev:sync -- --dry-run
task dev:check
task fast
python3 .devbase/packs/licenses/license_policy.py licenses --project .
```

`task dev:sync -- --dry-run` must be a no-op and `task dev:check` must pass when the managed files match the source
templates and selected components. Managed `devbase-*.yml` workflows and the `devbase-setup` action are never
hand-edited. Self-hosted DevBase uses `source = "."`; its manifest uses `schema_version = 3` and
records `base_source` (`url = "https://github.com/kisev/devbase.git"` and the full 40-character lowercase commit SHA
(64-character for SHA-256 repositories) resolved from the local checkout at sync time; tags resolve to full commits
and moving refs are never stored) alongside
`base_fingerprint` and diagnostic `base_revision`. `dev:check` recomputes `base_fingerprint` from the supplied local
checkout and reports `STALE_BASE`/outdated provenance fail-closed without writes; local explicit `dev:sync` is the
reviewed update flow, while pinned CI sync (`--devbase`) fails closed before writes unless commit, fingerprint and
tree/manifest form a clean no-op. An offline manifest-only check is rejected. The engine and hooks never fetch the
network. Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require
explicit local `task dev:sync` to upgrade; unknown or unsupported versions fail closed naming the manifest path and
version.

A commit that changes only `HEAD` does not report `STALE_BASE`; uncommitted local content is represented by the
fingerprint while `base_source.commit` remains the exact HEAD. Changed base content (including
`packs/licenses/license-policy.toml`) requires an explicit sync. The selected `ci.github` component materializes
`.github/actions/devbase-setup/action.yml`, which checks out the exact public HTTPS `base_source.commit` with no token
into a URL+commit keyed cache/temp directory, verifies the commit and passes `--devbase <checkout>` to
`dev:check`/`dev:sync`; pinned CI `sync` prints `No changes` or fails closed on mismatch/drift, and the explicit reviewed
update flow is required instead of auto-sync. The security workflow consumes the optional security profile's generated
secret/offline vulnerability tasks with an explicit Trivy cache boundary and never duplicates `core.license-policy`;
the docs-site workflow builds static Node LTS/npm Pages output without a Bun pin, VitePress core pin or server runtime.
Missing Python `.venv` (`uv sync`) or
Rust
cargo cache (`cargo fetch --locked`) metadata does not affect commit or `task fast`; it fails `pre-push`/`full` with an
explicit prerequisite and never reports a false green. The offline license check writes no files and exits `0` when
dependency licenses satisfy the policy or when no recognized/unsupported dependency manifests exist; it fails closed on
unsupported manifests (including `bun.lock` and `bun.lockb`) or declaring manifests with empty dependency inventory.
See [Components reference](../reference/components.md), [Configuration reference](../reference/config.md),
[License policy reference](../reference/license-policy.md) and
[Architecture](../explanation/architecture.md).
