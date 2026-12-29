# skill Specification

## Purpose

Defines the discoverable English DevBase skill package under `skills/devbase/`, its frontmatter and content contract
across the current foundation and planned optional packs, operator-permission and safety boundaries, docs/tooling
integration, offline tests and bilingual baseline evidence.

## Requirements

### Requirement: DevBase skill is discoverable under skills/devbase

DevBase MUST ship an English skill package at `skills/devbase/SKILL.md` with valid YAML frontmatter. The frontmatter
MUST declare `name: devbase` and one non-empty `description`; the directory and name MUST match so the package is
discoverable and installable with `npx skills` from DevBase. Optional English references MAY live under
`skills/devbase/references/`. The package MUST contain no secrets or unresolved placeholders.

#### Scenario: Consumer discovers the skill

- **WHEN** a consumer or test inspects the DevBase repository for `npx skills` discovery
- **THEN** `skills/devbase/SKILL.md` exists, starts with `---` frontmatter, declares `name: devbase`, has exactly one
  non-empty `description`, and contains English when-to-use, workflow and boundary guidance for adopting and using
  DevBase

#### Scenario: Optional references follow the same contract

- **WHEN** files under `skills/devbase/references/` are present
- **THEN** they are English Markdown references linked from `SKILL.md`, contain no secrets or unresolved placeholders,
  and do not conflict with `SKILL.md` or required gates

#### Scenario: Discovery is verified offline

- **WHEN** `tests/test_devbase_skill.py` runs
- **THEN** it validates the path, frontmatter, optional references and content without invoking `npx`, installing
  packages or using the network

### Requirement: Skill describes foundation components, sync and provenance

The skill MUST describe additive profiles and first-class components (`core` always applies; `components` and
`exclude_components`; unselected components materialize nothing; centralized catalog, no declarative manifests), offline
`dev:sync`/`dev:check`, and manifest `schema_version = 3`. It MUST cover public HTTPS `base_source` with exact full
commit, content `base_fingerprint`, `base_revision`, legacy v1/v2 upgrade, unknown fail-closed and pinned CI clean no-op
sync.

#### Scenario: Foundation workflow needles are present

- **WHEN** the skill and references are inspected by `tests/test_devbase_skill.py`
- **THEN** they name additive profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`, `typescript`, `go`, `ci`,
  `security`), `components`, `exclude_components`, `core.sync`, `core.taskfile`, `task dev:sync`, `task dev:check`,
  `schema_version = 3`, `base_source`, `base_fingerprint`, `base_revision` and `STALE_BASE`

#### Scenario: Offline and provenance rules are accurate

- **WHEN** an agent reads the skill guidance before syncing or checking a project
- **THEN** it learns that sync is an explicit reviewed update, check writes nothing and fails closed on drift,
  hooks/engine never fetch, and pinned CI sync must be a clean no-op

#### Scenario: Declarative manifests are not presented as current

- **WHEN** stale WIP wording is checked against the skill package
- **THEN** the skill does not describe `stacks/<profile>/profile.toml` or declarative component fragments as the
  current foundation contract

### Requirement: Skill describes the license pack and permissive-only rule

The skill MUST describe the standalone `packs/licenses/` stdlib offline pack, generic core placeholders, artifact-only
MIT `core.license` holder/year without `spdx`, and `core.license-policy` in `pre-push`/`full` with no hook. It MUST
cover allow/deny tiers, SPDX AND/OR/WITH, explicit overrides/exceptions, offline prerequisites and Trivy `0.77.0`, Go
`UNKNOWN`, Bun manifests fail-closed, and permissive-only tool admission with baseline evidence.

#### Scenario: License policy guidance matches the pack contract

- **WHEN** the skill package is validated for license guidance
- **THEN** it mentions `packs/licenses/`, `license-policy.py`, `core.license`, `core.license-policy`,
  `dev:check-core-license-policy`, `pre-push`, `full`, `UNKNOWN`, SPDX `AND`/`OR`/`WITH`, overrides/exceptions,
  Trivy `0.77.0`, `bun.lock`/`bun.lockb` fail-closed, and permissive-only pins

#### Scenario: License check placement is not weakened

- **WHEN** the skill describes the license policy gate
- **THEN** it states the check is not in `fast` and has no commit hook, overrides require reasons and OpenSpec
  deviations, and no second license scanner or non-permissive tool is allowed

#### Scenario: Core license logic is not copied

- **WHEN** the skill package is reviewed for foundation boundaries
- **THEN** it describes core as license-agnostic with generic `@@CONFIG:<path>@@` placeholders and attributes
  evaluators/policy/template to `packs/licenses/`

### Requirement: Skill describes gates, planning rules and offline safety

The skill MUST describe `fast`, `pre-push` and `full` with `full` as the mandatory merge gate, mapping selected
required component checks under `[profile_checks]` to tasks in `full`, no gate weakening, and deterministic file-scoped
offline hooks with no generative review in `pre-commit`/`pre-push`. It MUST cover OpenSpec planning fields, vertical
slices, advisory `openspec-verify-change` (`opsx verify`), mandatory `task full`/`openspec validate --all`, and operator
approval for commit/archive.

#### Scenario: Gate and planning needles are present

- **WHEN** the skill package is checked for gate and planning guidance
- **THEN** it mentions `fast`, `pre-push`, `full`, `[profile_checks]`, `dev:check-`, owned paths, dependencies,
  contracts, acceptance tests, serialization points, `templates/planning-rules/`, `openspec-verify-change`,
  `opsx verify`, `task full` and `openspec validate --all`

#### Scenario: Advisory verify does not become a gate

- **WHEN** the skill describes the pre-archive verification workflow
- **THEN** it calls verify advisory, says to fix CRITICAL findings and record the result, states it is not a required
  gate or CI step, and says commit/archive still require explicit operator approval

#### Scenario: Hooks and tests stay offline and deterministic

- **WHEN** the skill explains commit hooks and verification
- **THEN** it forbids network fetches and generative review in `pre-commit`/`pre-push`, states tests/fixtures must run
  offline without secrets, and preserves `full` as mandatory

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
- **THEN** it states `ci.actionlint` and `ci.zizmor` are both mandatory in `fast`/`full`, managed workflows and the
  base-source setup action are materialized only by selected components, the caller is project-owned, third-party
  actions are SHA-pinned, `ghalint` is optional guidance only, and release tags follow the release policy: immutable
  full `major.minor.patch` tags only after a green `full` gate, moving `major.minor` on each patch release, `main` as
  latest, no `v` prefix, consumer SHA pinning allowed without weakening gates, and a manual checklist with no automatic
  tag, release or publishing workflow

#### Scenario: Security guidance keeps policy boundaries

- **WHEN** the skill describes the security pack
- **THEN** it names the optional `security` profile with full-only redacted gitleaks and offline cached-DB Trivy checks,
  fail-closed missing-DB behavior, no duplicate secret hook and no license-policy replacement or duplication

### Requirement: Skill describes planned offline bootstrap renderer and templates

The skill MUST describe the planned offline standard-library bootstrap renderer (`scripts/bootstrap.py` `list`/`render`,
deterministic placeholders, no overwrite without `--force`), common skeleton, composed `AGENTS.md` and templates
`python`, `typescript`, `rust`, `go`, `docs-site` and `tauri-rust-gui`. It MUST state `_common` selects `core` and `ci`,
overlays add stack profiles, and Node LTS `26.15.1` + npm with `package-lock.json` is pinned only for Node-based
templates, not other templates.

#### Scenario: Bootstrap needles are present

- **WHEN** the skill package is checked for bootstrap guidance
- **THEN** it mentions `scripts/bootstrap.py`, `list`, `render`, `--force`, `templates/bootstrap/`, `AGENTS.md`, all
  six template names, standard library/offline rendering, deterministic placeholders, `_common` selecting `core` and
  `ci` plus stack overlays, and the final Tauri selection `core`, `ci`, `rust` and `typescript`

#### Scenario: Node LTS and npm defaults cover Node-based templates only

- **WHEN** the skill package is checked for template runtime defaults
- **THEN** it states Node LTS `26.15.1` + npm with `package-lock.json` is the pinned default only for Node-based
  templates (`typescript`, `docs-site`, `tauri-rust-gui`) and not for `python`, `rust` or `go` templates

### Requirement: Skill describes planned docs-site and Tauri 2 packs

The skill MUST describe VitePress `1.6.4` docs-site with bilingual EN/RU Diátaxis trees, language-switch links,
static GitHub Pages output and optional `llms.txt`, and Tauri 2 as the default Rust GUI template selecting `core`,
`ci`, `rust` and `typescript` with minimal TypeScript + Vite, no Electron dependency and Rune as a future stack.

#### Scenario: Docs-site needles are present

- **WHEN** the skill package is checked for docs-site guidance
- **THEN** it mentions `VitePress 1.6.4`, `docs-site`, `docs/en/`, `docs/ru/`, Diátaxis, language-switch links,
  GitHub Pages, static build and optional `llms.txt`

#### Scenario: Tauri 2 decision is explicit

- **WHEN** the skill package is checked for Rust GUI guidance
- **THEN** it mentions `tauri-rust-gui`, Tauri 2, the final `core`/`ci`/`rust`/`typescript` profile selection, minimal
  TypeScript + Vite, no Electron dependency, and that Rune is a future stack not shipped now

### Requirement: Skill rejects stale and conflicting claims

The skill MUST NOT claim declarative profile/component manifests are current, require a `[license] spdx` field, place
`core.license-policy` in `fast` or a commit hook, present `core.secrets`/`core.vulnerabilities` as core components, pin
or default Bun, include Electron, weaken/drop required checks, or use unresolved placeholders or secrets. It MUST NOT
use gate-weakening, network-fetching or generative-review shortcuts in hooks or tests.

#### Scenario: Stale WIP claims are absent

- **WHEN** tests and review inspect `skills/devbase/` for stale tokens and conflicting guidance
- **THEN** the skill does not describe old declarative manifests, `[license] spdx`, `core.secrets`/
  `core.vulnerabilities` as core, Bun as pinned/default, Electron, or license policy in `fast`/hooks

#### Scenario: Secrets and placeholders are absent

- **WHEN** skill files and references are scanned for secret patterns and unresolved placeholder tokens
- **THEN** no matches are found and no fixture or example contains secret material

### Requirement: Skill instructions require operator permission for mutations

The skill MUST be guidance: it MUST NOT include executable commands that mutate without explicit operator permission.
It MUST tell agents to ask the operator before mutating actions (sync, overwrite resolution, bootstrap render/force,
skill installation, commit, push, tag or archive) and MUST forbid direct modification of consuming repositories
(`vibe`, `gitlaw`, `skills` or others). It MUST tell agents to inspect the current repository state instead of assuming
planned optional artifacts exist.

#### Scenario: Mutating actions require operator permission

- **WHEN** the skill instructs an agent about sync, bootstrap, installation, commits or archive
- **THEN** it requires explicit operator permission and attributes the action to the operator or an approved workflow

#### Scenario: Consuming repositories remain untouched

- **WHEN** an agent follows the skill in a consuming repository
- **THEN** the skill directs it not to modify `vibe`, `gitlaw`, `skills` or other consuming repositories from DevBase
  and keeps project-owned files under project ownership

### Requirement: Skill requires Conventional Commits 1.0.0 for every commit

The skill MUST require every future commit in DevBase and in projects generated or launched via DevBase to follow
Conventional Commits 1.0.0. It MUST instruct agents to use a type and optional scope, an English imperative summary,
breaking-change markers (`!` and/or `BREAKING CHANGE:` footer), no secrets in commit messages/history, and no history
rewrite without explicit operator permission.

#### Scenario: Conventional Commits guidance is present

- **WHEN** the skill package and references are inspected by `tests/test_devbase_skill.py`
- **THEN** they mention `Conventional Commits 1.0.0`, commit types (for example `feat`, `fix`, `docs`, `refactor`,
  `test`, `chore`, `build`, `ci`, `perf`, `style`, `revert`), optional scope, English imperative summary, `!` and
  `BREAKING CHANGE:` breaking-change markers, and applicability to DevBase and generated/launched projects

#### Scenario: Commit safety forbids secrets and history rewrite

- **WHEN** the skill describes committing changes
- **THEN** it forbids secrets in commit messages, files or history and forbids history rewrite or destructive git
  operations without explicit operator permission

#### Scenario: Tests enforce commit guidance without git mutations

- **WHEN** `tests/test_devbase_skill.py` runs
- **THEN** it asserts the Conventional Commits and safety needles offline without creating commits, rewriting history
  or requiring network

### Requirement: Skill integrates with docs tooling, bilingual docs, README and AGENTS

Implementation MUST add equivalent EN/RU skill docs with language-switch links and identical fenced examples, link
them from docs indexes, keep `README.md` a short entrypoint mentioning `skills/devbase/SKILL.md` and `npx skills`, and
update `AGENTS.md`. The `docs.mdformat` full check and staged hook MUST exclude `skills/**` so mdformat 1.0.0/Python
3.12 preserves frontmatter, while markdownlint and all gates stay intact with no new tool pins.

#### Scenario: Bilingual docs and links resolve

- **WHEN** `tests/test_docs_examples.py` checks docs and indexes
- **THEN** `docs/en/reference/skill.md` and `docs/ru/reference/skill.md` exist with language-switch links, equivalent
  fenced blocks, required skill/`npx skills`/operator-boundary/Conventional Commits 1.0.0 needles (types, optional
  scope, English imperative, `!`/`BREAKING CHANGE:`, no secrets/no history rewrite), resolving local links and matching
  index links

#### Scenario: Docs formatter preserves skill frontmatter

- **WHEN** docs tooling and generated DevBase dogfooding outputs are inspected
- **THEN** `stacks/docs/checks.toml` full mdformat command and `templates/hooks/docs.mdformat.yml` include
  `--exclude 'skills/**'`, `stacks/docs/README.md` documents it, markdownlint still validates Markdown, and no new tool
  pins or weakened gates are introduced

### Requirement: Skill is verified offline and evidenced in both baselines

DevBase MUST maintain offline stdlib skill and docs tooling tests. Both baseline pages MUST record
commands, exit codes and durations for actual runs and advisory verify results. Tests, task fast,
task pre-push, task full and openspec validate --all remain required subject to self-hosted local
coverage in gates after 0.3.0. Commit and archive require explicit approval.

#### Scenario: Offline skill tests prove the contract

- **WHEN** `python3 -m unittest tests.test_devbase_skill -v` runs
- **THEN** it passes without network/`npx` and validates discovery, frontmatter, English skill/references, content
  needles, permission/safety phrases, stale-claim absence, secret/placeholder absence and docs tooling exclusion

#### Scenario: Baselines record executed evidence

- **WHEN** the change is ready for archive review
- **THEN** both `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` have equivalent evidence for the
  skill tests, docs lint/format, `task dev:sync -- --dry-run`, `task dev:check`, gates, `task fast`, `task pre-push`,
  `task full`, full unit suite and `openspec validate --all`, with no failed command hidden
- **AND** covered tiers are labelled with the covering run and have no invented exit code or duration
- **AND** diagnostic measurement is reported when explicitly run or separately required

#### Scenario: Measurement is not a routine second run

- **WHEN** a contributor needs evidence for the DevBase skill on an unchanged verified candidate
- **THEN** the contributor uses the existing command results without invoking dev:measure solely to time them
- **AND** a separately required measurement, consumer verification or CI job remains required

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

- **WHEN** profiles, catalog, manifest schema, license pack, gates and optional-pack behavior are inspected after the
  change
- **THEN** no profile/component/catalog/tool-pin addition is made for the skill, all existing required checks and
  `full` remain mapped, and the license pack and base-source contracts remain unchanged

### Requirement: Agents reuse current verification evidence

The skill MUST distinguish targeted iteration, mandatory final gates and diagnostic measurement.

#### Scenario: Review of unchanged inputs

- **WHEN** authoritative final results exist for the same synced revision, tree and environment
- **THEN** agents cite them during review and rerun affected checks when evidence becomes stale

### Requirement: Existing consumer update workflow

The official skill MUST describe a permission-bound update from the recorded revision to a reviewed
sync target and distinguish focused checks from final acceptance.

#### Scenario: Coordinated update

- **WHEN** updating an existing consumer
- **THEN** verify both sources, shared worktrees, sync and setup, reproduce regressions, run required
  gates once on final inputs and report centralized fixes and agent costs without line counts

### Requirement: Independent evidence precedes pin promotion

The skill MUST require independent regression results and authorization before
advancing the live manifest or CI pins. It MUST explain physical links, stock
template variants, safe WIP transfer and writable ignored paths.

#### Scenario: Pending regression

- **WHEN** any owner has an unresolved result despite a successful dry run
- **THEN** the update stays in an independent clone and live pins remain frozen
