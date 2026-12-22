# core profile

`core` is a profile preset over six components. Every project has the core preset; the mandatory runtime components
`core.sync` and `core.taskfile` cannot be excluded. `core.lefthook`, `core.editorconfig`, `core.license` and
`core.license-policy` are part of the preset but non-mandatory and can be removed with `exclude_components`.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `core.sync` (mandatory) | none | `sync-check` | none |
| `core.taskfile` (mandatory) | none | none | none |
| `core.lefthook` | none | `lefthook-validate` | secret scan and whitespace |
| `core.editorconfig` | `.editorconfig` | none | none |
| `core.license` | `LICENSE` (rendered from `packs/licenses/LICENSE.tmpl`) | none (artifact-only) | none |
| `core.license-policy` | none | `license-policy` | none |

Individual components from other profiles can be added with `components = ["docs.ryl"]`; selected components can
be removed with `exclude_components = ["docs.tombi"]`. Existing projects can keep their own unmanaged license with
`exclude_components = ["core.license"]` instead of configuring `[license]`; otherwise an existing `LICENSE` is protected
by sync conflict handling (`CONFLICT LICENSE`, resolved only with explicit `sync --resolve overwrite`). Unknown
components and excluding a mandatory component fail sync and check before writing any file.

Profile and component metadata is centralized in the DevBase catalog. The executable check contract lives in
`stacks/core/checks.toml` (base input, not materialized). Each entry names its `component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `sync-check` | `core.sync` | `devbase-script` | `python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" check --project . --devbase "$DEVBASE_RUNTIME"` | `fast`, `pre-push`, `full` |
| `lefthook-validate` | `core.lefthook` | `lefthook` | `lefthook validate` | `fast`, `full` |
| `license-policy` | `core.license-policy` | `trivy` | `python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .` | `pre-push`, `full` |

The runtime resolves only selected checks as `dev:check-<profile>-<id>`. Unknown names fail.
Map every selected check under `[profile_checks]` in `.devbase/gates.toml` to a task in `full`.

## Hook snippets

`task --offline dev:staged` renders a private temporary configuration. Selecting `core.lefthook`
adds `secret-scan` and `whitespace`. Independent jobs use the selected snippets from
`templates/hooks/<component-id>.yml`. The base `secret-scan` job runs
`gitleaks protect --staged --redact --no-banner` and stays deterministic, staged-file-scoped, offline and redacted.
`core.license-policy` has no staged `pre-commit` hook; its check runs only in the `pre-push` and `full` task tiers.

## License pack

License scope is a separate optional pack under `packs/licenses/`: `license_policy.py` is a standalone Python 3.12+
standard-library CLI evaluator, `license-policy.toml` is the canonical tiered policy table, and `LICENSE.tmpl` is the
managed project license template. The selected policy and CLI stay together outside the project.

```bash
task --offline dev:check-core-license-policy
```

`core.license` is intentionally light and artifact-only. DevBase core has no license-specific logic: it renders
`packs/licenses/LICENSE.tmpl` using generic `@@CONFIG:<path>@@` placeholders resolved from the project-owned
`.devbase/config.toml`, with `[license] copyright_holder` and `copyright_year` supplying the copyright line for
`LICENSE`. There is no `spdx` field requirement or SPDX validation in core; the license text artifact itself is the
project license source of truth. Rendering is deterministic with no wall-clock or git identity defaults. When
`core.license` is excluded, `[license]` holder/year may be omitted and no `LICENSE` artifact is materialized; an existing
unmanaged `LICENSE` is never overwritten without explicit `sync --resolve overwrite`.

`core.license-policy` provides the offline dependency license check `dev:check-core-license-policy` only in
`pre-push` and `full` (never `fast` and with no `pre-commit` hook). The standalone evaluator owns the policy decisions
and is deliberately narrowed to standard-library parsing where reliable: Python `.venv` dist-info metadata, Rust
`cargo metadata --offline` and registry-cache metadata, and a Trivy-provided dependency inventory for Node
`package-lock.json`. Trivy is justified and pinned only as an offline inventory source for that lockfile format where a
small standard-library parser is not practical; it is not a policy authority and no additional scanners (Grant, Syft
or per-ecosystem scanners) are added. Trivy is pinned at `0.77.0` (`aqua:aquasecurity/trivy`, Apache-2.0). Python
`.venv` metadata (prerequisite `uv sync`) and Rust cargo metadata/cache (prerequisite `cargo fetch --locked`) are needed
only when the pre-push/full license check runs for those ecosystems; they are never commit-hook or fast-tier
prerequisites.

The canonical policy table `packs/licenses/license-policy.toml` (schema version 1) keeps `allow`, `deny_strong` and
`deny_weak` tiers, SPDX expression `AND`/`OR`/`WITH` handling, project overrides from `[license.policy] allow`,
`deny` and `exceptions` in `.devbase/config.toml`, and fail-closed `UNKNOWN` and GPL handling unchanged. Unsupported
root dependency manifests, including both `bun.lock` and `bun.lockb`, remain unsupported and fail closed with a clear
error rather than passing silently. Missing metadata or scanner errors also fail closed, and the evaluator makes no
network calls. The license pack sources, policy table and selected license sources are included in the manifest
`base_fingerprint`; any change requires an explicit `task dev:sync`.

## Base source and provenance

Consumers attach DevBase through remote GitHub includes: root `taskfile.yml` includes
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`, root `lefthook.yml` uses
`remotes` pointing at `https://github.com/kisev/devbase.git` (`ref: main`, `configs: [remote/lefthook.yml]`), and
`task dev:setup` fetches the selected ref temporarily and syncs. No local DevBase checkout, symlink or `source` path is
required; the default ref is `main`, release tags become normal after a release, and a full commit SHA is optional.

`task dev:sync` writes `.devbase/manifest.json` with `schema_version = 3` and a pinned `base_source` object alongside
the content-based `base_fingerprint` and diagnostic `base_revision`. For this project the canonical public source is
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40-char lowercase commit SHA>" }`:
`url` is public HTTPS with no credentials or tokens, and `commit` is the exact full 40-character lowercase commit SHA
(64-character for SHA-256 repositories) of the supplied checkout. Tags or branches may be resolved to a full commit at
sync time (for example `git rev-parse <tag>^{commit}`), but only the resolved commit is stored; moving refs are never
stored. The engine operates on the supplied checkout and does not fetch `base_source` itself; hooks run offline against
local config with lefthook's tool-managed remote config cache.

`task dev:setup` installs the offline Git preflight and restores the locked runtime on existing clones.
Before running cached code, verify `runtime_sha256` against the commit and selected input files.
An offline manifest-only check cannot detect base drift. Use `task dev:sync` to upgrade outdated manifests
and apply reviewed updates. See [migration and recovery](../../docs/en/how-to/update-base.md).

Local self-hosted DevBase keeps `source = "."`; the local checkout supplies both files and the exact commit recorded in
`base_source`, while uncommitted local content is represented by `base_fingerprint` and `base_source.commit` remains the
exact HEAD. A commit that changes only `HEAD` with unchanged content does not produce `STALE_BASE`. The optional `ci`
profile's `devbase-setup` composite action consumes the CI setup contract: with no token it validates the public HTTPS URL
and full commit, checks out the exact `base_source.commit` (never a branch or moving tag) into a cache/temp directory
keyed by URL and commit, and passes `--devbase <checkout>` to `dev:check` and `dev:sync`. CI sync is permitted only when
the recomputed fingerprint matches the manifest; a mismatch fails closed and requires the explicit reviewed update flow
(local sync or a dedicated update pull request), never auto-sync. CI exports `DEVBASE_SOURCE` and
`DEVBASE_TASKFILE` before loading Task.

## Knobs and defaults

- `.editorconfig` (component `core.editorconfig`): UTF-8, LF, final newline, trimmed trailing whitespace, 2-space
  indent for YAML/JSON/TOML/INI, Markdown trailing whitespace preserved, tabs for `Makefile`.
- `[*.sh]` shfmt keys: `indent_style = space`, `indent_size = 2`, `binary_next_line = true`,
  `switch_case_indent = true`, `space_redirects = true`, `keep_padding = false`.
- `core.taskfile`: the native include dispatches checks from the project root.
- `core.lefthook`: use `no_auto_install: true` and keep the `task --offline dev:hook-check` guard.
  The installed Git hook runs `task --offline dev:hook` before Lefthook, even on an empty index.
- `LICENSE` (component `core.license`): renders the canonical MIT text from `packs/licenses/LICENSE.tmpl` with generic
  `@@CONFIG:<path>@@` placeholders resolved from `.devbase/config.toml` (`[license] copyright_holder` and
  `copyright_year`). No `spdx` field is required or validated by core, and missing license config does not trigger
  license-policy validation inside core sync/check; excluding `core.license` leaves any existing project license
  untouched.

## Review stage boundary

Generative LLM or OCR review is intentionally **not** a commit or push hook. It belongs to a separate review stage
(agent review, CI review job or manual review) so commits stay deterministic and work offline. Do not add generative
or network-fetching jobs to this fragment.
