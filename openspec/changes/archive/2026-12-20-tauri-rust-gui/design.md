# Design

## Context

DevBase composes projects from additive profiles over a centralized Python catalog in `scripts/devbase.py`
(`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`). Check contracts live in `stacks/<profile>/checks.toml`,
hooks in `templates/hooks/<component>.yml`, canonical pins in `core/tools.toml` mirrored in `mise.toml`, and manifests
use `schema_version = 3` with `base_source` (`url` plus exact full commit), content `base_fingerprint` and diagnostic
`base_revision`. License logic is isolated in the standalone `packs/licenses/` pack: `core.license` renders a fixed MIT
`LICENSE` from `[license] copyright_holder`/`copyright_year` without any `spdx` field, and `core.license-policy` runs
`dev:check-core-license-policy` only in `pre-push`/`full` with no hook. `stacks/typescript` and the expanded Rust/Go
profiles are owned by the separate `stack-expansion` change; the optional `ci` profile, `ci.actionlint`, `ci.zizmor`,
`ci.github` managed workflows and setup action are owned by `ci-pack`; Node LTS `22.24.0` with `npm` is the pinned
default and Bun is never pinned, with `bun.lock`/`bun.lockb` fail-closed in license policy.

The bootstrap renderer `scripts/bootstrap.py`, the shared skeleton `templates/bootstrap/_common/**`, agent templates
`templates/agents/{core,rust,...}.md`, base templates (`python`, `typescript`, `rust`, `go`, `docs-site`) and the
bootstrap reference/how-to pages are owned by separate bootstrap changes. This change is the focused optional
`tauri-rust-gui` template pack and consumes that renderer/skeleton and the Rust/TypeScript profile contracts. The old WIP
template carried stale contracts (declarative manifests, `[license] spdx`, `schema_version = 2`, `core.license-policy`
in `fast`, `core.secrets`/`core.vulnerabilities`, a Bun pin, a VitePress pin in core and a wrong license CLI command);
this design adapts to the current foundation without copying those artifacts.

## Decisions

### D1. Template-only pack over the shared renderer and common skeleton

The change adds only `templates/bootstrap/tauri-rust-gui/**` and its README, plus `tests/test_bootstrap_tauri.py` and
documentation/baseline updates. It does not edit `scripts/bootstrap.py`, `templates/bootstrap/_common/**`,
`templates/agents/**` or any bootstrap base template. The renderer discovers `tauri-rust-gui`, merges the common
skeleton with the template tree (template overrides common files where needed), renders the supported placeholders
`@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and `@@DEVBASE_SOURCE@@`, strips `.tmpl` suffixes and
composes `AGENTS.md` from `templates/agents/core.md` and `templates/agents/rust.md`. The template tree MUST NOT define
`AGENTS.md`; the template has no dedicated Tauri agent file and inherits the Rust agent guidance.

The template overrides the common skeleton's `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` and
`mise.toml` to select `profiles = ["core", "ci", "rust", "typescript"]`, declare project tasks and pins, and preserve
the common `lefthook.yml`, bilingual docs indexes and project-owned CI caller. The template declares
`.bootstrap.toml` metadata (`schema_version = 1`, `agent = "rust"`) so the renderer composes core plus Rust agent rules
without a dedicated Tauri agent file; the metadata file is never materialized into the rendered project. The template
writes `source = "@@DEVBASE_SOURCE@@"` in `.devbase/config.toml` so the rendered project syncs offline against the
local DevBase checkout; the rendered manifest uses `schema_version = 3` with exact `base_source` commit and
`base_fingerprint` from that checkout.

Dependencies: the bootstrap renderer/common skeleton change MUST land before implementation, `stack-expansion` MUST
provide the Rust and TypeScript profile checks, hooks, artifacts and pins consumed by the template, and `ci-pack` MUST
provide the `ci` profile, `ci.actionlint`/`ci.zizmor` checks, `ci.github` managed workflows and setup action. Selecting
`ci` makes sync materialize `.github/workflows/devbase-fast.yml`, `devbase-pre-push.yml`, `devbase-full.yml`,
`devbase-security.yml`, `devbase-docs-site.yml` and `.github/actions/devbase-setup/action.yml`, so the project-owned
`.github/workflows/ci.yml` caller references existing local reusable workflows. This change is separate from the
bootstrap base-template change and adds no profile, component, catalog entry, check, workflow template or hook.

### D2. Tauri 2 is the default Rust GUI stack; Rune is future-only and Electron is excluded

The template is the default Rust GUI starter and uses Tauri 2 (`src-tauri/` crate, Tauri 2-line crate version
constraints `tauri` `2.13.1` and `tauri-build` `2.8.1`, `$schema` `https://schema.tauri.app/config/2`, Tauri 2
capabilities schema) with a minimal TypeScript + Vite frontend. No Electron dependency, file, script or configuration
is included. Rune is mentioned only in the README and bilingual docs as a future stack to revisit later in a separate
reviewed change; the template and rendered project contain no Rune crates, files, scripts, dependencies or
implementation markers, and tests reject Rune implementation references outside the documented future-only note. The
frontend framework choice stays open; start with the minimal vanilla TypeScript + Vite app.

### D3. Node LTS 22.24.0 with npm is pinned/default; Bun is optional and unpinned

The frontend uses existing `node = "22.24.0"` and `npm` as the pinned default runtime/package manager, with
`package.json` `engines.node = "22.24.0"`, an npm engine range, `package-lock.json` lockfile v3 and `npm ci`/`npm run`
scripts. No `bun.lock`, `bun.lockb`, Bun script, Bun dependency or Bun tool pin is added. No VitePress dependency or pin
is added either: VitePress `1.6.4` and the docs-site template belong to the separate docs-site change. Bun is documented
only as optional and user-installed with the license caveat (`NOASSERTION` and statically linked LGPL components, outside
the permissive-only pinned toolchain); license policy remains unchanged and Bun manifests stay fail-closed.

Exact frontend pins (all permissive/allow-tier): `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT), `vite` `8.4.4` (MIT),
`typescript` `7.1.2` (Apache-2.0), `vitest` `5.1.2` (MIT), `oxlint` `1.95.0` (MIT) and `oxfmt` `0.80.0` (MIT). The
template `mise.toml` mirrors canonical pins (`task`, `lefthook`, `python`, `gitleaks`, `trivy`,
`aqua:rhysd/actionlint`, `aqua:zizmorcore/zizmor`, `node`, `rust`, `cargo-nextest`, `cargo-deny`, `npm:oxlint`,
`npm:oxfmt`, `npm:typescript`, `npm:vitest`) plus `"npm:@tauri-apps/cli" = "2.13.1"`; no Bun/Electron/VitePress pin
is present.

### D4. Tauri 2 Rust workspace, configuration, capabilities and icons

- Root `Cargo.toml`: project-owned workspace (`resolver = "2"`, `members = ["src-tauri"]`) so the Rust profile checks run
  from the project root while the Tauri crate lives in `src-tauri/`.
- `src-tauri/Cargo.toml`: project-owned package rendered from the project name, version `0.1.0`, edition `2021`,
  `rust-version = "1.88"`, `license = "MIT"`, `publish = false`; library `tauri_app_lib` with
  `crate-type = ["cdylib", "rlib", "staticlib"]`; Tauri 2-line crate version constraints `tauri = "2.13.1"` and
  `tauri-build = "2.8.1"` (Apache-2.0 OR MIT) pinned on the Tauri 2 line, not exact Cargo resolution syntax; Cargo
  resolves exact versions through `Cargo.lock`, verified for clean install/metadata and binary start before baseline
  acceptance. No Rune or Electron dependencies.
- `src-tauri/build.rs`: `tauri_build::build()`. `src-tauri/src/main.rs`: minimal entry calling `tauri_app_lib::run()` with
  the Windows subsystem attribute. `src-tauri/src/lib.rs`: `tauri::Builder::default()` with `tauri::generate_context!()`,
  a small `greeting` function and `#[cfg(test)]` unit test.
- `src-tauri/tauri.conf.json.tmpl`: Tauri 2 schema, rendered `productName`, `version = "0.1.0"`, `identifier` containing
  the project name, `build.beforeDevCommand = "npm run dev"`, `devUrl = "http://127.0.0.1:1420"`,
  `beforeBuildCommand = "npm run build"`, `frontendDist = "../dist"`, `app.withGlobalTauri = false`, `main` window title
  rendered from project name, `security.csp = null`, and bundle icons listing generated icon paths.
- `src-tauri/capabilities/default.json`: identifier `default`, windows `["main"]`, permissions `["core:default"]` and the
  Tauri 2 desktop capability schema; capabilities are deny-by-default and permissions are added narrowly.
- `src-tauri/icons/README.md`: icon generation instructions directing generation from a project-owned square PNG with
  `npm run tauri -- icon path/to/app-icon.png` and listing expected generated files; no binary placeholder icon is
  committed. Signing keys stay outside the repository in environment variables (`TAURI_SIGNING_PRIVATE_KEY`,
  `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`) or CI secret stores; no secrets in files, docs, fixtures or tests.
- `.gitignore`: `node_modules/`, `dist/`, `coverage/`, `*.tsbuildinfo`, `target/`. `.config/nextest.toml`: project-owned
  nextest profile. `deny.toml`: matches the `rust.deny` managed output limited to `[bans]`/`[sources]` with no license or
  advisory rules; `core.license-policy` remains authoritative.

Frontend files: `package.json.tmpl` and `package-lock.json` carry exact devDependencies and scripts (`dev`, `build`,
`preview`, `lint`, `format`, `format:check`, `typecheck`, `test`, `check`, `tauri`), no runtime dependencies and no
Bun/Electron; `tsconfig.json.tmpl` enables strict/noEmit/noUncheckedIndexedAccess/isolatedModules/verbatimModuleSyntax
with DOM libs; `vite.config.ts.tmpl` uses host `127.0.0.1`, port `1420`, `strictPort: true`, output `dist`;
`index.html.tmpl` mounts `src/main.ts`; `src/main.ts.tmpl` exports `greeting` and guards DOM mounting;
`src/main.test.ts.tmpl` is a Vitest smoke test.

### D5. Canonical Tauri CLI pin and permissive-only evidence

Add `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT, npm backend) to `core/tools.toml`, mirror it in `mise.toml`,
add the binary mapping (`tauri`) and expected pin to `tests/test_toolchain.py`, and remove it from the
explicitly-absent tool list. No new profile or `[profile_tools]` entry is added because there is no Tauri profile; the pin
is a canonical template tool pin that the template `mise.toml` mirrors. No Bun, Electron or VitePress pin is added.
Clean installation and binary start of `npm:@tauri-apps/cli` `2.13.1` and Tauri 2-line crate metadata verification
(`cargo metadata --no-deps`, online/offline) are recorded in both baselines before completion; when a full Cargo
resolution/build is not run, the limitation is recorded explicitly rather than hidden. Unit tests never perform network
installs and never run `npm install` or `cargo fetch`.

### D6. Project config, gates, taskfile and offline sync/check fixture adapt to current foundation

Template `.devbase/config.toml.tmpl`: `profiles = ["core", "ci", "rust", "typescript"]`, `components = []`,
`exclude_components = []`, `source = "@@DEVBASE_SOURCE@@"`, `extensions = []`; `[license] copyright_holder` and
`copyright_year` only (no `spdx`); `[license.policy] allow = []`, `deny = []`; `[overrides]` exclude/excluded_tools and
`[overrides.paths]` for oxlint/oxfmt. The template selects `ci` for `ci.actionlint`, `ci.zizmor` and `ci.github`
managed workflows, but does not select `security` or `docs`; therefore no `core.secrets`, `core.vulnerabilities`,
`dev:check-security-*`, `govulncheck` or docs-site tasks appear, while managed `devbase-*.yml` workflows and
`.github/actions/devbase-setup/action.yml` are materialized by sync.

Template `.devbase/gates.toml.tmpl` maps exactly the selected profile checks:

| `[profile_checks]` key | Task | Tiers |
| --- | --- | --- |
| `core.sync-check` | `devbase-check` | `fast`, `pre-push`, `full` |
| `core.lefthook-validate` | `lefthook-validate` | `fast`, `pre-push`, `full` |
| `core.license-policy` | `dev:check-core-license-policy` | `pre-push`, `full` only |
| `ci.actionlint` | `dev:check-ci-actionlint` | `fast`, `pre-push`, `full` |
| `ci.zizmor` | `dev:check-ci-zizmor` | `fast`, `pre-push`, `full` |
| `rust.rustfmt` | `dev:check-rust-rustfmt` | `fast`, `pre-push`, `full` |
| `rust.clippy` | `dev:check-rust-clippy` | `pre-push`, `full` |
| `rust.nextest` | `dev:check-rust-nextest` | `pre-push`, `full` |
| `rust.deny` | `dev:check-rust-deny` | `pre-push`, `full` |
| `typescript.oxlint` | `dev:check-typescript-oxlint` | `fast`, `pre-push`, `full` |
| `typescript.oxfmt-format` | `dev:check-typescript-oxfmt-format` | `fast`, `pre-push`, `full` |
| `typescript.tsc` | `dev:check-typescript-tsc` | `fast`, `pre-push`, `full` |
| `typescript.vitest` | `dev:check-typescript-vitest` | `pre-push`, `full` |

`required` lists control and component tasks (`devbase-check`, `lefthook-validate`,
`dev:check-ci-actionlint`, `dev:check-ci-zizmor`, `test` and every generated selected component task including
`dev:check-core-license-policy`); every required task and every mapped task appears in `full`. `fast` excludes
`dev:check-core-license-policy` and all `pre-push`/`full`-only checks. `pre-push` and `full` include the license policy
task and project tests; `core.license-policy` has no hook. Template `taskfile.yml.tmpl` invokes the same tiers
(including `dev:check-ci-actionlint` and `dev:check-ci-zizmor` in `fast`) and includes
`test = npm test + cargo nextest run`, `dev = npm run tauri -- dev` and `build = npm run tauri -- build`. Template
`mise.toml.tmpl` carries no Bun/Electron/VitePress key and matches the canonical core/ci/rust/typescript pins plus
`"npm:@tauri-apps/cli" = "2.13.1"`.

An isolated sync/check fixture renders into a temporary directory and runs the local engine offline: first `dev:sync`
creates managed files (including `.github/workflows/devbase-*.yml` and `.github/actions/devbase-setup/action.yml`)
and a `schema_version = 3` manifest with `base_source` (public URL plus full checkout commit), `base_fingerprint` and
selected components (`core.*`, `ci.*`, `rust.*`, `typescript.*`); repeated sync reports `No changes`; `dev:check`
succeeds; gates validation passes; dry-run leaves snapshot unchanged; generated tasks/hooks match selected components
only; project-owned files (including `.github/workflows/ci.yml`) remain unchanged; `LICENSE` renders MIT with rendered
holder/year without `spdx`.

### D7. Offline tests, docs and baseline evidence

`tests/test_bootstrap_tauri.py` uses only the Python standard library (`unittest`, `subprocess`, `tempfile`, `tomllib`,
`json`, `re`) and runs with unreachable proxy environment variables, no network installs and no secrets. It covers:
template tree presence and non-emptiness; `.bootstrap.toml` metadata (`schema_version = 1`, `agent = "rust"`);
allowed placeholders only and no unresolved placeholders after render; secret pattern scan; icons directory contains
only README with generation instructions and no binary placeholders; deterministic render snapshots; Tauri 2 markers and
parsed `Cargo.toml`/`tauri.conf.json`/`capabilities/default.json` (Tauri 2-line crate version constraints, no claim of
exact Cargo resolution); `build.rs`, `main.rs` and `lib.rs` markers; package.json/package-lock pins, Node/npm engines
and scripts; no Bun/Electron/Rune implementation outside documented future-only README/docs; tsconfig/vite/index/main/test
markers; manifest/Rust workspace/nextest/deny boundary; `.devbase` config selecting `core`+`ci`+`rust`+`typescript`,
gates mapping all selected checks including `ci.actionlint`/`ci.zizmor` in `fast`/`pre-push`/`full` (license policy
absent from `fast`, no `core.secrets`/`core.vulnerabilities`), mise pins matching canonical including actionlint/zizmor,
stdlib YAML structural checks on taskfile/lefthook/CI caller; README quick-start command order and offline execution of
the documented explicit initial source sync before `task dev:sync`, icon generation wording, Bun
`NOASSERTION`/statically-linked-LGPL wording (no JavaScriptCore/WebKit or placeholder-claim wording), third-party
managed-workflow action SHA-pinning with local `./` references, and rejection of a "greeting command" claim; `AGENTS.md`
core-then-Rust inheritance with no separate Tauri agent; isolated sync/check/gates/dry-run fixture with materialized
managed CI workflows and unchanged project-owned CI caller.

Documentation task updates EN/RU bootstrap reference (`docs/en/reference/bootstrap.md`, `docs/ru/reference/bootstrap.md`),
bootstrap how-to (`docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`) and toolchain reference
(`docs/en/reference/toolchain.md`, `docs/ru/reference/toolchain.md`) with language-switch links and equivalent runnable
examples, plus `tests/test_docs_examples.py` assertions. Content covers Tauri 2 default, Rune future-only/no
implementation, no Electron, Node LTS `22.24.0` + `npm` default, Bun optional `NOASSERTION`/LGPL caveat and fail-closed
Bun manifests, Tauri CLI pin and Tauri 2-line crate constraints/licenses, capabilities/icons/signing secrets, gates
and license-policy
`pre-push`/`full` placement, agent inheritance, and boundaries for VitePress docs-site `1.6.4`, `ci-pack` and security.
The docs pages and docs test are serialized after the bootstrap base-template docs change that creates them.

Baseline task records exact commands, exit codes and durations in both `docs/en/reference/baseline.md` and
`docs/ru/reference/baseline.md` with language-switch links: clean toolchain install/binary starts for
`npm:@tauri-apps/cli 2.13.1` and Tauri crate clean fetch/metadata/build verification, `tests.test_bootstrap_tauri`,
isolated fixture sync/check/gates/dry-run, `task dev:sync -- --dry-run`, `task dev:check`, `task fast`, `task pre-push`,
`task full`, `task dev:measure`, full unit suite, docs checks and `openspec validate --all`. Failures are never hidden;
advisory `openspec-verify-change` (`opsx verify`) result is recorded before archive with CRITICAL findings fixed. Verify
does not replace required checks or authorize commit/archive.

### D8. Rejected alternatives

- **Putting the Tauri template in the bootstrap base-template change or copying base templates**: rejected to keep the
  Tauri GUI pack separate and avoid duplicating renderer/common skeleton/pins/pages ownership. The template depends on
  the shared renderer/skeleton and only owns the Tauri tree.
- **Adding a new `tauri` profile/component or declarative `profile.toml`**: rejected; existing `core`, `rust` and
  `typescript` profiles plus centralized catalog already cover checks, gates, pins and hooks. No second catalog schema.
- **Electron or Bun defaults**: rejected; Tauri 2 is the settled default GUI shell and Node LTS/npm is the pinned default
  frontend toolchain. Bun is non-permissive and not pinned; no Bun lockfile support is added.
- **Rune implementation now**: rejected; Rune is explicitly a future stack to revisit later only. No Rune crates, files,
  scripts or dependencies are shipped.
- **Carrying forward stale WIP contracts**: rejecting `[license] spdx`, schema v2 expectations,
  `core.license-policy` in `fast`, `core.secrets`/`core.vulnerabilities`, declarative manifests and the wrong license CLI
  command keeps the template aligned with the archived foundation/license/base-source specs and current
  `scripts/devbase.py`.
- **Network-dependent unit tests or installing npm/cargo in tests**: rejected; tests are offline stdlib rendering and
  local sync/check fixtures. Clean-install/binary-start evidence is recorded in baselines separately.
- **Weakening gates or removing selected checks from `full`**: rejected; all selected component checks stay mapped and
  present in `full`, `full` remains mandatory and `core.license-policy` stays `pre-push`/`full` only with no hook.
- **Pinning VitePress or adding docs-site/security features in Tauri template**: rejected; VitePress `1.6.4` belongs to
  the separate docs-site change and security checks to `security-pack`. The template consumes the existing `ci` profile
  from `ci-pack` (`ci.actionlint`, `ci.zizmor`, `ci.github` managed workflows) instead of defining new CI contracts.

## Risks and mitigations

- **Stale WIP rules leak into the template**: tests assert no `spdx` field required, no `core.secrets`/
  `core.vulnerabilities`, license policy absent from `fast`/hooks and present in `pre-push`/`full`, schema v3 manifest
  with `base_source`/fingerprint, and correct license CLI path.
- **Rune or Electron scaffolding slips in**: tests scan non-documentation template/rendered files for Rune/Electron and
  assert no Rune crate/file/script and no Electron dependency; README documents Rune as future-only and Electron as
  excluded.
- **Bun becomes a hidden default**: tests assert no Bun dependency/script/lockfile/pin in template and README/docs state
  only the optional `NOASSERTION` plus statically linked LGPL components caveat (no project/JavaScriptCore/WebKit
  wording); license pack tests remain unchanged with Bun manifests fail-closed.
- **Placeholder icons or secrets in template**: icons directory contains only README with generation instructions, tests
  scan for secret patterns and unresolved `@@...@@` tokens, and signing guidance uses environment variable names only.
- **Shared pin and docs conflicts with parallel changes**: canonical `core/tools.toml`/`mise.toml`/`tests/test_toolchain.py`
  additions are owned by task `1.1` and serialized after stack-expansion/`ci-pack` and with other active pin-touching
  packs; docs pages/tests are owned by task `1.2` after bootstrap base-template pages exist; baselines by task `1.3`.
  Template CI pins reuse canonical actionlint/zizmor pins owned by `ci-pack` rather than adding new ones.
- **Gate weakening or non-permissive pin**: template gates include every selected check in `full`, license-policy stays
  pre-push/full only, and all new pins are permissive with clean-install/binary-start evidence recorded in both baselines.
