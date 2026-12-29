# CI profile sources

Select `ci` in the root Taskfile with `DEVBASE_PROFILES` for both linters and local workflow templates.
Use `DEVBASE_COMPONENTS` to select individual components or `DEVBASE_EXCLUDE_COMPONENTS` to omit them.
The component catalog lives in `scripts/devbase.py`.

## Direct checks

| Component | Task | Command |
| -------------- | ------------------------ | ---------------------------------------------------------------------------- |
| ci.actionlint | dev:check-ci-actionlint | `actionlint -no-color -shellcheck= -pyflakes=` |
| ci.zizmor | dev:check-ci-zizmor | `zizmor --offline --format plain --no-progress --color never .github/workflows` |

Both selected checks run directly from `checks.toml`, even without `ci.github` or `core.gates`.
Use `task --offline dev:check-ci-actionlint` and `task --offline dev:check-ci-zizmor`.
Missing tools, missing workflows and findings block these checks.
Tier adopters must include the selected checks in `full`. DevBase and the starters include both in
`fast` and `full`. Preserve existing project checks and merge requirements.

Both pins use MIT-licensed tools from mise aqua, `"aqua:rhysd/actionlint" = "1.7.12"` and
`"aqua:zizmorcore/zizmor" = "1.33.1"`. The optional `ghalint` tool has no task or pin.
`templates/hooks/ci.actionlint.yml` and `templates/hooks/ci.zizmor.yml` define deterministic,
file-scoped, offline staged checks. Review the initial `.pre-commit-config.yaml` and reconcile
future changes to the hook jobs manually.

## Reusable workflows

The `ci.github` component delivers the five workflows under `.github/workflows/` and
`.github/actions/devbase-setup/action.yml` from `files/.github/`. Projects own the settings they receive.
Only explicit local `task dev:sync` refreshes existing files. Preview with `task dev:sync -- --dry-run`,
review `git status` and `git diff`, then reconcile customizations. Deselecting the component leaves
existing copies untouched. The project owns its caller, for example `.github/workflows/ci.yml`.
DevBase never delivers that file.

All five workflows use `workflow_call`, scoped permissions and pinned third-party actions.
The first three workflows require real project tasks, even in a project excluding `core.gates`.

- `devbase-fast.yml` runs `task --offline fast` with a 15-minute timeout.
- `devbase-pre-push.yml` runs `task --offline pre-push` with a 20-minute timeout.
- `devbase-full.yml` runs `task --offline full` and `task --offline dev:check` with a 30-minute
  timeout. With `core.gates` selected it also runs `task --offline --silent dev:measure` and
  uploads `devbase-measure.json`. It provisions a separate Trivy database for
  `security.vulnerabilities`. The advisory `core.license-policy` report never blocks the gate.
- `devbase-security.yml` requires both `security.secrets` and `security.vulnerabilities`.
  It prepares `TRIVY_CACHE_DIR` with `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .`
  then runs `dev:check-security-secrets` and `dev:check-security-vulnerabilities` offline.
  Failures block the job.
- `devbase-docs-site.yml` builds a static VitePress site with Node LTS `26.15.1`, npm and
  `VITEPRESS_BASE`. It publishes `docs/.vitepress/dist` through GitHub Pages with the
  `page_url` output. This workflow needs no Bun or server runtime.

## Native GitHub.com reuse

Call `kisev/devbase/.github/workflows/devbase-full.yml@main` or choose a release tag or full SHA.
The `ci.zizmor` check requires a full SHA for external workflows. Exclude `ci.github` to omit the six
local copies. DevBase uses `DEVBASE_PUBLISH_CI: 'true'` to render `@@CI_SETUP@@` as
`$/.github/actions/devbase-setup` at the workflow commit. Consumers use the local setup reference by
default. The project-specific `.github/actionlint.yaml` handles the missing-ref diagnostic for that
exact action in the five published workflows.

Setup installs mise and the selected toolchain with the pinned `jdx/mise-action`. It reads the caller's
root Taskfile before loading includes. The public `DEVBASE_REPO` must be
`https://github.com/kisev/devbase.git` and `DEVBASE_COMMIT` must identify a full 40- or 64-character
commit. Setup fetches that commit without credentials into a fresh temporary directory keyed by URL
and commit. It verifies HEAD, the clean checkout, the engine and the native include checksum against
`DEVBASE_TASKFILE_SHA256`. DevBase itself verifies its own checkout against the runner's commit.
Only then does setup export `DEVBASE_SOURCE` and `DEVBASE_TASKFILE` for subsequent steps.

The action passes `--devbase <checkout>` to check and pinned sync. Verification accepts valid
project customizations and prints `No changes` for sync. A source mismatch or missing required
input fails without refreshing files. Keep the agreed commit and checksum together in Git.

The fast, pre-push and full jobs request locked test preparation in that same setup action.
DevBase and the Python starter include `devbase-tests` in the default `dev` dependency group
in `pyproject.toml`. Setup runs `uv sync --locked` before offline checks. Fast needs the imports
for ty and never runs pytest. Other projects can omit the group.

Releases are manual. Immutable `major.minor.patch` tags require a green `full` gate. The moving
`major.minor` tag follows each patch, with `main` as latest and no `v` prefix. There is no automatic
tag or release workflow.
