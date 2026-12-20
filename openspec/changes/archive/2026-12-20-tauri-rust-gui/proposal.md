# Change: Tauri 2 Rust GUI bootstrap template

## Why

Consuming repositories need a default Rust desktop GUI starter that follows the current DevBase foundation: additive
`core`, `ci`, `rust` and `typescript` profiles over the centralized component catalog, `schema_version = 3` provenance,
the standalone `packs/licenses/` license pack, deterministic hooks and mandatory `full` gates. The bootstrap work-in-progress
mixed this template with stale contracts: declarative manifests, a removable `[license] spdx` field, `schema_version = 2`
fixtures, `core.license-policy` in `fast`, `core.secrets`/`core.vulnerabilities` tasks, a Bun pin, and a wrong license
CLI invocation. This change adapts the Tauri template to the current foundation as a focused optional pack, separate from
the bootstrap renderer/common skeleton and the bootstrap base templates.

## What Changes

- **Tauri 2 default Rust GUI template**: add `templates/bootstrap/tauri-rust-gui/` rendered by `scripts/bootstrap.py`
  with the shared common skeleton, `core` + `ci` + `rust` + `typescript` profiles, template metadata `.bootstrap.toml`
  (`schema_version = 1`, `agent = "rust"`, never materialized), and `AGENTS.md` composed from `templates/agents/core.md`
  plus `templates/agents/rust.md`. Tauri 2 is the default Rust GUI stack; no Electron dependency is included. Rune is
  documented only as a future stack to revisit later: no Rune crates, files, scripts, dependencies or implementation
  exist.
- **Minimal TypeScript + Vite frontend on Node LTS and npm**: add `package.json.tmpl`, `package-lock.json`,
  `tsconfig.json.tmpl`, `vite.config.ts.tmpl`, `index.html.tmpl`, `src/main.ts.tmpl` and `src/main.test.ts.tmpl` using
  Node LTS `22.24.0` + `npm` as the pinned/default runtime and package manager (no Bun, no Bun lockfile). Pin
  `@tauri-apps/cli` `2.13.1`, `oxfmt` `0.80.0`, `oxlint` `1.95.0`, `typescript` `7.1.2`, `vite` `8.4.4` and
  `vitest` `5.1.2`. VitePress `1.6.4` belongs to the separate docs-site change and is not a Tauri dependency.
- **Tauri 2 Rust backend and configuration**: add the Cargo workspace root `Cargo.toml`, `src-tauri/Cargo.toml` with
  Tauri 2-line crate version constraints `tauri` `2.13.1` and `tauri-build` `2.8.1` (pinned on the Tauri 2 line; Cargo
  resolves exact versions through `Cargo.lock`, not exact Cargo resolution syntax), `src-tauri/build.rs`,
  `src-tauri/src/main.rs`, `src-tauri/src/lib.rs`, `src-tauri/tauri.conf.json.tmpl` with the Tauri 2 schema and
  `npm run dev`/`npm run build` wiring, `src-tauri/capabilities/default.json` limited to `core:default` for the `main`
  window, `src-tauri/icons/README.md` icon generation instructions with no binary placeholder icons, `.gitignore`,
  `.config/nextest.toml` and the managed-equivalent `deny.toml` (bans/sources only, no license/advisory rules).
- **Project tooling, configuration and gates adapted to the current foundation**: add the template `mise.toml` with
  explicit permissive pins for `core`, `ci`, `rust` and `typescript` tools (including
  `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"`) and no Bun/Electron/VitePress pin,
  project `taskfile.yml` with `fast`/`pre-push`/`full`, `.devbase/config.toml` selecting
  `profiles = ["core", "ci", "rust", "typescript"]` with no `spdx` field, and `.devbase/gates.toml` mapping
  `ci.actionlint -> dev:check-ci-actionlint` and `ci.zizmor -> dev:check-ci-zizmor` plus every other selected component
  check under `[profile_checks]` into `required`/`fast`/`pre-push`/`full`. The selected `ci.github` component
  materializes the managed `devbase-*.yml` reusable workflows and setup action during sync so the project-owned
  `.github/workflows/ci.yml` caller references existing local workflows. `core.license-policy` remains
  `pre-push`/`full` only with no commit hook; `core.secrets`/`core.vulnerabilities` are not part of the template;
  `full` remains the mandatory merge gate.
- **Canonical Tauri CLI pin and permissive evidence**: add `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT) to the
  canonical tool table, `mise.toml` and toolchain tests mirroring the template pin; verify clean installation and binary
  start for the CLI pin and Tauri 2-line crate constraints in both baselines. License policy stays unchanged and
  `bun.lock`, `bun.lockb` and lockfile-less `package.json` remain fail-closed; Bun is only optional user-installed with
  the `NOASSERTION` and statically linked LGPL components caveat.
- **README, offline tests and bilingual documentation**: document Tauri 2 as default, Rune as future-only, Node/npm
  default, Bun caveat (NOASSERTION plus statically linked LGPL components), pins/licenses (Tauri 2-line crate constraints),
  signing-key environment variables, icon generation instructions, explicit initial local source sync before
  `task dev:sync` in the quick start, third-party managed-workflow action SHA pinning with local `./` path references,
  gates and agent inheritance in the template README and EN/RU Docs. Add `tests/test_bootstrap_tauri.py` covering
  deterministic offline rendering, quick-start command order and offline initial source sync, Tauri 2 markers and JSON
  configuration, package/lock pins, Node LTS/npm default, no Rune implementation or Electron, no unresolved
  placeholders or secrets, isolated sync/check/gates fixture, and Rust agent inheritance selection through
  `.bootstrap.toml`. Update EN/RU bootstrap reference/how-to and toolchain docs and record baseline evidence.

## Out of Scope

- No implementation, tests, docs, configuration, existing specs, other active changes, commit or archive in this
  planning-only step; implementation is planned in `tasks.md`.
- No bootstrap renderer or common skeleton (`scripts/bootstrap.py`, `templates/bootstrap/_common/**`), no agent template
  files, and no bootstrap base templates (`python`, `typescript`, `rust`, `go`, `docs-site`): those belong to the
  separate bootstrap changes and are dependencies only.
- No new profile, component, catalog entry, executable check, hook snippet, workflow template or engine behavior; the
  template consumes the existing `core`, `ci`, `rust` and `typescript` profile contracts and the stack-expansion and
  `ci-pack` pins/checks/managed-workflow contracts.
- No Rune implementation of any kind; no Electron dependency; no Bun pin, default runtime, dependency or lockfile
  support; no `bun.lock`/`bun.lockb` policy change; no `packs/licenses/` or `core.license-policy` change; no VitePress
  dependency or pin in the Tauri template (VitePress `1.6.4` is owned by the separate docs-site change).
- No new CI workflow templates, actionlint/zizmor check contracts or release policy in this change (owned by `ci-pack`);
  the Tauri template only selects the existing `ci` profile so `ci.actionlint`, `ci.zizmor` and `ci.github` managed
  workflows are materialized and mapped. No security profile, `core.secrets`/`core.vulnerabilities`, or `govulncheck`;
  no consuming-repository changes; no gate weakening and no network-dependent unit tests or hooks.

## Capabilities

### New Capabilities

- `tauri`: Tauri 2 default Rust GUI bootstrap template over the common skeleton and `core`/`ci`/`rust`/`typescript`
  profiles with `.bootstrap.toml` Rust-agent metadata, minimal TypeScript + Vite frontend on pinned Node LTS `22.24.0`
  with `npm`, Tauri 2 backend/configuration/capabilities/icons, current-foundation project config and gates including
  `ci.actionlint`/`ci.zizmor` and materialized managed CI workflows, canonical permissive pins and unchanged
  fail-closed license policy, Rune-future-only and no-Electron/no-Bun rules, template README, offline tests and
  bilingual docs/baseline evidence.

### Modified Capabilities

- none: existing profiles, checks, hooks, gates, sync, governance, planning rules and license policy contracts remain
  unchanged; this change only adds a template that consumes them.

## Impact

- Future implementation paths: `templates/bootstrap/tauri-rust-gui/**`, `tests/test_bootstrap_tauri.py`,
  `core/tools.toml`, `mise.toml`, `tests/test_toolchain.py`, `docs/en/reference/bootstrap.md`,
  `docs/ru/reference/bootstrap.md`, `docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`,
  `docs/en/reference/toolchain.md`, `docs/ru/reference/toolchain.md`, `tests/test_docs_examples.py`,
  `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md`.
- Consuming projects can render a Tauri 2 desktop starter with `python3 scripts/bootstrap.py render tauri-rust-gui`,
  sync/check offline against a local DevBase checkout, and inherit the existing CI, Rust and TypeScript checks, hooks
  and mandatory `full` gate without adding a new profile or weakening license policy. Existing DevBase profiles, pins
  for existing tools, `packs/licenses/`, bootstrap base templates and security/docs-site boundaries are unchanged.
