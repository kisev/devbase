# Spec Delta

## MODIFIED Requirements

### Requirement: Template selects current foundation profiles and preserves gate integrity

The template `.devbase/config.toml` MUST select `profiles = ["core", "ci", "rust", "typescript"]`, `source`, `[license]`
holder/year without `spdx` and project overrides. `.devbase/gates.toml` MUST map every selected check under
`[profile_checks]` to `full`, place CI tasks in `required`/`fast`/`pre-push`/`full`, keep `core.license-policy` in
`pre-push`/`full` only, and keep `full` mandatory. Taskfile/mise/CI workflows MUST align, and sync/check MUST pass offline
with schema v3 provenance.

#### Scenario: Config selects profiles and license placeholders without spdx

- **WHEN** rendered `.devbase/config.toml` is inspected
- **THEN** profiles are `["core", "ci", "rust", "typescript"]`, `source` is `@@DEVBASE_SOURCE@@`,
  `[license]` has `copyright_holder`/`copyright_year` only with no `spdx`, and project overrides remain present
- **AND** new templates no longer configure license allow or deny tables

#### Scenario: Selected component checks map under profile_checks and full

- **WHEN** rendered `.devbase/gates.toml` is inspected
- **THEN** `[profile_checks]` maps `core.sync-check`, `core.lefthook-validate`, `core.license-policy`, `ci.actionlint`,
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
- **THEN** it pins `"npm:@tauri-apps/cli" = "2.13.1"` alongside canonical `task`, `lefthook`, `python`, `gitleaks`,
  `trivy`, `aqua:rhysd/actionlint`, `aqua:zizmorcore/zizmor`, `node`, `rust`, `cargo-nextest`, `cargo-deny`,
  `npm:oxlint`, `npm:oxfmt`, `npm:typescript` and `npm:vitest` pins and contains no `bun`, Electron or VitePress key

#### Scenario: License policy remains authoritative and Bun manifests fail closed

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
