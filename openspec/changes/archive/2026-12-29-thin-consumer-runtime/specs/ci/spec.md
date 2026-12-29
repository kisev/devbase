# Spec Delta

## MODIFIED Requirements

### Requirement: actionlint and zizmor are mandatory selected-component checks

`stacks/ci/checks.toml` MUST expose `dev:check-ci-actionlint` and `dev:check-ci-zizmor` in fast and full
via runtime dispatch. Each selected check MUST have a mapping in full. Bootstrap and DevBase MUST include
both in fast and full. `ghalint` MUST NOT replace either.

#### Scenario: Selected CI checks render exact tasks and tiers

- **WHEN** CI is selected
- **THEN** runtime tasks invoke `actionlint -no-color -shellcheck= -pyflakes=` and
  `zizmor --offline --format plain --no-progress --color never .github/workflows` in fast and full

#### Scenario: Missing check mapping or full-tier removal is rejected

- **WHEN** either selected CI mapping or its full task is omitted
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

### Requirement: CI hooks are deterministic file-scoped and offline

Selected CI hooks MUST expand only the corresponding `templates/hooks/ci.actionlint.yml` and
`templates/hooks/ci.zizmor.yml` snippets from the verified runtime. They MUST stay staged and offline.

#### Scenario: Staged workflow files trigger scoped CI hooks

- **WHEN** workflow YAML or `.github/actions/*/action.yml` is staged
- **THEN** `actionlint -no-color -shellcheck= -pyflakes=` receives only staged workflow YAML and
  `zizmor --offline --format plain --no-progress --color never` receives matching staged workflows and actions

#### Scenario: Hooks contain no network or generative review

- **WHEN** CI snippets are inspected
- **THEN** they contain no remote acquisition or generative review

#### Scenario: Unselected CI components add no hook jobs

- **WHEN** a CI component is unselected
- **THEN** its jobs are absent from the resolved configuration

### Requirement: Composite setup checks out the exact public base_source commit

The composite action MUST validate canonical public HTTPS `https://github.com/kisev/devbase.git` and the
full lower-case 40/64-character commit, acquire a clean exact checkout without credentials and verify its
revision. Engine and Task include MUST come from that checkout. Setup MUST bind pinned check and sync
with `--devbase <checkout>` and fail closed on invalid provenance.

#### Scenario: Setup checks out exact commit into keyed cache

- **WHEN** schema 3 provenance and runtime evidence are valid
- **THEN** setup verifies the checkout in a temporary location keyed by URL and commit before execution

#### Scenario: Bad or legacy provenance fails closed before writes

- **WHEN** the manifest is missing, outdated, malformed or contains an unsafe URL or commit
- **THEN** setup fails before fetching or writing project files

#### Scenario: Pinned CI sync is clean no-op or fails closed

- **WHEN** pinned sync runs
- **THEN** only matching commit, fingerprints and zero changes yield `No changes`, otherwise it fails before writes

#### Scenario: Commit verification and checkout reuse are strict

- **WHEN** an existing checkout is dirty at the correct HEAD or the wrong revision is obtained
- **THEN** setup gets a fresh verified checkout or fails without falling back to a named ref

#### Scenario: Hooks and engine stay offline

- **WHEN** hooks, check, sync, gates or measurement execute
- **THEN** they use local verified source inputs without network acquisition or manifest-only verification

## ADDED Requirements

### Requirement: Security workflow verifies executable check selection

The security workflow MUST verify both effective security components and their executable check keys
against the validated runtime before online provisioning. Missing or excluded checks MUST fail closed.

#### Scenario: Thin consumer runs security

- **WHEN** both security components are selected at the synced revision
- **THEN** the workflow verifies selection without a generated project Taskfile and runs both existing checks
