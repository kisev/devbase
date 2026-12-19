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

DevBase dogfoods component selection with the `core` preset plus explicit docs and python components it actually uses,
and `exclude_components = []`. It omits shell components because the repository has no shell scripts:

```toml
[devbase]
profiles = ["core"]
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

Because `core` always applies, the effective selection includes `core.license` and `core.license-policy`. Core has no
license-specific logic: it renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`, while the
`packs/licenses/` pack supplies `LICENSE.tmpl`, the standalone `license_policy.py` CLI and `license-policy.toml`.
`core.license` is light and artifact-only, using `[license] copyright_holder` and `copyright_year` with no `spdx` field
required or validated; it materializes the root `LICENSE`. The root `.devbase/gates.toml` maps
`"core.license-policy" = "dev:check-core-license-policy"` in `required`, `pre-push` and `full` only (not `fast`), and
that check runs `python3 .devbase/packs/licenses/license_policy.py licenses --project .` with no `pre-commit` hook. The
source tree uses this selection to materialize the active root configs, license and managed pack files. To check the
self-hosted state:

```bash
task dev:sync -- --dry-run
task dev:check
task fast
python3 .devbase/packs/licenses/license_policy.py licenses --project .
```

`task dev:sync -- --dry-run` must be a no-op and `task dev:check` must pass when the managed files match the source
templates and selected components. Self-hosted DevBase uses `source = "."`; its manifest uses `schema_version = 3` and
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
`packs/licenses/license-policy.toml`) requires an explicit sync. The CI setup contract consumed by the future optional CI
pack checks out the exact public HTTPS `base_source.commit` with no token into a cache/temp directory and passes
`--devbase <checkout>` to `dev:check`/`dev:sync`; CI `sync` is allowed only when the recomputed fingerprint matches,
otherwise the explicit reviewed update flow is required instead of auto-sync. Missing Python `.venv` (`uv sync`) or
Rust
cargo cache (`cargo fetch --locked`) metadata does not affect commit or `task fast`; it fails `pre-push`/`full` with an
explicit prerequisite and never reports a false green. The offline license check writes no files and exits `0` when
dependency licenses satisfy the policy or when no recognized/unsupported dependency manifests exist; it fails closed on
unsupported manifests (including `bun.lock` and `bun.lockb`) or declaring manifests with empty dependency inventory.
See [Components reference](../reference/components.md), [Configuration reference](../reference/config.md),
[License policy reference](../reference/license-policy.md) and
[Architecture](../explanation/architecture.md).
