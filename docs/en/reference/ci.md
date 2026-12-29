# CI profile and workflows

**Language:** English | [Русский](../../ru/reference/ci.md)

The optional `ci` profile adds GitHub Actions lint, offline workflow audit, managed reusable workflows and a pinned
base-source setup contract to the centralized component catalog. Selecting `ci` is equivalent to selecting
`ci.actionlint`, `ci.zizmor` and `ci.github`; each component is individually attachable and excludable, and unselected
components materialize no artifacts, runtime tasks or hook jobs. No declarative `stacks/ci/profile.toml` or component
fragment exists: the profile, components and artifact destinations live in `scripts/devbase.py`, `stacks/ci/checks.toml`,
`stacks/ci/files/` and `templates/hooks/ci.*.yml`.

## Test dependencies in Python projects

DevBase and new Python starters declare a `devbase-tests` dependency group in `pyproject.toml` and include it
in `dev`. CI runs `uv sync --locked` during setup before offline checks. Even an independent `fast` job needs
the test imports for `ty`. Only `pre-push` and `full` run pytest. A stale lock fails setup.
Projects without this group keep their existing setup.

## Components and mandatory checks

| Component | Artifacts and checks | Hook jobs |
| --- | --- | --- |
| `ci.actionlint` | `dev:check-ci-actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`, `fast`/`full`) | `actionlint` on staged `.github/workflows/*.{yml,yaml}` files |
| `ci.zizmor` | `dev:check-ci-zizmor` (`zizmor --offline --format plain --no-progress --color never .github/workflows`, `fast`/`full`) | `zizmor-workflows` on staged workflow YAML and `zizmor-actions` on staged `.github/actions/*/action.yml` |
| `ci.github` | managed workflows `.github/workflows/devbase-fast.yml`, `devbase-pre-push.yml`, `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` and composite action `.github/actions/devbase-setup/action.yml` | none |

Call `dev:check-ci-actionlint` and `dev:check-ci-zizmor` directly even without tiers.
With `core.gates` include selected linters in `full`. DevBase and starters also run them
in `fast`. Staged jobs use local prek filters. `ghalint` is guidance only.

## Pins, backends and licenses

`core/tools.toml` and `mise.toml` pin both CI tools with explicit mise aqua backends; both are MIT licensed and in the
permissive allow tier. No `bun`, VitePress or `ghalint` core pin exists.

| Canonical pin | Version | Backend | License | Binary |
| --- | --- | --- | --- | --- |
| `"aqua:rhysd/actionlint"` | `1.7.12` | aqua (mise) | MIT | `actionlint` |
| `"aqua:zizmorcore/zizmor"` | `1.33.1` | aqua (mise) | MIT | `zizmor` |

`[profile_tools]` maps `ci = ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]`. Consuming projects mirror the exact
keys and versions in their project-owned `mise.toml`; clean installation and binary starts are recorded in the baseline
evidence alongside the offline CI fixtures.

## Native GitHub.com workflows

All five workflows support `main`, `major.minor.patch`, `major.minor` or full SHA. To keep linters
without local copies use `DEVBASE_EXCLUDE_COMPONENTS: [ci.github]`. A caller can use
`kisev/devbase/.github/workflows/devbase-full.yml@main`. For external `uses:`, zizmor 1.33.1
requires a full SHA and still reports 64-character SHAs as `unpinned-uses`. Keep the complete pin
and finding visible.

Only DevBase publishes with `DEVBASE_PUBLISH_CI: 'true'`. Published workflows check out the caller
and resolve `$/.github/actions/devbase-setup` at the workflow commit. DevBase's actionlint config
excepts only the specific missing-ref diagnostic for this path.

## Project workflow copies

`ci.github` supplies `.github/actions/devbase-setup/action.yml` and the following reusable
workflows under `.github/workflows/`. Excluding the component stops delivery and preserves
existing copies. Project owners maintain `.github/workflows/ci.yml`.

- `devbase-fast.yml`
- `devbase-pre-push.yml`
- `devbase-full.yml`
- `devbase-security.yml`
- `devbase-docs-site.yml`

These workflows use only `workflow_call`. Keep least privilege, timeouts, concurrency groups,
`persist-credentials: false` and third-party actions pinned by full SHA. Local copies use
`./.github/actions/devbase-setup`. Tier workflows require matching native tasks. The full workflow
runs `task --offline full`, checks project settings and uploads tier measurements.

## Verified checkout and read-only CI

The composite `devbase-setup` action installs mise, reads the [root Taskfile](config.md)
without loading project includes and requires `DEVBASE_REPO` to equal
`https://github.com/kisev/devbase.git`. It checks the full `DEVBASE_COMMIT`, native include
checksum and `DEVBASE_TASKFILE_SHA256` together. It fetches exactly that commit without credentials
into a temporary directory keyed by repository and commit. The checkout uses SHA-1 or SHA-256
according to the pin. A wrong HEAD, changed engine, unexpected file or mismatched include stops setup.
DevBase itself uses its clean checkout at `GITHUB_SHA` and the local include.

Before project Task loads, CI exports `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` pointing to the verified
checkout and its `remote/taskfile.yml`. Both are required. The action runs `check` and, by default,
pinned `sync`. Success prints `No changes`. CI never refreshes project settings, installs hooks or
runs `dev:setup`. Preserve `prepare-tests` for projects using locked Python tools.

## Security workflow

`devbase-security.yml` needs both `security.secrets` and `security.vulnerabilities`. It restores the
Trivy cache, provisions the database separately and runs both [security checks](security.md) offline.
The full workflow also provisions `TRIVY_CACHE_DIR` when selected. A security failure blocks its job.
The independent `core.license-policy` report remains advisory.

## Docs-site workflow boundary

`devbase-docs-site.yml` builds and deploys a static site using Node LTS `26.15.1` and npm with the root
`package.json`/`package-lock.json`: `npm ci --no-audit --no-fund`, `npm run docs:build` with
`VITEPRESS_BASE: ${{ steps.pages.outputs.base_path }}`, upload of `docs/.vitepress/dist` and GitHub Pages deployment.
The build job uses `contents: read` and `pages: read`; the deploy job uses `pages: write` and `id-token: write` in the
`github-pages` environment and exposes the `page_url` output. Pages actions are SHA-pinned, concurrency is
non-cancelling and build/deploy timeouts are declared.

Missing package files, script or static output fail the workflow closed. The workflow contains no server runtime, no
Bun dependency or pin and no VitePress core pin: the VitePress template and dependency pin are owned by the separate
docs-site change, and project-owned trigger callers such as `.github/workflows/docs.yml` are never managed or written by
sync.

## Release and tag policy

- Publish immutable full `major.minor.patch` tags only after a green `full` gate run on the exact commit.
- Move the `major.minor` tag on each patch release. `main` is the latest development state. Release tags have no `v`
  prefix.
- Resolve any chosen ref to a full commit and pin the reviewed Taskfile checksum.
- Consumers may pin DevBase reusable workflows and the composite action by full commit SHA. Consumer SHA pinning
  remains supported and must not weaken required CI gates.
- Releases follow a manual checklist by default. No automatic tag, release or publishing workflow is shipped unless an
  explicit later change approves it. Managed workflows contain no release/tag trigger or tag/publish command.

See [Configure CI](../how-to/configure-ci.md), [Components](components.md), [Gates](gates.md),
[Toolchain](toolchain.md) and [Configuration](config.md).
