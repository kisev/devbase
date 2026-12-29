# Spec Delta

## MODIFIED Requirements

### Requirement: Skill describes planned stack, CI and security packs accurately

The skill MUST describe the settled optional stack, CI and security packs without claiming unimplemented files exist.
It MUST cover Python `uv`/`pytest`, TypeScript on Node LTS `26.15.1` + npm, Rust `nextest`/bans-sources `cargo-deny`,
Go `gofmt`/`vet`/`staticcheck`/full-only `govulncheck`, optional user-installed Bun (`NOASSERTION`/LGPL caveat, no
pin), mandatory `ci` `actionlint` + `zizmor` with managed workflows/setup and guidance-only `ghalint`, and optional
`security` profile checks.

#### Scenario: Stack, Node/npm and Bun decisions are accurate

- **WHEN** the skill package is checked for stack and runtime guidance
- **THEN** it mentions `python.uv`, `python.pytest`, `typescript`, `rust.nextest`, `rust.deny`, `go`, `staticcheck`,
  `govulncheck`, Node LTS `26.15.1`, `npm`, `package-lock.json`, `NOASSERTION`, `LGPL`, and that Bun is optional,
  user-installed and not pinned while Bun manifests stay fail-closed

#### Scenario: CI guidance keeps both mandatory checks

- **WHEN** the skill describes the CI pack
- **THEN** it states `ci.actionlint` and `ci.zizmor` are directly callable and mandatory in default tiers when adopted,
  managed workflows and the
  base-source setup action are materialized only by selected components, the caller is project-owned, third-party
  actions are SHA-pinned, `ghalint` is optional guidance only, and release tags follow the release policy: immutable
  full `major.minor.patch` tags only after a green `full` gate, moving `major.minor` on each patch release, `main` as
  latest, no `v` prefix, consumer SHA pinning allowed without weakening gates, and a manual checklist with no automatic
  tag, release or publishing workflow

#### Scenario: Security guidance keeps policy boundaries

- **WHEN** the skill describes the security pack
- **THEN** it names the optional `security` profile with full-only redacted gitleaks and offline cached-DB Trivy checks,
  fail-closed missing-DB behavior, no duplicate secret hook and no license-policy replacement or duplication

### Requirement: Skill describes foundation components, sync and provenance

The skill MUST show the root Taskfile selection and reviewed include, project-owned native
settings and prek hooks. It MUST cover repeat setup, explicit refresh, Git reconciliation,
read-only CI and verification of the pinned source. It MUST distinguish earlier releases that
used a project-local manifest.

#### Scenario: Foundation workflow needles are present

- **WHEN** a maintainer reads the skill for this release
- **THEN** it shows implicit core with DEVBASE_PROFILES, additions with DEVBASE_COMPONENTS,
  exclusions with DEVBASE_EXCLUDE_COMPONENTS and the centralized catalog
- **AND** it preserves the project's checks, source review and any existing full gate

#### Scenario: Offline and provenance rules are accurate

- **WHEN** a maintainer asks about repeated setup and explicit sync
- **THEN** the skill distinguishes filling missing settings from refreshing selected templates,
  checking without network or writes, and reconciling changes in Git
- **AND** it explains that explicit refresh may offer the same template again

#### Scenario: Declarative manifests are not presented as current

- **WHEN** a reader checks which configuration files are required
- **THEN** the guidance uses the Taskfile and native settings without a local DevBase directory,
  a delivery manifest or declarative component registry

### Requirement: Skill describes gates, planning rules and offline safety

The skill MUST describe optional core.gates, direct checks, required full coverage for
adopters, project-owned checks and deterministic file-scoped offline hooks. It MUST cover
OpenSpec planning, vertical slices, advisory verification, mandatory DevBase acceptance
and explicit operator approval for commit and archive.

#### Scenario: Gate and planning needles are present

- **WHEN** the skill package is checked for gate and planning guidance
- **THEN** it mentions `fast`, `pre-push`, `full`, Taskfile mappings, `dev:check-`, owned paths, dependencies,
  contracts, acceptance tests, serialization points, `templates/planning-rules/`, `openspec-verify-change`,
  `opsx verify`, `task full` and `openspec validate --all`

#### Scenario: Advisory verify does not become a gate

- **WHEN** the skill describes the pre-archive verification workflow
- **THEN** it calls verify advisory, says to fix CRITICAL findings and record the result, states it is not a required
  gate or CI step, and says commit/archive still require explicit operator approval

#### Scenario: Hooks and tests stay offline and deterministic

- **WHEN** the skill explains commit hooks and verification
- **THEN** it forbids network fetches and generative review in `pre-commit`/`pre-push`, states tests/fixtures must run
  offline without secrets, and preserves `full` as mandatory for DevBase and tier adopters

### Requirement: Skill stays local to DevBase and optional

The deliverable MUST stay inside the DevBase repository under `skills/devbase/`; no external consuming repository is
modified. The change MUST NOT add a profile, component, catalog entry, sync-managed destination, tool pin, license
logic or required gate for the skill, and existing profiles, license policy, CI, security and gate behavior MUST stay
unchanged.

#### Scenario: Scope stays inside the DevBase skill package and docs

- **WHEN** the implemented change is reviewed
- **THEN** new skill files live under `skills/devbase/`, documentation/tooling/tests are limited to integration of the
  package, and no consuming repository or unrelated core/profile/component behavior is modified

#### Scenario: Existing contracts remain intact

- **WHEN** profiles, catalog, Taskfile selection, license pack, gates and optional-pack behavior are inspected after the
  change
- **THEN** no profile/component/catalog/tool-pin addition is made for the skill, all existing required checks and
  `full` remain mapped, and the license pack and base-source contracts remain unchanged

### Requirement: Independent evidence precedes pin promotion

The skill MUST require independent regression results and authorization before
advancing the Taskfile or CI pins. It MUST explain safe WIP transfer and writable ignored paths. It MUST
cover identifying existing hooks, reviewing their removal and testing that each migrated check runs once.

#### Scenario: Pending regression

- **WHEN** any owner has an unresolved result despite a successful dry run
- **THEN** the update stays in an independent clone and live pins remain frozen
