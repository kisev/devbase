# tauri Specification

## Purpose

Defines the Tauri 2 Rust GUI bootstrap template pack: the default Rust GUI starter over the shared renderer and common
skeleton, the `core`/`ci`/`rust`/`typescript` profile composition, `.bootstrap.toml` Rust-agent metadata, materialized
managed CI workflows for the project-owned caller, the minimal TypeScript + Vite frontend on pinned Node LTS and npm,
the Tauri 2 Rust workspace/configuration/capabilities/icons, canonical permissive pins with unchanged fail-closed
license policy, Rune-future-only and no-Electron/no-Bun boundaries, offline tests and bilingual docs/baseline evidence.

## Requirements

### Requirement: Tauri 2 Rust GUI template is the default GUI bootstrap over shared skeleton and profiles

DevBase MUST ship `templates/bootstrap/tauri-rust-gui/` rendered by `scripts/bootstrap.py` with `_common` and existing
`core`/`ci`/`rust`/`typescript` profile contracts. The template MUST declare `.bootstrap.toml`
(`schema_version = 1`, `agent = "rust"`) to compose `AGENTS.md` from core and Rust rules without materializing metadata,
and MUST NOT define `AGENTS.md`. Tauri 2 MUST be the default Rust GUI stack, Electron MUST NOT be included, and Rune MUST
be future-only with no implementation.

#### Scenario: Renderer produces a complete Tauri 2 project offline

- **WHEN** the bootstrap renderer renders `tauri-rust-gui` into a temporary project with the project name, holder,
  year and local DevBase source arguments offline
- **THEN** the rendered project contains the common skeleton, Tauri 2 Rust workspace under `src-tauri/`, minimal
  TypeScript + Vite frontend, `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml`, `mise.toml`, `AGENTS.md`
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

The template MUST select `core`, `ci`, `rust` and `typescript` without a local source and retain license holder/year
and overrides. Map every selected check under `[profile_checks]` to mandatory `full`, CI tasks to all tiers
and `required`, and the advisory license task to `pre-push` and `full` only. Taskfile, mise and CI workflows MUST
align. Sync and check MUST pass offline with schema v3 provenance.

#### Scenario: Config selects profiles and license placeholders without spdx

- **WHEN** rendered `.devbase/config.toml` is inspected
- **THEN** profiles are `["core", "ci", "rust", "typescript"]`, `source` is absent,
  `[license]` has `copyright_holder`/`copyright_year` only with no `spdx`, and project overrides remain present
- **AND** the remote Task include supports initial `dev:setup` with a reviewed full target commit
- **AND** new templates no longer configure license allow or deny tables

#### Scenario: Selected component checks map under profile_checks and full

- **WHEN** rendered `.devbase/gates.toml` is inspected
- **THEN** `[profile_checks]` maps `core.sync-check`, `core.prek-validate`, `core.license-policy`, `ci.actionlint`,
  `ci.zizmor`, `rust.rustfmt`, `rust.clippy`, `rust.nextest`, `rust.deny`, `typescript.oxlint`,
  `typescript.oxfmt-format`, `typescript.tsc` and `typescript.vitest` to tasks in `full`, every required task appears in
  `full`, and `core.license-policy` has no hook

#### Scenario: Gates and taskfile match selected profiles without stale contracts

- **WHEN** the template gates/Taskfile/mise are parsed and compared with the selected profile checks
- **THEN** every selected check maps to a task in `full`, `ci.actionlint`/`ci.zizmor` tasks appear in
  `required`/`fast`/`pre-push`/`full`, `dev:check-core-license-policy` is absent from `fast` and present in
  `pre-push`/`full`, no `license-policy` hook or `core.secrets`/`core.vulnerabilities` task exists, actionlint/zizmor
  pins match canonical versions, and the template claims no `spdx` field or legacy manifest schema

#### Scenario: Rendered project syncs and checks offline with schema v3 provenance

- **WHEN** the rendered project runs `dev:sync`, repeated `dev:sync`, `dev:check`, gates validation and sync dry-run
  against the local checkout with network disabled
- **THEN** the first sync materializes only selected core/ci/rust/typescript managed files including managed
  `devbase-*.yml` workflows and the setup action plus a `schema_version = 3` manifest with `base_source` exact commit
  and `base_fingerprint`, repeated sync reports `No changes`, check and gates pass, dry-run leaves files unchanged,
  generated tasks/hooks cover only selected components, and project-owned files (including `.github/workflows/ci.yml`)
  remain unchanged

### Requirement: Minimal TypeScript and Vite frontend uses pinned Node LTS and npm

The minimal Vite frontend MUST pin exact development dependencies, Node/npm engines and scripts without
runtime, Bun, Electron or VitePress dependencies. It MUST provide strict TypeScript, Vite on `127.0.0.1:1420`
with `strictPort` and `dist`, and a Vitest greeting test. The advisory audit MUST include the npm graph
and identify missing coverage without blocking the template.

#### Scenario: Template files

- **WHEN** the Tauri template is inspected
- **THEN** it includes `package.json.tmpl`, `package-lock.json`, `tsconfig.json.tmpl`, `vite.config.ts.tmpl`,
  `index.html.tmpl`, `src/main.ts.tmpl` and `src/main.test.ts.tmpl`

#### Scenario: Package pins and lockfile are exact, Node/npm default and Bun-free

- **WHEN** rendered `package.json` and `package-lock.json` are parsed
- **THEN** devDependencies and lockfile root/package versions match the exact pins, `engines.node` is `26.15.1`, `npm`
  is declared, `type` is `module`, `private` is true, scripts match the expected commands, and no `bun` or `electron`
  key, dependency, script or lockfile exists

#### Scenario: Package scripts and lockfile pins are complete

- **WHEN** rendered `package.json` and `package-lock.json` are inspected
- **THEN** `lockfileVersion` is 3; devDependencies pin `@tauri-apps/cli` `2.13.1`, `oxfmt` `0.84.0`, `oxlint` `1.99.0`,
  `typescript` `7.1.2`, `vite` `7.3.8` and `vitest` `5.1.2`; scripts expose
  `dev`/`build`/`preview`/`lint`/`format`/`format:check`/`typecheck`/`test`/`check`/`tauri`; runtime dependencies are
  absent; and `engines.node` is `26.15.1` with an npm engine declaration

#### Scenario: TypeScript/Vite skeleton is strict and testable offline

- **WHEN** rendered `tsconfig.json`, `vite.config.ts`, `index.html`, `src/main.ts` and `src/main.test.ts` are inspected
- **THEN** strict/noEmit/noUncheckedIndexedAccess/isolatedModules/verbatimModuleSyntax/DOM compiler settings, Vite
  host/port/strictPort/outDir settings, rendered project title and module entry, exported `greeting` with DOM guard and
  Vitest import/expect assertions are present, without requiring `npm install` or network access in unit tests

#### Scenario: Fresh frontend passes

- **WHEN** the generated frontend is installed with `npm ci`
- **THEN** `npm test` and `npm run build` succeed and the offline pack accepts all locked npm platforms

### Requirement: Tauri 2 Rust backend configuration capabilities and icons are complete

The template MUST provide a root Cargo workspace (`resolver = "2"`, member `src-tauri`), `src-tauri/Cargo.toml`,
`tauri_app_lib` and Tauri 2-line `tauri`/`tauri-build` constraints, build/main/lib entrypoints, and `tauri.conf.json.tmpl`
using the Tauri 2 schema with rendered product metadata, dev/build hooks, window and bundle icons. Capabilities MUST deny
by default, icons MUST be README-only, and `.gitignore`, nextest and bans/sources-only `deny.toml` MUST exist.

#### Scenario: Tauri 2 configuration and capability JSON parse with expected markers

- **WHEN** rendered `Cargo.toml`, `src-tauri/Cargo.toml`, `src-tauri/tauri.conf.json` and
  `src-tauri/capabilities/default.json` are parsed
- **THEN** workspace membership, package/library metadata, Tauri 2-line `tauri`/`tauri-build` version constraints,
  Tauri 2 schema, product name, build commands/URLs/frontendDist, `withGlobalTauri = false`, window title/label, bundle
  icon list, capability identifier/windows/permissions and desktop schema are present and no Rune/Electron dependency or
  key exists

#### Scenario: Tauri configuration and capability details match the schema

- **WHEN** rendered `src-tauri/tauri.conf.json` and `src-tauri/capabilities/default.json` are inspected
- **THEN** config uses schema `https://schema.tauri.app/config/2`, rendered product name/identifier, `npm run dev`/`build`
  hooks, `devUrl = "http://127.0.0.1:1420"`, `frontendDist = "../dist"`, `withGlobalTauri = false`, a `main` window and
  bundle icons; capability uses the desktop schema, identifier `default`, windows `["main"]` and permissions
  `["core:default"]` only

#### Scenario: Rust workspace entrypoints and support files are complete

- **WHEN** rendered root `Cargo.toml`, `src-tauri/Cargo.toml`, `build.rs`, `main.rs`, `lib.rs`, `.gitignore`,
  `.config/nextest.toml` and `deny.toml` are inspected
- **THEN** the workspace uses resolver 2 with member `src-tauri`; package metadata renders the project name;
  `tauri_app_lib` declares `cdylib`/`rlib`/`staticlib`; `tauri`/`tauri-build` constrain the Tauri 2 line
  (`2.13.1`/`2.8.1`) using Cargo version constraints rather than exact syntax, with resolved versions recorded when
  Cargo resolution/build runs and any environment limitation stated honestly; `build.rs` calls
  `tauri_build::build()`; `main.rs` calls `tauri_app_lib::run()` with the Windows subsystem attribute; `lib.rs` uses
  `Builder::default()`, `generate_context!()`, a `greeting` function and a `#[cfg(test)]` unit test; `.gitignore`,
  `.config/nextest.toml` and bans/sources-only `deny.toml` exist

#### Scenario: Icons are placeholder-free and signing material stays out of the repository

- **WHEN** `src-tauri/icons/` and documentation are inspected
- **THEN** only `README.md` exists in the icons directory with `tauri -- icon` generation instructions and expected icon
  file names, no binary placeholder icons are committed, and signing guidance references environment variables or CI
  secrets without any secret values or keys

### Requirement: Tool pins are exact permissive and Tauri crate constraints stay on the Tauri 2 line

DevBase MUST add canonical pin `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT, npm backend) to `core/tools.toml`
and mirror it in `mise.toml`, toolchain tests and template `mise.toml`, without Bun, Electron or VitePress pins. Tauri
crate constraints MUST stay on the Tauri 2 major line with permissive licenses and clean-install/metadata verification.
After the 0.3.0 baseline unsupported manifests MUST be advisory.

#### Scenario: Canonical and template pins match and are Bun/Electron/VitePress-free

- **WHEN** `core/tools.toml`, `mise.toml`, `tests/test_toolchain.py` and the template `mise.toml` are inspected
- **THEN** `"npm:@tauri-apps/cli" = "2.13.1"` is present consistently with binary `tauri`, existing canonical pins
  including actionlint `1.7.12` and zizmor `1.33.1` match, no `bun`/Electron/VitePress pin is added, and the template
  pins parse as TOML

#### Scenario: Template mise mirrors all canonical pins

- **WHEN** template `mise.toml` is inspected
- **THEN** it pins `"npm:@tauri-apps/cli" = "2.13.1"` alongside canonical `task`, `prek`, `python`, `gitleaks`,
  `trivy`, `aqua:rhysd/actionlint`, `aqua:zizmorcore/zizmor`, `node`, `rust`, `cargo-nextest`, `cargo-deny`,
  `npm:oxlint`, `npm:oxfmt`, `npm:typescript` and `npm:vitest` pins and contains no `bun`, Electron or VitePress key

#### Scenario: License policy remains authoritative and Bun manifests fail closed

The scenario name identifies the retired 0.3.0 behavior. The current audit is advisory.

- **WHEN** migrating a 0.3.0 template that blocked on an unsupported Bun manifest
- **THEN** the project uses the synced audit and `dev:check-core-license-policy` remains
  only in `pre-push`/`full` with no hook, `bun.lock`/`bun.lockb`/lockfile-less `package.json` produce warnings, and
  `deny.toml` contains only `bans`/`sources` without license or advisory rules

### Requirement: README and bilingual docs guide Tauri 2 with Rune future-only and Bun caveat

The template README and EN/RU docs with language-switch links MUST document Tauri 2 as default Rust GUI, Rune as
future-only without implementation, no Electron, the `core`/`ci`/`rust`/`typescript` selection and Rust-agent metadata,
build/dev and quick-start sync order, managed CI/setup and capabilities/icons/signing guidance, gates, license policy and
agent inheritance. Docs MUST describe Bun only as optional user-installed with the `NOASSERTION`/LGPL caveat and no
dependency/lockfile/pin.

#### Scenario: Both locales document Tauri 2 guidance and boundaries

- **WHEN** a reader opens the English and Russian bootstrap reference/how-to and toolchain reference pages
- **THEN** both locales contain equivalent Tauri 2 guidance, Rune future-only and no-Electron/no-Rune-implementation
  statements, Node LTS/npm default and Bun optional caveat, Tauri CLI pin and Tauri 2-line crate constraints/license
  notes, signing/icon
  guidance, gate/license-policy placement, agent inheritance, and language-switch/local links resolve

#### Scenario: README and docs cover quick start CI capabilities icons signing and gates

- **WHEN** rendered README and EN/RU pages are inspected
- **THEN** they document `core`/`ci`/`rust`/`typescript`, `.bootstrap.toml` Rust-agent metadata, Tauri build/dev commands,
  an explicit initial local source sync before `task dev:sync` in the quick start, managed CI workflows with third-party
  action SHA pinning and local `./` references, deny-by-default capabilities, icon generation instructions, signing-key
  environment variables, `full` gates and `core.license-policy` advisory placement, Rust/TypeScript profile guidance and
  agent inheritance from core + Rust; Bun is described only as optional user-installed with the `NOASSERTION` plus
  statically linked LGPL components caveat (no project/JavaScriptCore/WebKit wording) and no template dependency, lockfile
  support or pin

#### Scenario: Docs avoid false Tauri and Rune claims

- **WHEN** rendered docs and agent guidance are inspected
- **THEN** no claim states Rune is implemented, Electron is included, VitePress belongs to the Tauri template, a Tauri
  `greeting` command exists, `tauri`/`tauri-build` use exact Cargo resolution syntax, or `core.license-policy` runs in
  `fast` or hooks

#### Scenario: Docs tests reject stale claims and enforce equivalence

- **WHEN** `tests/test_docs_examples.py` runs offline
- **THEN** it verifies EN/RU fenced-block parity, language-switch links, Tauri 2/Rune/Node/npm/Bun caveat/license/gate
  needles, absence of stale Bun default/Bun pin/Bun lockfile support/Rune implementation/Electron/default docs-site
  claims, and no secret material or unresolved placeholders

### Requirement: Offline Tauri bootstrap tests cover rendering markers fixtures and agent inheritance

DevBase MUST add `tests/test_bootstrap_tauri.py` using only the Python standard library and offline execution with stdlib
YAML structural checks and no environment-dependent skips. It MUST verify template files and metadata, placeholders and
secrets, deterministic rendering, Tauri 2 markers, package/lock pins and Node/npm defaults, no Rune/Electron/icon
placeholders, Rust/TypeScript/CI markers, README quick-start sync order, offline fixtures and core+Rust agent inheritance.

#### Scenario: Suite stays standard-library and offline-only

- **WHEN** `tests/test_bootstrap_tauri.py` and its test environment are inspected
- **THEN** it uses only the Python standard library and stdlib YAML structural checks without optional `yq` skips,
  requires no network installs, uses unreachable proxies, creates no secrets, and covers package/lock pins, Node/npm
  defaults, no binary icon placeholders and schema v3 provenance

#### Scenario: Test suite renders and checks the template offline

- **WHEN** `python3 -m unittest tests.test_bootstrap_tauri -v` runs with no network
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

### Requirement: Baseline evidence is recorded in both locales

Both baseline pages (`docs/en` and `docs/ru`) MUST record equivalent language-linked commands, exit codes and durations
for Tauri template toolchain and crate metadata verification (resolved versions when Cargo resolution/build runs;
otherwise record the limitation), offline tests, sync/check/gates/dry-run fixture, task tiers and final suite. Failures
MUST NOT be hidden; advisory verify MUST be recorded before archive with CRITICAL findings fixed.

#### Scenario: Baselines include required task and verify evidence

- **WHEN** both baseline pages are inspected
- **THEN** they have language-switch links and equivalent EN/RU content; record clean isolated toolchain/binary starts
  for `npm:@tauri-apps/cli` `2.13.1`, actionlint/zizmor pins and Tauri 2-line crate metadata verification (resolved
  versions when Cargo resolution/build runs, otherwise `cargo metadata --no-deps` plus the recorded limitation); record
  `task dev:sync -- --dry-run`, `task dev:check`, `task fast`, `task pre-push`, `task full`,
  `task dev:measure`, full unit suite, docs/lint/format/type checks and `openspec validate --all`; and record the advisory
  `openspec-verify-change` result before archive with CRITICAL findings fixed without replacing required checks or
  authorizing commit/archive

#### Scenario: Both baselines prove executed Tauri template behavior

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record matching exact commands/exit codes/durations for Tauri CLI/crate install
  verification, offline template tests, fixture sync/check/gates/dry-run, task tiers, unit suite, docs checks and
  OpenSpec validation, with any failure recorded rather than hidden and with no secret material
