# Spec Delta

## MODIFIED Requirements

### Requirement: Tauri 2 Rust GUI template is the default GUI bootstrap over shared skeleton and profiles

DevBase MUST ship `templates/bootstrap/tauri-rust-gui/` rendered by `scripts/bootstrap.py` with `_common` and existing
`core`/`ci`/`rust`/`typescript` profile contracts. The template MUST declare `.bootstrap.toml`
(`schema_version = 1`, `agent = "rust"`) to compose `AGENTS.md` from core and Rust rules without materializing metadata,
and MUST NOT define `AGENTS.md`. Tauri 2 MUST be the default Rust GUI stack, Electron MUST NOT be included,
and Rune MUST
be future-only with no implementation.

#### Scenario: Renderer produces a complete Tauri 2 project offline

- **WHEN** the bootstrap renderer renders `tauri-rust-gui` into a temporary project with the project name, holder,
  year and local DevBase source arguments offline
- **THEN** the rendered project contains the common skeleton, Tauri 2 Rust workspace under `src-tauri/`, minimal
  TypeScript + Vite frontend, `taskfile.yml`, `.pre-commit-config.yaml`, `mise.toml`, `AGENTS.md`
  and bilingual docs indexes, `.bootstrap.toml` is absent from the output, and no unresolved `@@...@@` placeholders or
  `.tmpl` destination names remain

#### Scenario: Template inherits Rust agent guidance without a separate Tauri agent

- **WHEN** the rendered `AGENTS.md` and template metadata are inspected
- **THEN** `.bootstrap.toml` contains `schema_version = 1` and `agent = "rust"`, the rendered `AGENTS.md` contains the
  core DevBase agent rules followed by the Rust agent rules, the template tree has no `AGENTS.md` or Tauri-specific
  agent file, and the Rust rules preserve `cargo nextest run`, cargo-deny bans/sources and authoritative
  `core.license-policy` guidance

#### Scenario: Rune is future-only and Electron is absent

- **WHEN** the template tree and rendered project are scanned
- **THEN** no Rune crate, file, script or dependency exists, Rune appears only in README/docs as a future stack to
  revisit later, no Electron dependency/config/file exists, and non-documentation template files contain no Rune or
  Electron implementation references

#### Scenario: Tauri template reuses existing profiles without new catalog entries

- **WHEN** profiles, components, catalog, checks, hooks and workflow templates are inspected after adding Tauri
- **THEN** `templates/bootstrap/tauri-rust-gui/` renders through `scripts/bootstrap.py` with `_common` and existing
  `core`, `ci`, `rust`, `typescript` profiles, and no new profile, component, catalog entry, check, hook or workflow
  template exists for Tauri

### Requirement: Template selects current foundation profiles and preserves gate integrity

The root Taskfile MUST select core, CI, Rust and TypeScript, preserve license holder/year and project overrides,
map every selected check to `full`, place CI tasks in `fast`/`pre-push`/`full`, keep `core.license-policy` in
`pre-push`/`full` only, and keep `full` mandatory. Taskfile/mise/CI workflows MUST align, and sync/check MUST
pass offline
with the reviewed source pin.

#### Scenario: Config selects profiles and license placeholders without spdx

- **WHEN** rendered Taskfile selection is inspected
- **THEN** profiles are `["core", "ci", "rust", "typescript"]`, the Task include is pinned,
  the Taskfile supplies the license holder and year with no `spdx`, and project overrides remain present
- **AND** new templates no longer configure license allow or deny tables

#### Scenario: Selected component checks map under profile_checks and full

- **WHEN** rendered Taskfile tiers is inspected
- **THEN** the Taskfile maps `core.sync-check`, `core.prek-validate`, `core.license-policy`, `ci.actionlint`,
  `ci.zizmor`, `rust.rustfmt`, `rust.clippy`, `rust.nextest`, `rust.deny`, `typescript.oxlint`,
  `typescript.oxfmt-format`, `typescript.tsc` and `typescript.vitest` to tasks in `full`, every required task appears in
  `full`, and `core.license-policy` has no hook

#### Scenario: Gates and taskfile match selected profiles without stale contracts

- **WHEN** the template gates/Taskfile/mise are parsed and compared with the selected profile checks
- **THEN** every selected check maps to a task in `full`, `ci.actionlint`/`ci.zizmor` tasks appear in
  `fast`/`pre-push`/`full`, `dev:check-core-license-policy` is absent from `fast` and present in
  `pre-push`/`full`, no `license-policy` hook or `core.secrets`/`core.vulnerabilities` task exists, actionlint/zizmor
  pins match canonical versions, and the template claims no `spdx` field or legacy manifest schema

#### Scenario: Rendered project syncs and checks offline with schema v3 provenance

- **WHEN** the rendered project runs `dev:sync`, repeated `dev:sync`, `dev:check`, gates validation and sync dry-run
  against the local checkout with network disabled
- **THEN** the first sync materializes only selected core/ci/rust/typescript managed files including managed
  `devbase-*.yml` workflows and the setup action without a delivery manifest,
  repeated setup preserves project customizations, check and gates pass, dry-run leaves files unchanged,
  generated tasks/hooks cover only selected components, and project-owned files (including `.github/workflows/ci.yml`)
  remain unchanged

### Requirement: Offline Tauri bootstrap tests cover rendering markers fixtures and agent inheritance

DevBase MUST run `tests/test_bootstrap_tauri.py` offline with pytest and standard-library
YAML structural checks and no environment-dependent skips. It MUST verify template files and metadata, placeholders and
secrets, deterministic rendering, Tauri 2 markers, package/lock pins and Node/npm defaults, no Rune/Electron/icon
placeholders, Rust/TypeScript/CI markers, README quick-start sync order, offline fixtures and core+Rust agent inheritance.

#### Scenario: Suite stays standard-library and offline-only

- **WHEN** `tests/test_bootstrap_tauri.py` and its test environment are inspected
- **THEN** pytest exercises standard-library rendering and YAML structural checks without optional `yq` skips,
  requires no network installs, uses unreachable proxies, creates no secrets, and covers package/lock pins, Node/npm
  defaults, no binary icon placeholders and the reviewed Taskfile source pin

#### Scenario: Test suite renders and checks the template offline

- **WHEN** `uv run --locked --offline pytest tests/test_bootstrap_tauri.py` runs with no network
- **THEN** all tests pass, covering template files and `.bootstrap.toml` metadata, allowed/rendered placeholders,
  secret patterns, deterministic render snapshots, quick-start command order and offline initial source sync,
  Tauri/package/config JSON/TOML/YAML structural markers, CI checks/pins/managed workflows, no
  Rune/Electron/Bun defaults, isolated sync/check/gates/dry-run fixture and agent inheritance without npm/cargo network
  operations

#### Scenario: Placeholder secret or stale-contract regression fails the tests

- **WHEN** a template file contains an unknown/unresolved placeholder, secret pattern, Rune implementation marker,
  Electron dependency, Bun default, `spdx` requirement, legacy schema v2 expectation, license-policy in `fast`/hook, a
  missing CI/gate mapping, missing quick-start initial source sync or stale `greeting command`/placeholder-icon/
  JavaScriptCore wording
- **THEN** `tests/test_bootstrap_tauri.py` fails non-zero naming the offending file/assertion
