# Spec Delta

## MODIFIED Requirements

### Requirement: actionlint and zizmor are mandatory selected-component checks

`stacks/ci/checks.toml` MUST expose `dev:check-ci-actionlint` and `dev:check-ci-zizmor` directly.
Tier adopters MUST include each selected check in full. Bootstrap and DevBase MUST include
both in fast and full. `ghalint` MUST NOT replace either.

#### Scenario: Selected CI checks render exact tasks and tiers

- **WHEN** CI and core.gates are selected with default mappings
- **THEN** runtime tasks invoke `actionlint -no-color -shellcheck= -pyflakes=` and
  `zizmor --offline --format plain --no-progress --color never .github/workflows` in fast and full

#### Scenario: Direct workflow checks

- **WHEN** a project selects the two linters without tiers or shared CI workflows
- **THEN** both tasks run directly, both propagate failures and no tier mapping is required

#### Scenario: Missing check mapping or full-tier removal is rejected

- **WHEN** a tier adopter’s selected CI mapping or its full task is omitted
- **THEN** validation fails naming the check and full requirement

#### Scenario: Generic validation enforces mapping and full membership only

- **WHEN** a project overrides non-full tiers
- **THEN** generic validation still enforces the mapping and full membership

#### Scenario: Generated and dogfooded gates map CI tasks in fast and full

- **WHEN** generated and self-hosted gates are inspected
- **THEN** both tasks appear in required, fast and full with matching profile mappings

#### Scenario: ghalint cannot replace mandatory workflow gates

- **WHEN** the gate implementation is inspected
- **THEN** `ghalint` remains optional guidance without a pin, component, task, check, hook or job

#### Scenario: actionlint and zizmor invoke deterministically offline

- **WHEN** workflow tools encounter findings or missing workflow directories
- **THEN** both fail closed with the declared offline commands

### Requirement: Optional ci profile is a centralized selected-component preset

The profile catalog MUST add optional profile `ci` over components `ci.actionlint`, `ci.zizmor` and `ci.github` in the
centralized `scripts/devbase.py` catalog, with checks in `stacks/ci/checks.toml` and hooks in `templates/hooks/`. No
declarative `stacks/ci/profile.toml` or component fragments MAY be introduced. `ci` MUST equal selecting its three
components; components MUST be individually selectable/excludable and unselected ones MUST materialize nothing.

#### Scenario: CI preset equals explicit components

- **WHEN** a project selects the `ci` profile and another project selects `ci.actionlint`, `ci.zizmor` and `ci.github`
  explicitly
- **THEN** both receive identical managed artifacts, generated CI tasks, hook jobs and effective component selections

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

### Requirement: ci.github materializes managed reusable workflows and setup action

Component `ci.github` MUST materialize exactly the five `devbase-*.yml` reusable workflows and
`.github/actions/devbase-setup/action.yml` through `dev:sync` at their standard paths. Project-owned
`.github/workflows/ci.yml` MUST NOT be a managed destination or template and MUST never be written. Excluding
`ci.github`
MUST stop delivering those destinations without touching project callers.

#### Scenario: Sync materializes only managed workflow destinations

- **WHEN** a project selects `ci.github` and runs `dev:sync`
- **THEN** `.github/workflows/devbase-fast.yml`, `.github/workflows/devbase-pre-push.yml`,
  `.github/workflows/devbase-full.yml`, `.github/workflows/devbase-security.yml`,
  `.github/workflows/devbase-docs-site.yml` and `.github/actions/devbase-setup/action.yml` exist with the managed header
  and are covered by the reviewed selection, while `.github/workflows/ci.yml` is neither created nor managed

#### Scenario: Project-owned caller is preserved

- **WHEN** a project has its own `.github/workflows/ci.yml` and selects, excludes or re-syncs `ci.github`
- **THEN** sync reports no managed destination for `ci.yml` and leaves the project-owned caller unchanged

#### Scenario: Workflow templates remain reusable contracts

- **WHEN** the managed workflow templates are inspected
- **THEN** each declares `on: workflow_call` only (no direct push, pull_request, schedule or release trigger) and uses
  least-privilege permissions, concurrency groups, explicit timeouts and `persist-credentials: false` on checkout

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
  read-only CI verification, security/docs-site boundaries, release policy, rendered-template lint invocation
  and generated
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
`$/.github/actions/devbase-setup` at the called workflow commit. Setup MUST pass the verified
Taskfile-pinned checkout to subsequent remote tasks through `DEVBASE_SOURCE`.

#### Scenario: Remote consumer excludes workflow copies

- **WHEN** a caller excludes `ci.github` and selects both CI linters
- **THEN** sync preserves the caller, installs none of the six CI files and keeps both mandatory checks
- **AND** setup verifies the project pin without writes even when the workflow ref advances

#### Scenario: Local compatibility and lint coverage

- **WHEN** a consumer selects `ci.github` with existing defaults
- **THEN** all six files render with local `./` setup references and the existing zizmor explanation
- **AND** DevBase fast runs both workflow checks with only the exact unsupported published setup diagnostic excepted

## ADDED Requirements

### Requirement: Pinned checkout selects the reviewed commit object format

Setup MUST support either 40- or 64-character validated Taskfile commit pins independently of runner defaults.
It MUST verify `HEAD` before exporting `DEVBASE_SOURCE` and preserve read-only checks.

#### Scenario: Runner checks out a different object format

- **WHEN** the runner defaults to SHA-1 and a reviewed include identifies a SHA-256 commit
- **THEN** the action checks out the exact SHA-256 revision and pinned validation succeeds

#### Scenario: Mismatch remains fatal

- **WHEN** the fetched checkout differs from the reviewed commit
- **THEN** setup fails before exporting the source and never retries a moving ref

### Requirement: Composite setup verifies the Taskfile source pin

The composite action MUST verify the public source URL and exact full commit from the reviewed
root Taskfile. Before running any DevBase command it MUST acquire a clean credential-free checkout
at that commit and verify the included Taskfile against its reviewed checksum. Engine and include
MUST come from the same checkout.

#### Scenario: Acquire the reviewed source

- **WHEN** a caller supplies the canonical HTTPS repository, exact commit and matching include digest
- **THEN** setup verifies the revision at a temporary location keyed by repository and commit

#### Scenario: Bad source or checkout

- **WHEN** the caller lacks its reviewed pin, supplies an invalid URL, or checkout verification fails
- **THEN** setup stops before executing candidate code or writing project files

#### Scenario: Read-only CI

- **WHEN** checks run against valid project customizations
- **THEN** CI verifies the selected tools and tasks without refreshing the project
- **AND** unavailable required inputs fail without fetching during checks

## REMOVED Requirements

### Requirement: Pinned checkout selects the manifest object format

**Reason**: The object format can be derived directly from the reviewed commit.

**Migration**: Verify the exact checkout against the Taskfile pin before exposing it.

### Requirement: Composite setup checks out the exact public base_source commit

**Reason**: CI no longer obtains a commit from a project manifest.

**Migration**: Review the include URL, full commit and checksum together. Keep candidate execution after verification.
