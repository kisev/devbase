# CI profile sources

This directory is the source template and check contract home for the optional `ci` profile. The profile, component ids
(`ci.actionlint`, `ci.zizmor`, `ci.github`), tools and artifact destinations live in the centralized catalog in
`scripts/devbase.py`; no declarative `profile.toml` or component fragment is loaded.

## Layout

- `checks.toml` — executable selected-component check contracts:
  - `actionlint` for `ci.actionlint`: `actionlint -no-color -shellcheck= -pyflakes=`, tiers `fast` and `full`,
    runtime task `dev:check-ci-actionlint`.
  - `zizmor` for `ci.zizmor`: `zizmor --offline --format plain --no-progress --color never .github/workflows`, tiers
    `fast` and `full`, runtime task `dev:check-ci-zizmor`.
- `files/.github/workflows/devbase-fast.yml.tmpl` — reusable `workflow_call` running `task fast` (15-minute timeout,
  cancelling concurrency).
- `files/.github/workflows/devbase-pre-push.yml.tmpl` — reusable `workflow_call` running `task pre-push` (20-minute
  timeout, cancelling concurrency).
- `files/.github/workflows/devbase-full.yml.tmpl` — reusable `workflow_call` running the complete `task full` gate,
  `task dev:check`, tier measurement (`task --silent dev:measure > devbase-measure.json`) and the `devbase-measure`
  artifact upload (30-minute timeout, non-cancelling concurrency).
- `files/.github/workflows/devbase-security.yml.tmpl` — reusable `workflow_call` for the optional security profile with
  a
  fail-closed prerequisite for `dev:check-security-secrets`/`dev:check-security-vulnerabilities`, `.cache/trivy` /
  `TRIVY_CACHE_DIR` provisioning with `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` and offline
  scanning (25-minute timeout).
- `files/.github/workflows/devbase-docs-site.yml.tmpl` — reusable `workflow_call` for static Node LTS `26.15.1`/npm
  `npm ci`, `npm run docs:build` with `VITEPRESS_BASE`, `docs/.vitepress/dist` upload and GitHub Pages deploy with
  `page_url` output (build `contents: read`/`pages: read`, deploy `pages: write`/`id-token: write` in `github-pages`).
- `files/.github/actions/devbase-setup/action.yml.tmpl` — composite setup action installing mise and the selected
  toolchain through pinned `jdx/mise-action`, validating manifest `schema_version = 3` public HTTPS `base_source`, and
  checking out the exact full commit into a URL+commit keyed cache/temp directory before passing `--devbase <checkout>`
  to `dev:check`/`dev:sync`.

`templates/hooks/ci.actionlint.yml` and `templates/hooks/ci.zizmor.yml` provide deterministic, file-scoped, offline hook
snippets for staged workflow/action YAML. They contain no network command or generative review.
Sync delivers selected jobs in the initial `.pre-commit-config.yaml`.

## Native GitHub.com reuse

Call `kisev/devbase/.github/workflows/devbase-full.yml@main` or use a release tag or full SHA.
The `ci.zizmor` check requires a full SHA for external workflows. Exclude `ci.github` to omit the six local
copies. DevBase sets top-level `publish_ci = true` to render `@@CI_SETUP@@` as `$/.github/actions/devbase-setup`
at the workflow commit. Other projects retain the local setup reference by default. The project-specific
`.github/actionlint.yaml` handles the missing-ref diagnostic for that exact action in the five published workflows.

Setup exports `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` after verifying the manifest checkout.
The fast, pre-push and full jobs request locked test preparation in that same setup action.
DevBase and the Python starter opt in by including `devbase-tests` in the default `dev` dependency group
in `pyproject.toml`. Setup runs `uv sync --locked` before offline checks. Fast needs the imports for ty
and never runs pytest. Other projects can omit the group and need no uv environment for this step.
Security requires both selected components
and runtime tasks. Full provisions a separate Trivy database when `security.vulnerabilities` is selected.

## Managed contract

- Selecting `ci` selects all three components; each is individually selectable and excludable, and unselected
  components materialize no artifacts, tasks or hooks.
- Both CI checks declare `fast` and `full` tiers and are mandatory; map them under `[profile_checks]` as
  `"ci.actionlint" = "dev:check-ci-actionlint"` and `"ci.zizmor" = "dev:check-ci-zizmor"` to tasks present in `full` with
  no bypass. Generic gate validation enforces the mapping and `full` membership, while generated bootstrap gates and
  DevBase dogfooding place both tasks in `fast` and `full`. Their tools are required while selected. `ghalint` is
  optional guidance only with no pin, component, task, hook or workflow job.
- Canonical pins are `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"`, both MIT with
  explicit aqua mise backends and `[profile_tools] ci = ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]`. No Bun,
  VitePress or ghalint core pin exists.
- `ci.github` materializes exactly the five `devbase-*.yml` workflows and `.github/actions/devbase-setup/action.yml`
  from these templates through `task dev:sync`, recording them as managed destinations. Never hand-edit materialized
  outputs; update the template and run the explicit sync flow. `.github/workflows/ci.yml` is project-owned and is never
  a template or managed destination; sync never creates, writes or removes it and excluding `ci.github` leaves it
  untouched.
- Managed workflows are `workflow_call` only with no direct `push`, `pull_request`, `schedule`, release or tag
  triggers. Third-party actions are pinned to immutable full 40-character commit SHAs with exact `# vX.Y.Z` comments;
  local `./` references carry the `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment.
- In CI the setup action is the only step that fetches the base source (public HTTPS canonical URL
  `https://github.com/kisev/devbase.git` without a token, exact full 40/64-character lowercase commit, cache/temp keyed
  by URL and commit, detached exact-commit verification, no branch, tag or `main` fallback). Pinned CI sync prints
  `No changes` or fails closed before writes on commit/fingerprint
  mismatch or planned drift; setup never auto-syncs. Locally, the remote Taskfile entrypoint
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`) and `task dev:setup` acquire
  the selected ref temporarily; the engine operates on a supplied checkout and hooks stay offline with tool-managed
  remote include caches.
- The security workflow runs the separate optional security pack’s checks. Security failures remain blocking.
  The advisory `core.license-policy` task (`dev:check-core-license-policy` in `packs/licenses/`) reports missing
  evidence, scanner errors and possible conflicts without blocking tests, CI or release.
  The docs-site workflow owns no VitePress pin, Bun dependency or server runtime; VitePress template and
  pin remain with the separate docs-site change.
- Release policy is manual: immutable full `major.minor.patch` tags only after a green `full` gate, moving `major.minor`
  on each patch release, `main` as latest, no `v` prefix, consumer SHA pinning allowed without weakening gates, and no
  automatic tag/release/publishing workflow.

## Verification

Offline contract tests live in `tests/test_ci_workflows.py` and `tests/test_ci_contracts.py`; bilingual documentation
and dogfooding are covered by `tests/test_docs_examples.py` and `tests/test_offline_project.py`. Verify with
`task dev:sync -- --dry-run`, `task dev:check`, `task fast`, `task full` and `openspec validate --all`; project-owned
`.github/workflows/ci.yml` is not created or managed here.
