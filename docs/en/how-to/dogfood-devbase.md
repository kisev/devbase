# Dogfood DevBase

**Language:** English | [Русский](../../ru/how-to/dogfood-devbase.md)

DevBase consumes its own component model through `.devbase/config.toml` and syncs itself from its local checkout.
Consumers instead use the remote Taskfile include with `task dev:setup` and no local DevBase checkout.

Source templates and executable checks live only under:

- `stacks/<profile>/` (`files/` templates, hook snippets and `stacks/<profile>/checks.toml` with a `component` field);
- the separate license pack under `packs/licenses/` (`license_policy.py`, `LICENSE.tmpl`).

Active project config files in the repository root are **materialized managed files** recorded in
`.devbase/manifest.json`, not template sources. They include:

- `.editorconfig`, `.ryl.toml`, `tombi.toml`, `.markdownlint-cli2.jsonc`, `.mdformat.toml`, `ruff.toml`, `ty.toml` and
  `LICENSE`;
- `.devbase/manifest.json`, `config.toml`, `gates.toml`.

## Run the development tests

Activate mise and run these commands from the DevBase checkout. Repeat `uv sync --locked` after lockfile changes.
The development environment supplies imports for `ty` even when you only run `task fast`.

```bash
mise install
uv sync --locked
task test
```

DevBase runs `uv run --locked --offline pytest` with pytest-xdist by default. To debug a specific module
serially, run `uv run --locked --offline pytest -n 0 tests/test_toolchain.py`.
Each of `task pre-push` and `task full` runs the suite once. Commit hooks and `task fast` skip it.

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
```

The stack-expansion change adds the expanded Python/Rust components and optional TypeScript/Go stack profiles. The CI
pack adds the optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github`.

DevBase dogfoods the explicit docs and python component set (`docs.*`, `python.ruff`, `python.ty`) and selects
`profiles = ["core", "ci"]`. It does not select `python.uv`, `python.pytest`, `rust.*`, `typescript.*`, `go.*` or shell
components, and the explicit docs/python component set is unchanged.

Engine, check, pin and docs changes alter `base_fingerprint`. The explicit `task dev:sync` resync updates
`.devbase/manifest.json` and the selected managed outputs without changing the selected component
set. See [Stack profiles and preferred dependencies](../reference/stacks.md) and the [CI reference](../reference/ci.md).

## License components and CI checks

Because `core` always applies, the effective selection includes `core.license` and `core.license-policy`.

Core has no license-specific logic. It renders generic `@@CONFIG:<path>@@` placeholders from `.devbase/config.toml`.
The `packs/licenses/` pack supplies `LICENSE.tmpl` and the standalone `license_policy.py` adapter.

`core.license` is light and artifact-only. It uses `[license] copyright_holder` and `copyright_year` with no `spdx`
field required or validated, and materializes the root `LICENSE`.

The root `.devbase/gates.toml` maps `"core.license-policy" = "dev:check-core-license-policy"` in `required`, `pre-push`
and `full` only (not `fast`). That check runs
`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .` with no `pre-commit` hook.

It also maps the selected CI checks:

- `"ci.actionlint" = "dev:check-ci-actionlint"`;
- `"ci.zizmor" = "dev:check-ci-zizmor"`.

Both runtime tasks appear in `required`, `fast`, `pre-push` and `full`.

The source tree uses this selection to materialize:

- active root configs and `LICENSE`;
- managed pack files;
- managed `.github/workflows/devbase-*.yml` workflows;
- `.github/actions/devbase-setup/action.yml`.

Project-owned `.github/workflows/ci.yml` is never created or managed.

To check the self-hosted state:

```bash
task dev:sync -- --dry-run
task dev:check
task fast
task --offline dev:check-core-license-policy
```

`task dev:sync -- --dry-run` must be a no-op and `task dev:check` must pass when managed files match the source
templates and selected components. Managed `devbase-*.yml` workflows and the `devbase-setup` action are never
hand-edited.

## Self-hosted provenance

Self-hosted DevBase uses `source = "."`. Its manifest uses `schema_version = 3` with:

- `base_source`: `url = "https://github.com/kisev/devbase.git"` and the full 40-character lowercase commit SHA
  (64-character for SHA-256 repositories) resolved from the local checkout at sync time. Tags resolve to full commits
  and moving refs are never stored;
- `base_fingerprint`;
- diagnostic `base_revision`.

`dev:check` recomputes `base_fingerprint` from the supplied local checkout and reports `STALE_BASE` or outdated
provenance fail-closed without writes.

Explicit `dev:sync` is the reviewed update flow. Pinned CI sync (`--devbase` without remote semantics) fails closed
before writes unless commit, fingerprint and tree/manifest form a clean no-op. An offline manifest-only check is
rejected.

## Remote consumers

Remote consumers use:

- the remote Taskfile include
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`);
- project-owned `.pre-commit-config.yaml` for prek;
- `task dev:setup`.

Consumers need no local DevBase checkout.
`task dev:setup` initializes new projects and restores `base_source.commit` on existing clones.
It installs the offline Git hook. Only `task dev:sync` updates the locked runtime.
The engine uses verified local inputs and does not fetch `base_source` itself.
CI sets `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` before loading Task.

Legacy `schema_version = 1` and `schema_version = 2` manifests without `base_source` are outdated and require explicit
`task dev:sync` to upgrade. Unknown or unsupported versions fail closed naming the manifest path and version.

A commit that changes only `HEAD` does not report `STALE_BASE`. Uncommitted local content is represented by the
fingerprint while `base_source.commit` remains the exact HEAD. Changed base content, including
`packs/licenses/license_policy.py`, requires an explicit sync.

## CI and offline boundaries

The selected `ci.github` component materializes `.github/actions/devbase-setup/action.yml`. It checks out the exact
public HTTPS `base_source.commit` with no token into a URL+commit keyed cache/temp directory, verifies the commit and
passes `--devbase <checkout>` to `dev:check`/`dev:sync`.

Pinned CI `sync` prints `No changes` or fails closed on mismatch or drift. The explicit reviewed update flow is required
instead of auto-sync.

The security workflow consumes the optional security profile's generated secret and offline vulnerability tasks with an
explicit Trivy cache boundary. It never duplicates `core.license-policy`.

The docs-site workflow builds static Node LTS/npm Pages output without a Bun pin, VitePress core pin or server runtime.

The offline license audit reports incomplete inventories and unsupported inputs, including `bun.lock`
and `bun.lockb`. Neither missing metadata nor a conflict blocks tests, CI or release. Check the report for
coverage and provision tools separately. Legacy `[license.policy]` settings in existing files are ignored.
A broken runtime or missing required task still fails verification.

See [Components reference](../reference/components.md), [Configuration reference](../reference/config.md),
[License policy reference](../reference/license-policy.md) and [Architecture](../explanation/architecture.md).
