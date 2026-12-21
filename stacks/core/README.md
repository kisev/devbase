# core profile

`core` is a profile preset over six components. Every project has the core preset; the mandatory runtime components
`core.sync` and `core.taskfile` cannot be excluded. `core.lefthook`, `core.editorconfig`, `core.license` and
`core.license-policy` are part of the preset but non-mandatory and can be removed with `exclude_components`.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `core.sync` (mandatory) | `.devbase/devbase.py` | `sync-check` | none |
| `core.taskfile` (mandatory) | `.devbase/taskfile.yml` | none | none |
| `core.lefthook` | `.devbase/lefthook.yml` | `lefthook-validate` | none (materializes the base template) |
| `core.editorconfig` | `.editorconfig` | none | none |
| `core.license` | `LICENSE` (rendered from `packs/licenses/LICENSE.tmpl`) | none (artifact-only) | none |
| `core.license-policy` | `.devbase/packs/licenses/license_policy.py`, `.devbase/packs/licenses/license-policy.toml` | `license-policy` | none |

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
| `sync-check` | `core.sync` | `devbase-script` | `python3 .devbase/devbase.py check --project .` | `fast`, `pre-push`, `full` |
| `lefthook-validate` | `core.lefthook` | `lefthook` | `lefthook validate` | `fast`, `full` |
| `license-policy` | `core.license-policy` | `trivy` | `python3 .devbase/packs/licenses/license_policy.py licenses --project .` | `pre-push`, `full` |

Each selected component's checks are rendered as tasks named `dev:check-<profile>-<id>`, for example
`dev:check-core-sync-check`, `dev:check-core-lefthook-validate` and `dev:check-core-license-policy`. Checks belonging to
unselected components are not rendered: excluding `core.lefthook` omits `dev:check-core-lefthook-validate`, and
excluding `core.license-policy` omits `dev:check-core-license-policy` and its gate requirement. The renderer appends the
tasks after the base tasks in `.devbase/taskfile.yml` at the `@@PROFILE_CHECK_TASKS@@` placeholder (blank line before,
column 0). Every required check maps to at least one tier and to `full`; projects map `<profile>.<id>` check keys to
generated tasks under `[profile_checks]` in `.devbase/gates.toml`, and those mapped tasks must appear in `full`. The
`full` tier remains the mandatory merge gate.

## Hook snippets

`core.lefthook` materializes `.devbase/lefthook.yml`, which always contains the base `secret-scan` and `whitespace`
jobs and expands `@@HOOK_JOBS@@` with the hook snippets of the selected components from
`templates/hooks/<component-id>.yml`. The base `secret-scan` job runs
`gitleaks protect --staged --redact --no-banner` and stays deterministic, staged-file-scoped, offline and redacted.
`core.license-policy` has no staged `pre-commit` hook; its check runs only in the `pre-push` and `full` task tiers.

## License pack

License scope is a separate optional pack under `packs/licenses/`: `license_policy.py` is a standalone Python 3.12+
standard-library CLI evaluator, `license-policy.toml` is the canonical tiered policy table, and `LICENSE.tmpl` is the
managed project license template. Policy file artifacts are delivered under `.devbase/packs/licenses/` (in particular
`.devbase/packs/licenses/license_policy.py` and `.devbase/packs/licenses/license-policy.toml`). The license check
command path is not `devbase.py`:

```bash
python3 .devbase/packs/licenses/license_policy.py licenses --project . [--devbase DIR] [--format text|json]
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

Before reporting `check` or `sync` results, the engine resolves the supplied base checkout (`source`, `--devbase DIR` or
`DEVBASE_HOME`), validates the source commit, recomputes `base_fingerprint` from the selected base inputs and compares
it with the manifest. A fingerprint mismatch fails closed with the recorded and current fingerprints before writing
files or reporting `OK`; `dev:check` writes nothing, and `dev:sync` does not write until the explicit update flow
resolves the change. Remote `--remote` checks treat a newer upstream `main` commit as normal while still reporting
modified or missing managed files fail-closed. An offline manifest-only check without the base checkout is rejected
because it cannot detect base drift or recompute the fingerprint.

Legacy `schema_version = 2` manifests without `base_source` are read as outdated for schema/base source and require an
explicit `task dev:sync` to upgrade; `dev:check` reports the outdated manifest and never silently rewrites it. Older or
unknown manifest schema versions fail closed with a clear error naming the manifest path and version.

Local self-hosted DevBase keeps `source = "."`; the local checkout supplies both files and the exact commit recorded in
`base_source`, while uncommitted local content is represented by `base_fingerprint` and `base_source.commit` remains the
exact HEAD. A commit that changes only `HEAD` with unchanged content does not produce `STALE_BASE`. The optional `ci`
profile's `devbase-setup` composite action consumes the CI setup contract: with no token it validates the public HTTPS URL
and full commit, checks out the exact `base_source.commit` (never a branch or moving tag) into a cache/temp directory
keyed by URL and commit, and passes `--devbase <checkout>` to `dev:check` and `dev:sync`. CI sync is permitted only when
the recomputed fingerprint matches the manifest; a mismatch fails closed and requires the explicit reviewed update flow
(local sync or a dedicated update pull request), never auto-sync. `core.sync` owns only the synced `.devbase/devbase.py`
engine artifact; CI workflow files belong to the optional `ci` profile.

## Knobs and defaults

- `.editorconfig` (component `core.editorconfig`): UTF-8, LF, final newline, trimmed trailing whitespace, 2-space
  indent for YAML/JSON/TOML/INI, Markdown trailing whitespace preserved, tabs for `Makefile`.
- `[*.sh]` shfmt keys: `indent_style = space`, `indent_size = 2`, `binary_next_line = true`,
  `switch_case_indent = true`, `space_redirects = true`, `keep_padding = false`.
- `.devbase/taskfile.yml` (component `core.taskfile`): base tasks `dev:sync`, `dev:check` and `dev:measure` use
  `dir: "{{.ROOT_DIR}}"`; each invokes
  `python3 .devbase/devbase.py <subcommand> --project "{{.ROOT_DIR}}" {{.CLI_ARGS}}`. The template ends with a blank
  line and `@@PROFILE_CHECK_TASKS@@` on its own line at column 0 so the renderer can append generated
  `dev:check-<profile>-<id>` tasks for the selected components only. The managed fragment itself has no includes and
  does not fetch anything; consumers include the remote GitHub Taskfile entrypoint from their project-owned root
  `taskfile.yml` with `flatten: true` and may also include this fragment locally.
- `.devbase/lefthook.yml` (component `core.lefthook`): runs `gitleaks protect --staged --redact --no-banner` (secret
  scan), then `git diff --cached --check` (whitespace), then the selected component hook snippets
  (`templates/hooks/<component-id>.yml`) in canonical profile/component order. Each snippet line is indented by four
  spaces under `pre-commit.jobs`. Unselected component snippets are omitted. Consumers use the remote `remote/lefthook.yml`
  config through root `lefthook.yml` `remotes`; its jobs check selected components and skip unselected tools.
- `LICENSE` (component `core.license`): renders the canonical MIT text from `packs/licenses/LICENSE.tmpl` with generic
  `@@CONFIG:<path>@@` placeholders resolved from `.devbase/config.toml` (`[license] copyright_holder` and
  `copyright_year`). No `spdx` field is required or validated by core, and missing license config does not trigger
  license-policy validation inside core sync/check; excluding `core.license` leaves any existing project license
  untouched.

## Review stage boundary

Generative LLM or OCR review is intentionally **not** a commit or push hook. It belongs to a separate review stage
(agent review, CI review job or manual review) so commits stay deterministic and work offline. Do not add generative
or network-fetching jobs to this fragment.
