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

Both selected-component checks declare `fast` and `full` tiers and are mandatory with no bypass: map
`"ci.actionlint" = "dev:check-ci-actionlint"` and `"ci.zizmor" = "dev:check-ci-zizmor"` under `[profile_checks]`; the
mapped tasks must appear in `full`. Generic gate validation fails closed naming the missing CI check when either mapping
is absent or the mapped task is removed from `full`; it does not separately enforce membership in a declared non-full
tier such as `fast`. DevBase dogfooding (`.devbase/gates.toml`) and the generated bootstrap gates templates place both CI
tasks in `fast` and `full`. `actionlint` takes no directory argument and auto-discovers the nearest `.github/workflows`
directory; external
`shellcheck` and `pyflakes` integrations are explicitly disabled. The `actionlint` and `zizmor` tools are required while
their components are selected and cannot be excluded through `overrides.excluded_tools`.

Hook snippets are deterministic, file-scoped and offline; they pass only staged files and contain no network command or
generative LLM/OCR review. Selected jobs run locally via prek and `.pre-commit-config.yaml`.
`ghalint` is optional guidance only: it is not primary, shipped, pinned, generated as a task or invoked by a
workflow job, and it never replaces or supplements `actionlint` or `zizmor`.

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

A project can call `kisev/devbase/.github/workflows/devbase-full.yml@main` directly. All five workflows accept
the same ref forms. GitHub supports branches and tags, while the selected `ci.zizmor` check requires a full
commit SHA for external `uses:` references. Set `exclude_components = ["ci.github"]` to keep the CI checks
without copying workflows or setup into the project.

In offline tests, zizmor 1.33.1 accepted a 40-digit hexadecimal ref but flagged the full 64-digit
DevBase SHA-256 commit as `unpinned-uses` for both an external action and a reusable workflow.
This limitation affects linting. The test does not establish GitHub Actions runtime support.
Manifest validation still requires the complete commit in its original object format.

DevBase alone sets top-level `publish_ci = true` to render `@@CI_SETUP@@` as `$/.github/actions/devbase-setup`.
GitHub.com resolves this [self-repository reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idstepsuses)
at the running workflow commit. Checkout still targets the caller. DevBase's `.github/actionlint.yaml` handles
only actionlint 1.7.12's missing-ref diagnostic for this exact path in the five published workflows.
Local copies use the workspace action, including on GitHub Enterprise Server.

## Managed workflows and caller boundary

`ci.github` materializes exactly the six managed destinations below through `task dev:sync`, records them in
`.devbase/manifest.json` and removes the managed destinations when the component is excluded.

| Managed workflow | Mapping and contract |
| --- | --- |
| `devbase-fast.yml` | reusable `workflow_call`; `contents: read`; cancelling concurrency; 15-minute timeout; checkout with `persist-credentials: false`; setup action; `task fast` |
| `devbase-pre-push.yml` | reusable `workflow_call`; `contents: read`; cancelling concurrency; 20-minute timeout; checkout; setup action; `task pre-push` |
| `devbase-full.yml` | reusable `workflow_call`; `contents: read`; non-cancelling concurrency; 30-minute timeout; checkout; setup action; `task full`, `task dev:check`, `task --silent dev:measure > devbase-measure.json`; uploads `devbase-measure` artifact with 7-day retention |
| `devbase-security.yml` | reusable `workflow_call`; `contents: read`; cancelling concurrency; 25-minute timeout; optional security profile prerequisite, Trivy cache restore/provisioning and offline security tasks |
| `devbase-docs-site.yml` | reusable `workflow_call` with `page_url` output; build job `contents: read`/`pages: read` 20 minutes; deploy job `pages: write`/`id-token: write` in `github-pages` 10 minutes; non-cancelling concurrency; npm build and Pages deploy |

All managed workflows are reusable `workflow_call` contracts only; they have no direct `push`, `pull_request`,
`schedule`, release or tag trigger. The complete `task full` merge gate runs in `devbase-full.yml` and is never weaker
than local `full`; `task dev:check` verifies managed files against the recorded base, and the measurement artifact keeps
tier timings. Third-party actions are pinned to immutable full 40-character commit SHAs with exact `# vX.Y.Z` comments,
least-privilege permissions, concurrency groups, explicit timeouts and `persist-credentials: false` on checkout. Local
action references use `./.github/actions/devbase-setup` with the
`# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment.

`.github/workflows/ci.yml` is project-owned and never a template or managed destination: sync never creates, writes or
removes it, and excluding `ci.github` leaves the caller untouched. The caller owns project triggers such as
`pull_request`, `push` to `main` and `workflow_dispatch` and can call remote or local workflows. Managed
`devbase-*.yml` workflows and the `devbase-setup` composite action are materialized outputs and must never be
hand-edited; change the DevBase template and run the explicit `task dev:sync` update flow instead. Consumers may pin
DevBase reusable workflows and the composite action by full commit SHA; consumer SHA pinning remains supported and must
not
weaken required gates.

## Base-source setup contract

The composite action `.github/actions/devbase-setup/action.yml` installs mise and the selected toolchain through pinned
`jdx/mise-action` and then checks out the pinned public DevBase base commit. In CI it is the only step that fetches the
base source; locally, the remote Taskfile include
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` (`flatten: true`) and `task dev:setup` acquire the
selected ref temporarily (default `main`; release tags become normal after a release, and a full commit SHA is
optional). The standard-library engine operates on a supplied checkout without fetching `base_source` itself, and hooks
run offline against local config.

1. It reads `.devbase/manifest.json` with standard-library Python, requires manifest `schema_version = 3` and a `base_source`
   object, validates that `base_source.url` is exactly the canonical public HTTPS URL
   `https://github.com/kisev/devbase.git` without a token, credentials, userinfo or query secret, and validates that
   `base_source.commit` is a full 40- or 64-character lowercase hexadecimal commit SHA. Missing, legacy v1/v2, malformed
   or non-canonical provenance fails closed before fetch or project writes with an actionable message to run an explicit
   local sync/update.
2. It derives a deterministic cache/temp directory under the runner temp path keyed by URL and commit (SHA-256 of
   the canonical URL and full commit). An existing directory is reused only when its checked-out `HEAD` equals the full
   recorded commit; otherwise it is cleaned and recreated.
   A new checkout uses SHA-1 for a 40-character commit or SHA-256 for 64 characters, regardless of runner defaults.
3. It checks out exactly `base_source.commit` from the public HTTPS URL using git with `GIT_TERMINAL_PROMPT=0`, no token
   and no credential helper, fetches by the exact commit, detaches `HEAD` at that commit, verifies
   `git rev-parse HEAD` equals the recorded full commit and fails closed on fetch, checkout or verification failure. It
   never checks out `main`, a branch or a moving tag and never falls back to another ref.
4. It passes the verified checkout as `--devbase <checkout>` to `check` and `sync`.
   `dev:check` recomputes `base_fingerprint` from
   that checkout and reports `STALE_BASE`/mismatch non-zero without writes. Pinned CI sync must print exactly
   `No changes`; a commit/fingerprint mismatch, any planned file or manifest change, conflict or drift fails closed
   before writes and directs the operator to the explicit reviewed local update flow. Setup never auto-syncs or
   auto-updates provenance and prints no secret values; only mise tool installation may use the automatic local GitHub
   token.

Setup requires `runtime_sha256` and a clean, verified checkout. With `src` set to its absolute path,
bind both inputs before Task parses the project:

```bash
export DEVBASE_SOURCE="$src"
export DEVBASE_TASKFILE="$src/remote/taskfile.yml"
python3 -I -B "$src/scripts/devbase.py" check --project . --devbase "$src"
python3 -I -B "$src/scripts/devbase.py" sync --project . --devbase "$src"
```

With `CI=true`, DevBase Taskfile tasks and direct engine invocations require both variables as local paths resolving
to `<DEVBASE_SOURCE>/remote/taskfile.yml` (and to the executed include for Task commands). A missing, incomplete or
mismatched pair fails before source acquisition, runtime cache reads, engine launch or project writes, including a
refused `dev:sync` that would otherwise rewrite the manifest. Direct engine operations must also pass `--devbase`
matching `DEVBASE_SOURCE`, reject `--remote`, and refuse `setup` before writes; verified-pair `sync` stays pinned to
`No changes` or a fail-closed refusal without writes. Task's own include loading happens before the guarded command, and
project tasks that do not invoke DevBase remain unaffected. Verified self-hosted pairs and direct composite-action
`check`/`sync` calls keep their pinned behavior.

## Security workflow boundary

`devbase-security.yml` consumes the optional security profile's runtime tasks `dev:check-security-secrets`
(gitleaks `8.30.1`) and `dev:check-security-vulnerabilities` (Trivy `0.77.0`) from the separate security pack. It first
checks both `components` and executable `check_keys` before provisioning. Missing selections fail the job.
When `security.vulnerabilities` is selected, provision `TRIVY_CACHE_DIR` before running the full gate.

The workflow restores `.cache/trivy` with `actions/cache`, provisions the vulnerability database online in a separate
explicit step with `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` where `TRIVY_CACHE_DIR` is
`${{ github.workspace }}/.cache/trivy`, verifies the cache is populated, and then runs the secret and offline
vulnerability tasks. A cold cache, provisioning failure, scan finding or tool error fails closed; secret scanning keeps
redacted non-printing output. The security workflow runs independently of `core.license-policy`
(`dev:check-core-license-policy` from `packs/licenses/`). It does not duplicate that advisory report,
which runs in `pre-push` and `full`. A license finding or coverage gap never blocks tests or publication.
Keep the log visible. Security failures, runtime integrity errors and failing tests still block their jobs.
The security workflow needs no actionlint/zizmor binaries because those checks stay in their own selected-component
`fast`/`full` tasks. Local hooks and unit tests remain offline and never download the database.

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
- The remote include default ref is `main`. Release tags become the normal released form after a release. A full
  commit SHA is optional.
- Consumers may pin DevBase reusable workflows and the composite action by full commit SHA. Consumer SHA pinning
  remains supported and must not weaken required CI gates.
- Releases follow a manual checklist by default. No automatic tag, release or publishing workflow is shipped unless an
  explicit later change approves it. Managed workflows contain no release/tag trigger or tag/publish command.

See [Configure CI](../how-to/configure-ci.md), [Components](components.md), [Gates](gates.md),
[Toolchain](toolchain.md) and [Manifest](manifest.md).
