# ci Specification

## Purpose

Defines the optional CI pack: the `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github`, mandatory offline
workflow checks and hooks, exact permissive pins, managed GitHub Actions templates with the pinned base-source setup
contract, security/docs-site integration boundaries, release/tag policy, documentation, offline tests and baseline
evidence.

## Requirements

### Requirement: Optional ci profile is a centralized selected-component preset

The profile catalog MUST add optional profile `ci` over components `ci.actionlint`, `ci.zizmor` and `ci.github` in the
centralized `scripts/devbase.py` catalog, with checks in `stacks/ci/checks.toml` and hooks in `templates/hooks/`. No
declarative `stacks/ci/profile.toml` or component fragments MAY be introduced. `ci` MUST equal selecting its three
components; components MUST be individually selectable/excludable and unselected ones MUST materialize nothing.

#### Scenario: CI preset equals explicit components

- **WHEN** a project selects the `ci` profile and another project selects `ci.actionlint`, `ci.zizmor` and `ci.github`
  explicitly
- **THEN** both receive identical managed artifacts, generated CI tasks, hook jobs and manifest components

#### Scenario: CI components are selectable and excludable

- **WHEN** a project excludes `ci.github`, or excludes `ci.actionlint` and `ci.zizmor`, from the `ci` preset
- **THEN** only the excluded component's artifacts, generated tasks and hook jobs are omitted while the remaining
  components still materialize

#### Scenario: CI metadata stays in the centralized catalog

- **WHEN** the implemented repository is inspected
- **THEN** `ci` metadata lives in `scripts/devbase.py`, `stacks/ci/checks.toml`, `stacks/ci/files/`,
  `templates/hooks/ci.*.yml`, `core/tools.toml` and `mise.toml`; no declarative `profile.toml` or component fragment
  exists and `scripts/devbase.py` stays standard-library only and offline

#### Scenario: CI profile is optional and unknown profiles still fail

- **WHEN** a project does not select `ci` or names an unknown profile
- **THEN** no CI artifacts, checks or hooks appear for an unselected project, and an unknown profile fails before
  writing any file naming the unknown profile

### Requirement: actionlint and zizmor are mandatory selected-component checks

`stacks/ci/checks.toml` MUST declare `actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`) for `ci.actionlint`
and `zizmor` (`zizmor --offline --format plain --no-progress --color never .github/workflows`) for `ci.zizmor`, both in
`fast`/`full` tiers, rendered as `dev:check-ci-actionlint` and `dev:check-ci-zizmor`. Selected checks MUST map via
`[profile_checks]` to tasks in `full`; bootstrap gates and dogfooding MUST place both in `fast` and `full`. `ghalint`
MUST NOT replace either.

#### Scenario: Selected CI checks render exact tasks and tiers

- **WHEN** a project selects `ci` and runs `dev:sync`
- **THEN** `.devbase/taskfile.yml` contains `dev:check-ci-actionlint` and `dev:check-ci-zizmor` with the exact commands
  and both checks declare `fast` and `full` tiers

#### Scenario: Missing check mapping or full-tier removal is rejected

- **WHEN** a project omits `ci.actionlint` or `ci.zizmor` from `[profile_checks]` or removes
  `dev:check-ci-actionlint` or `dev:check-ci-zizmor` from `full`
- **THEN** gate validation exits non-zero and names the missing CI check and `full`

#### Scenario: Generic validation enforces mapping and full membership only

- **WHEN** generic gate validation checks a selected CI check's `[profile_checks]` mapping and declared tiers
- **THEN** an absent mapping or mapped task missing from `full` fails naming the check, while membership in every
  declared non-full tier such as `fast` is not required to be enforced generically

#### Scenario: Generated and dogfooded gates map CI tasks in fast and full

- **WHEN** DevBase dogfooding `.devbase/gates.toml` and the generated bootstrap gates templates that select `ci` are
  inspected
- **THEN** both `dev:check-ci-actionlint` and `dev:check-ci-zizmor` appear in `required`, `fast` and `full`, and
  `[profile_checks]` maps `ci.actionlint` and `ci.zizmor` to them

#### Scenario: ghalint cannot replace mandatory workflow gates

- **WHEN** CI checks, hooks, pins and gates are inspected
- **THEN** no `ghalint` pin, component, check, task or workflow job exists, and documentation describes `ghalint` only
  as optional guidance that does not replace `actionlint` or `zizmor`

#### Scenario: actionlint and zizmor invoke deterministically offline

- **WHEN** the generated CI check commands are executed
- **THEN** `actionlint` is invoked without a directory argument and with `-no-color -shellcheck= -pyflakes=`, `zizmor`
  is invoked with `--offline --format plain --no-progress --color never .github/workflows`, and both fail closed on
  findings or missing workflow directories

### Requirement: CI tool pins use explicit permissive backends

The canonical tool table and mise configuration MUST pin `actionlint` `1.7.12` (MIT, explicit backend
`aqua:rhysd/actionlint`) and `zizmor` `1.33.1` (MIT, explicit backend `aqua:zizmorcore/zizmor`), with `ci` in
`[profile_tools]` referencing both canonical keys. No non-permissive or additional `ghalint`/Bun/VitePress pin MAY be
added. Clean installation and binary starts MUST be verified and recorded in both baselines before completion.

#### Scenario: Canonical pins and backends match

- **WHEN** `core/tools.toml`, `mise.toml`, `[profile_tools]` and toolchain tests are inspected
- **THEN** `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` are mirrored consistently, map
  to binaries `actionlint` and `zizmor`, and are listed in the `ci` profile tools

#### Scenario: Non-permissive or extra pins are rejected

- **WHEN** a proposed CI tool lacks permissive/allow-tier license evidence or adds `ghalint`, Bun or VitePress to core
  pins
- **THEN** the toolchain addition is rejected and not pinned

### Requirement: CI hooks are deterministic file-scoped and offline

Selected CI components MUST expand only `templates/hooks/ci.actionlint.yml` and `templates/hooks/ci.zizmor.yml`.
`ci.actionlint.yml` MUST scope staged `.github/workflows/*.{yml,yaml}` files to
`actionlint -no-color -shellcheck= -pyflakes= {staged_files}`; `ci.zizmor.yml` MUST scope staged workflow YAML and
`.github/actions/*/action.yml` to `zizmor --offline --format plain --no-progress --color never {staged_files}`. Snippets
MUST NOT access the network or invoke generative LLM/OCR review.

#### Scenario: Staged workflow files trigger scoped CI hooks

- **WHEN** a project selects `ci.actionlint` and `ci.zizmor` and stages workflow/action YAML files
- **THEN** the rendered lefthook contains file-scoped `actionlint` and `zizmor-workflows`/`zizmor-actions` jobs that
  pass only staged files and do not run on unrelated staged files

#### Scenario: Hooks contain no network or generative review

- **WHEN** CI hook snippets are inspected
- **THEN** they contain no remote includes, no network-fetch command and no LLM/OCR/generative review command

#### Scenario: Unselected CI components add no hook jobs

- **WHEN** `ci.actionlint` or `ci.zizmor` is not selected or is excluded
- **THEN** its hook jobs are absent from `.devbase/lefthook.yml`

### Requirement: ci.github materializes managed reusable workflows and setup action

Component `ci.github` MUST materialize exactly the five `devbase-*.yml` reusable workflows and
`.github/actions/devbase-setup/action.yml` through `dev:sync`, recording them in the manifest. Project-owned
`.github/workflows/ci.yml` MUST NOT be a managed destination or template and MUST never be written. Excluding `ci.github`
MUST remove managed destinations without touching project callers.

#### Scenario: Sync materializes only managed workflow destinations

- **WHEN** a project selects `ci.github` and runs `dev:sync`
- **THEN** `.github/workflows/devbase-fast.yml`, `.github/workflows/devbase-pre-push.yml`,
  `.github/workflows/devbase-full.yml`, `.github/workflows/devbase-security.yml`,
  `.github/workflows/devbase-docs-site.yml` and `.github/actions/devbase-setup/action.yml` exist with the managed header
  and are recorded in `.devbase/manifest.json`, while `.github/workflows/ci.yml` is neither created nor managed

#### Scenario: Project-owned caller is preserved

- **WHEN** a project has its own `.github/workflows/ci.yml` and selects, excludes or re-syncs `ci.github`
- **THEN** sync reports no managed destination for `ci.yml` and leaves the project-owned caller unchanged

#### Scenario: Workflow templates remain reusable contracts

- **WHEN** the managed workflow templates are inspected
- **THEN** each declares `on: workflow_call` only (no direct push, pull_request, schedule or release trigger) and uses
  least-privilege permissions, concurrency groups, explicit timeouts and `persist-credentials: false` on checkout

### Requirement: Workflow templates pin third-party actions and map tiers without weakening full

All third-party actions in managed workflows and the composite action MUST be pinned to immutable full 40-character
lowercase commit SHAs with exact `# vX.Y.Z` comments and permissive MIT licenses; no `write-all` or unpinned version
reference MAY appear. Workflows MUST map `devbase-fast.yml` to `task fast`, `devbase-pre-push.yml` to `task pre-push`, and
`devbase-full.yml` to complete `task full` plus `task dev:check` and tier measurement; `full` MUST NOT be weaker than
local `full`.

#### Scenario: Third-party actions use immutable SHA pins

- **WHEN** workflow templates are parsed
- **THEN** every external `uses:` line matches an approved action with its exact full commit SHA and version comment,
  and local `./` references carry the `zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment

#### Scenario: Fast, pre-push and full mapping is preserved

- **WHEN** the fast, pre-push and full workflow templates are inspected
- **THEN** they run `task fast`, `task pre-push`, and `task full` plus `task dev:check` and measurement upload
  respectively, with concurrency cancellation disabled for full and timeouts declared

#### Scenario: Full CI cannot omit required checks

- **WHEN** the full workflow runs in CI
- **THEN** it executes the complete `task full` merge gate including every selected required component check and fails
  closed on any failure

### Requirement: Composite setup checks out the exact public base_source commit

The composite setup action MUST resolve the manifest's `base_source.url` as public HTTPS
`https://github.com/kisev/devbase.git` without a token or credentials, validate a full 40- or 64-character lowercase
`base_source.commit`, check out exactly that commit into a cache/temp directory keyed by URL and commit, verify the
checked-out commit, and pass `--devbase <checkout>` to `dev:check` and `dev:sync`. Malformed or legacy provenance MUST fail
closed, and engine/hooks MUST NOT fetch.

#### Scenario: Setup checks out exact commit into keyed cache

- **WHEN** CI setup runs with a `schema_version = 3` manifest containing valid `base_source`
- **THEN** it validates the canonical public HTTPS URL and full commit without a token, checks out that exact commit
  into a cache/temp directory keyed by URL and commit, verifies `HEAD` equals the commit, and invokes check/sync with
  `--devbase <checkout>`

#### Scenario: Bad or legacy provenance fails closed before writes

- **WHEN** the manifest is missing, uses legacy `schema_version = 1` or `2`, lacks `base_source`, has a non-canonical or
  credential-bearing URL, or has a non-full/uppercase commit
- **THEN** setup exits non-zero with an actionable message before fetching, syncing or writing project files

#### Scenario: Pinned CI sync is clean no-op or fails closed

- **WHEN** setup invokes pinned `dev:sync --devbase <checkout>` with matching commit/fingerprint and no planned changes,
  or with a commit/fingerprint mismatch or any planned file/manifest change
- **THEN** the matching clean state prints `No changes`, while any mismatch or drift fails closed before writes and
  requires the explicit reviewed update flow instead of auto-sync

#### Scenario: Commit verification and checkout reuse are strict

- **WHEN** an existing cache/temp checkout does not match the recorded commit or the fetch checks out a different commit
- **THEN** setup re-creates the checkout or fails closed on verification error and never falls back to a branch, tag or
  `main`

#### Scenario: Hooks and engine stay offline

- **WHEN** pre-commit/pre-push hooks or `check`/`sync`/`gates`/`measure` run
- **THEN** they perform no network fetch of base source or configuration, and an offline manifest-only check remains
  rejected

### Requirement: Security workflow consumes optional security tasks with explicit offline boundary

`devbase-security.yml` MUST run the optional security profile's generated tasks `dev:check-security-secrets` (gitleaks
`8.30.1`) and `dev:check-security-vulnerabilities` (Trivy `0.77.0`), fail closed when tasks or the profile are absent, and
provision `.cache/trivy`/`TRIVY_CACHE_DIR` online in a separate step before offline scanning with fail-closed cold cache
or findings. It MUST NOT reference `core.secrets`/`core.vulnerabilities` or invoke, replace or duplicate
`core.license-policy`.

#### Scenario: Security profile is required and checked fail-closed

- **WHEN** the security workflow runs in a project without the optional security profile or generated security tasks
- **THEN** the prerequisite step exits non-zero with a clear message instead of skipping the stage or reporting green

#### Scenario: Security tasks run with explicit cache boundary

- **WHEN** the security profile is selected and the workflow runs
- **THEN** it restores/provisions `.cache/trivy` in a separate online provisioning step, runs
  `dev:check-security-secrets` and offline `dev:check-security-vulnerabilities` with `TRIVY_CACHE_DIR`, fails closed on
  findings or cold/failed cache, and prints no secret values

#### Scenario: License policy is neither duplicated nor weakened

- **WHEN** managed workflow templates are inspected
- **THEN** no security workflow invokes or replaces `dev:check-core-license-policy` or license pack logic, existing
  license policy mappings in `pre-push`/`full` stay unchanged, and no `core.secrets`/`core.vulnerabilities` name appears

#### Scenario: Local hooks and tests stay offline for security

- **WHEN** security-related local hooks or unit tests run
- **THEN** they do not download the Trivy database or require network access

### Requirement: Docs-site workflow builds and deploys a static site with Node LTS and npm

`devbase-docs-site.yml` MUST be a reusable static-site workflow using Node LTS `22.24.0` and npm: `npm ci`,
`npm run docs:build` with `VITEPRESS_BASE`, upload `docs/.vitepress/dist` and deploy with GitHub Pages permissions
split between build and deploy jobs. It MUST NOT contain any server runtime, Bun dependency, VitePress core pin or
managed project trigger caller. VitePress template and pin ownership stays with the separate docs-site change.

#### Scenario: Docs-site workflow structure and permissions

- **WHEN** the docs-site workflow template is inspected
- **THEN** build has `contents: read` and `pages: read`, deploy has `pages: write` and `id-token: write` in the
  `github-pages` environment, output `page_url` is exposed, Pages actions are SHA-pinned, concurrency is non-cancelling
  and build/deploy timeouts are declared

#### Scenario: Static build contract fails closed and avoids Bun/server runtime

- **WHEN** the project lacks `package.json`/`package-lock.json` or the `docs:build` script/output, or the workflow is
  inspected for runtime choices
- **THEN** the npm/build/upload steps fail closed, and the workflow uses no Bun, no VitePress pin in core tools and no
  server runtime

#### Scenario: Trigger caller stays project-owned

- **WHEN** a project adds its own push/workflow_dispatch docs-site caller
- **THEN** sync does not manage or overwrite the caller and grants Pages/id-token permissions only to its docs-site job

### Requirement: Release and tag policy is documented and manual

Documentation and tests MUST define immutable full `major.minor.patch` tags only after a green `full` gate, moving the
`major.minor` tag on each patch release, `main` as latest, no `v` prefix, consumer SHA pinning of DevBase workflows and
composite action without weakening gates, and a manual release checklist by default. No automatic tag, release or
publishing workflow MAY be shipped unless an explicit later change approves it.

#### Scenario: Release policy is documented in both locales

- **WHEN** a reader opens the EN/RU CI reference and how-to pages and `stacks/ci/README.md`
- **THEN** each states the immutable full tag, moving minor tag, `main` latest, no `v` prefix, SHA-pinning and manual
  checklist policy

#### Scenario: Workflows do not publish releases automatically

- **WHEN** managed workflow templates are inspected
- **THEN** they contain no release/tag trigger, tag creation/move or release-publishing command

#### Scenario: Consumer SHA pinning remains allowed

- **WHEN** a consumer pins DevBase reusable workflows or the composite action by full commit SHA
- **THEN** the pinned workflows remain supported and required CI gates are unchanged

### Requirement: CI pack is documented, tested offline and evidenced in baselines

EN/RU documentation with language-switch links MUST cover the `ci` profile/components, checks, hooks,
pins/backends/licenses, workflow mapping, base-source setup, security/docs-site boundaries, release policy and caller
boundary using current foundation vocabulary. Offline tests MUST cover the contract surface without network or secrets.
Both baselines MUST record executed evidence, and advisory verify MUST be recorded before archive.

#### Scenario: Both locales and READMEs describe current behavior

- **WHEN** EN/RU CI and related docs, README and AGENTS are checked
- **THEN** they document the same runnable examples and contracts with language-switch links, no stale `spdx` field
  claim, no `core.secrets`/`core.vulnerabilities` names and correct base-source setup wording

#### Scenario: Offline CI test suites cover all contracts

- **WHEN** the unit suite runs offline
- **THEN** CI workflow and profile tests cover templates, SHA pins, commands, tiers, hooks, gates, setup checkout and
  pinned sync behavior, security/docs-site boundaries, release policy, rendered-template lint invocation and generated
  CI task command execution with offline fake binaries (exact argv, findings fail non-zero, missing workflow/tool
  behavior) without network access or secrets

#### Scenario: Baselines record executed CI evidence

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record exact commands, exit codes and durations for clean install/binary starts of
  `actionlint 1.7.12` and `zizmor 1.33.1`, CI checks/hooks, sync/check, gates, rendered workflow linting,
  security/docs-site/release tests, docs checks, `task fast`, `task pre-push`, `task full`, `task dev:measure`, full
  unit suite and `openspec validate --all`, with no failed command hidden

#### Scenario: Advisory verify closeout is recorded

- **WHEN** the change is ready for archive
- **THEN** the advisory `openspec-verify-change` (`opsx verify`) result is recorded with CRITICAL findings fixed;
  `task full` and `openspec validate --all` remain required and no commit or archive happens without explicit operator
  approval

### Requirement: Native workflow reuse preserves caller and setup identity

GitHub.com consumers MUST be able to invoke all five workflows by `main`, immutable `major.minor.patch`, moving
`major.minor` or full SHA without selecting `ci.github`. Published workflows MUST check out the caller and resolve
`$/.github/actions/devbase-setup` at the called workflow commit. Setup MUST pass the verified synced
`base_source.commit` checkout to subsequent remote tasks through `DEVBASE_SOURCE`.

#### Scenario: Remote consumer excludes workflow copies

- **WHEN** a caller excludes `ci.github` and selects both CI linters
- **THEN** sync preserves the caller, installs none of the six CI files and keeps both mandatory checks
- **AND** setup checks the manifest revision with pinned check and no-op sync even when the workflow ref advances

#### Scenario: Local compatibility and lint coverage

- **WHEN** a consumer selects `ci.github` with existing defaults
- **THEN** all six files render with local `./` setup references and the existing zizmor explanation
- **AND** DevBase fast runs both workflow checks with only the exact unsupported published setup diagnostic excepted

### Requirement: Verification jobs respect effective security selection

Security MUST require both effective security components and their generated tasks. Full MUST provision the
Trivy database before the complete gate when `security.vulnerabilities` is selected, preserving offline scans,
license checks, drift checks and measurements.

#### Scenario: A remote task exists for an excluded component

- **WHEN** a security task is available but its component is excluded
- **THEN** security fails before provisioning even if both task names exist

#### Scenario: Full runs on a separate runner

- **WHEN** full executes with the vulnerability component selected
- **THEN** it provisions its own database before offline checks and fails on provisioning failure
- **AND** projects without the component run the complete gate without a Trivy download

### Requirement: Pinned checkout selects the manifest object format

Setup MUST support either 40- or 64-character validated `base_source.commit` values independently of runner defaults.
It MUST verify `HEAD` before exporting `DEVBASE_SOURCE` and preserve pinned check and no-op sync.

#### Scenario: Runner checks out a different object format

- **WHEN** the runner defaults to SHA-1 and a synced manifest identifies a SHA-256 commit
- **THEN** the action checks out the exact SHA-256 revision and pinned validation succeeds

#### Scenario: Mismatch remains fatal

- **WHEN** the fetched checkout differs from the manifest commit
- **THEN** setup fails before exporting the source and never retries a moving ref
