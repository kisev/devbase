# Configure CI

**Language:** English | [Русский](../../ru/how-to/configure-ci.md)

Use the optional `ci` profile to lint GitHub Actions workflows offline, audit them with zizmor and materialize managed
reusable workflows plus the pinned base-source setup action. Sync writes only managed destinations; the project-owned
caller `.github/workflows/ci.yml` and its triggers remain yours.

## 1. Select the profile or components

Add the `ci` profile to `.devbase/config.toml`, or attach `ci.actionlint`, `ci.zizmor` and `ci.github` individually with
`components` and remove unneeded ones with `exclude_components`. Excluding `ci.github` keeps the local lint/audit checks
and hooks and removes only the managed workflows and action:

```toml
[devbase]
profiles = ["core", "ci"]
components = []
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
```

`[license]` uses the deterministic holder and year for `core.license`; no `spdx` field is required or validated. The
`ci` preset expands to exactly `ci.actionlint`, `ci.zizmor` and `ci.github`, and only selected components materialize
checks, hook jobs or managed files.

## 2. Map mandatory CI checks and pin tools

Both CI checks declare `fast` and `full` tiers and are mandatory selected-component checks with no bypass. Map them under
`[profile_checks]` to the generated tasks and keep the mapped tasks in `full`; generated bootstrap gates and DevBase
dogfooding also place both tasks in `fast`. Generic gate validation enforces the mapping and `full` membership, not
separate membership in non-full tiers; keep `core.license-policy` in `pre-push`/`full` only:

```toml
required = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

fast = [
  "devbase-check",
  "lefthook-validate",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

pre-push = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

full = [
  "test",
  "devbase-check",
  "lefthook-validate",
  "dev:check-core-license-policy",
  "dev:check-ci-actionlint",
  "dev:check-ci-zizmor",
]

[profile_checks]
"core.sync-check" = "devbase-check"
"core.lefthook-validate" = "lefthook-validate"
"core.license-policy" = "dev:check-core-license-policy"
"ci.actionlint" = "dev:check-ci-actionlint"
"ci.zizmor" = "dev:check-ci-zizmor"
```

Mirror the two exact permissive pins with explicit mise aqua backends in project-owned `mise.toml`; no Bun pin is
needed:

```toml
[tools]
task = "3.55.0"
lefthook = "2.3.3"
python = "3.12"
"aqua:rhysd/actionlint" = "1.7.12"
"aqua:zizmorcore/zizmor" = "1.33.1"
```

`ghalint` is optional guidance only: it has no canonical pin, task, hook, workflow job or required gate and never
replaces `actionlint` or `zizmor`. Install and start both real tools in a clean environment before recording baseline
evidence:

```bash
mise install
mise exec -- actionlint --version
mise exec -- zizmor --version
```

## 3. Sync and add your caller

Run the initial sync from the supplied local checkout, then review and apply the managed files through Taskfile:

```bash
python3 ../devbase/scripts/devbase.py sync --project .
task dev:sync -- --dry-run
task dev:sync
task dev:check
task fast
```

`task dev:sync` materializes the five managed workflows `.github/workflows/devbase-fast.yml`,
`devbase-pre-push.yml`, `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` and
`.github/actions/devbase-setup/action.yml`. These are managed outputs; never hand-edit them. `.github/workflows/ci.yml`
is project-owned, is never created or modified by sync, and owns the triggers. A minimal caller that wires the local
reusable fast/pre-push/full workflows looks like this:

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read

jobs:
  fast:
    uses: ./.github/workflows/devbase-fast.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
  pre-push:
    uses: ./.github/workflows/devbase-pre-push.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
  full:
    uses: ./.github/workflows/devbase-full.yml  # zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support
```

`devbase-full.yml` runs the complete `task full` merge gate plus `task dev:check` and tier measurement; it is never
weaker than local `full`. `devbase-fast.yml` runs `task fast` and `devbase-pre-push.yml` runs `task pre-push`. Managed
workflows are `workflow_call` only, use least-privilege permissions, concurrency, explicit timeouts and
`persist-credentials: false`, and pin all third-party actions to immutable full commit SHAs with version comments.
`devbase-setup` reads the manifest `schema_version = 3` `base_source`, validates the canonical public HTTPS URL
`https://github.com/kisev/devbase.git` and full 40/64-character lowercase commit, checks out that exact commit into a
cache/temp directory keyed by URL and commit, verifies `HEAD`, and passes `--devbase <checkout>` to `dev:check` and
`dev:sync`. Pinned CI sync is a clean no-op (`No changes`) or fails closed before writes on commit/fingerprint mismatch
or drift; the engine and hooks never fetch the base source.

## 4. Wire optional security and docs-site workflows

`devbase-security.yml` requires the optional security profile and its generated tasks `dev:check-security-secrets`
(gitleaks `8.30.1`) and `dev:check-security-vulnerabilities` (Trivy `0.77.0`) from the separate security pack. Select
the profile, sync, and ensure the project-owned caller invokes the security workflow; when the tasks are missing the
workflow fails closed with a prerequisite message. Its separate online step provisions the Trivy database into
`.cache/trivy` through `TRIVY_CACHE_DIR` with
`trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`, then runs secret scanning and offline vulnerability
scanning against that
cache; a cold or failed cache fails closed, secret output stays redacted, and license policy remains `core.license-policy`
in `pre-push`/`full` without duplication.

`devbase-docs-site.yml` consumes the docs-site build contract: Node LTS `22.24.0` and npm with root
`package.json`/`package-lock.json`, `npm ci --no-audit --no-fund`, `npm run docs:build` with `VITEPRESS_BASE`, static
output at `docs/.vitepress/dist` and GitHub Pages deployment with split build/deploy permissions and `page_url` output.
Missing files, script or output fail closed. The workflow has no server runtime, Bun dependency/pin or VitePress core
pin; VitePress template and pin ownership stay with the separate docs-site change, and its trigger caller stays
project-owned.

## 5. Follow the manual release checklist

For a DevBase release, confirm a green `full` gate on the exact commit, then manually follow the checklist:

1. Confirm `task full`, `task dev:check` and `openspec validate --all` pass on the exact commit to release.
2. Create or confirm the immutable full `major.minor.patch` tag on that commit (no `v` prefix).
3. Move the `major.minor` tag to the same patch commit; `main` remains the latest state.
4. Keep release automation manual: no automatic tag, release or publishing workflow is included unless an explicit
   later change approves it.
5. Consumers may pin DevBase workflows and the composite action by full commit SHA without weakening required gates.

See [CI reference](../reference/ci.md), [Components](../reference/components.md), [Gates](../reference/gates.md),
[Toolchain](../reference/toolchain.md) and [Manifest](../reference/manifest.md).
