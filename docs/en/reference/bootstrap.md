# Bootstrap templates

**Language:** English | [Русский](../../ru/reference/bootstrap.md)

The optional bootstrap pack renders a new project skeleton plus one stack template from a local DevBase checkout.
`scripts/bootstrap.py` is a standard-library Python 3.12+ CLI that works offline, uses no network and writes only
planned project-owned files. Render a skeleton first, then materialize managed DevBase files with `task dev:sync`.

## Renderer CLI

`list` discovers template directories under `templates/bootstrap/` dynamically in sorted order, skipping `_common`
and hidden directories. Template names are never hardcoded, so a future template directory added by a separate change
is listed and rendered without editing the renderer.

```text
python3 scripts/bootstrap.py list
python3 scripts/bootstrap.py render TEMPLATE --project NAME --holder HOLDER --year YEAR --devbase-source PATH --output DIR [--force]
```

`render TEMPLATE` collects `_common` first and overlays the selected template tree, with template files overriding
same-named common files. The only supported placeholders are `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`,
`@@COPYRIGHT_YEAR@@` and `@@DEVBASE_SOURCE@@`. Text templates are substituted as UTF-8, `.tmpl` suffixes are stripped
from destination names and binary files pass through unchanged.

Input validation fails closed before any write:

- All four values must be non-empty single-line strings without control characters.
- `--project` must match `[A-Za-z0-9][A-Za-z0-9._-]*`; `--year` must be four digits.
- `--holder` and `--devbase-source` must not contain double quotes or backslashes so rendered TOML and JSON stay
  valid.
- Unknown or unresolved `@@...@@` tokens fail closed naming the token.

Template collection rejects absolute destinations, `..` path components, backslashes, symlinks and duplicate
destinations. A template tree must not define `AGENTS.md`; the renderer composes it from the agent templates.
Rendering also rejects an existing non-directory output path. Existing planned destinations are reported as conflicts
and abort before creating or changing any file; the default never overwrites. Passing `--force` explicitly overwrites
only planned destinations, preserves unrelated files, creates missing parent directories and never deletes project
files.

## Common skeleton

`templates/bootstrap/_common/` provides the shared project-owned skeleton rendered into every template:

- `.devbase/config.toml` selects profiles `["core", "ci"]` plus the stack profile, sets `source` to
  `@@DEVBASE_SOURCE@@`, records `[license] copyright_holder` and `copyright_year` without a `spdx` field (none is
  required or validated), keeps `[license.policy] allow`/`deny` empty and keeps `[overrides]` generic.
- `.devbase/gates.toml` maps `core.sync-check` to `devbase-check`, `core.lefthook-validate` to `lefthook-validate`,
  `core.license-policy` to `dev:check-core-license-policy`, mandatory CI checks `ci.actionlint` to
  `dev:check-ci-actionlint` and `ci.zizmor` to `dev:check-ci-zizmor`, and keeps `test` in
  `required`/`pre-push`/`full`. The license policy task stays in `required`/`pre-push`/`full` only and never appears
  in `fast`; both CI checks stay in `required`/`fast`/`pre-push`/`full`; every mapped check appears in `full`.
- `taskfile.yml` includes `.devbase/taskfile.yml` locally with `flatten: true` and provides matching `fast`,
  `pre-push` and `full` wrappers; `full` remains the mandatory merge gate.
- `lefthook.yml` extends `.devbase/lefthook.yml` locally with no remote include; hooks stay deterministic, offline and
  have no generative review.
- `mise.toml` pins only permissive core and ci tools: `task = "3.55.0"`, `lefthook = "2.3.3"`, `python = "3.12"`,
  `gitleaks = "8.30.1"`, `trivy = "0.77.0"`, `"aqua:rhysd/actionlint" = "1.7.12"` and
  `"aqua:zizmorcore/zizmor" = "1.33.1"`. No `bun` pin exists.
- `.github/workflows/ci.yml` is a project-owned caller for the locally synced managed reusable workflows
  `devbase-fast.yml`, `devbase-pre-push.yml` and `devbase-full.yml`. It triggers on pull requests, pushes to `main`
  and `workflow_dispatch`, uses least-privilege `contents: read` permissions, references only local workflows with the
  `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment and uses no `write-all` or unpinned
  remote action. Sync materializes the managed workflows and composite setup action from the `ci.github` component
  and never writes or manages this caller. The caller does not invoke security or docs-site workflows.
- `docs/en/README.md` and `docs/ru/README.md` are bilingual initial docs with mutual language-switch links, the
  Conventional Commits 1.0.0 rule and changelog maintenance guidance.
- `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` provide the initial multilingual changelog: root
  `CHANGELOG.md` is a language chooser linking both localized files, each file has language-switch links and Keep a
  Changelog-style `[Unreleased]`/`Added` sections. New locales add `changelog/<locale>.md` with language-switch links
  and a chooser entry.

Stack templates override `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` and `mise.toml` to select their
profiles, add stack checks in their declared tiers and keep the selected core (and, where selected, ci) mappings,
mandatory CI checks, license-policy placement and mandatory `full` gate intact. `core.license-policy` runs only in
`pre-push` and `full`, never in `fast`, with no `pre-commit` hook. No stale security checks or declarative profile
manifests are generated.

## Agent composition

`AGENTS.md` is never a template file. The renderer reads mandatory `templates/agents/core.md` and resolves the stack
agent from optional `.bootstrap.toml` metadata (`schema_version = 1` and `agent = "<stem>"`), or falls back to
`templates/agents/<template>.md` when metadata is absent. `.bootstrap.toml` is never materialized into the rendered
project; unknown keys, unsupported schema versions and a declared agent whose `templates/agents/<stem>.md` is missing
fail closed. The renderer substitutes the supported placeholders, joins non-empty sections with a blank line, keeps the
core H1 and deterministically demotes H1 headings (including Setext-style H1 headings) in the optional stack section to
H2, so the rendered `AGENTS.md` has exactly one top-level H1. A missing default stack agent file produces core-only
rules. Template trees that define `AGENTS.md` fail closed.

Core rules cover OpenSpec workflow, owned paths and planning fields, English artifacts, no secrets, mandatory `full`,
offline deterministic hooks without generative review, `core.license-policy`, `dev:sync`/`dev:check` managed-file
ownership, project-owned file boundaries, Conventional Commits 1.0.0 and multilingual changelog maintenance. Stack
agents add stack guidance without weakening gates, the commit rule or the changelog rule.

## Inherited Conventional Commits 1.0.0 rule

Every future commit in DevBase and in projects generated or launched via DevBase follows Conventional Commits 1.0.0:
`<type>[optional scope]: <description>` with type `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
`build`, `ci`, `chore` or `revert`; optional scope; concise English imperative description; optional body and footer;
breaking changes marked with `!` and/or a `BREAKING CHANGE:` footer; no secrets in commit messages; and no history
rewriting. Generated projects inherit the rule through composed `AGENTS.md` from `templates/agents/core.md` and
surface it in project `README.md`, `docs/en/README.md` and `docs/ru/README.md`. It is a documented convention only:
no commitlint, new required gate, CI check, hook, tool or commit automation is added, and commits remain
explicit-operator-command only. Root DevBase `AGENTS.md`, root docs and `templates/planning-rules/**` (including
`templates/planning-rules/commits.md`) are owned manually by the separate `conventional-commits` change and are not
edited by bootstrap.

## Inherited multilingual changelog rule

Every rendered project receives `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` with chooser and
language-switch links and initial `[Unreleased]` entries, and its composed `AGENTS.md` carries the core rule to
maintain them. Changes with user-visible impact use Keep a Changelog-style sections (`Unreleased`, version/date when
released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and concise human-written entries; new locales add
`changelog/<locale>.md` with language-switch links. The canonical rule is
[`templates/planning-rules/changelog.md`](../../../templates/planning-rules/changelog.md); commit messages follow
Conventional Commits 1.0.0, but changelog entries are never auto-generated and add no generator, tool, hook, task, CI
check or new required gate. Sync does not manage `CHANGELOG.md` or `changelog/`.

## Templates

The bootstrap pack owns the renderer, common skeleton and base stack templates (`python`, `typescript`, `rust`, `go`);
the separate `docs-site` and `tauri-rust-gui` changes add optional template trees and extend these docs pages. The four
base stack templates select `core`, `ci` and their own profile; `tauri-rust-gui` selects `core`, `ci`, `rust` and
`typescript`, while `docs-site` selects `core`, `docs` and `ci`. Every template preserves the selected `core` and `ci`
mappings, mandatory CI checks, the `full` merge gate and the `pre-push`/`full`-only license policy placement.

### Python

`python` selects `profiles = ["core", "ci", "python"]` with `exclude_components = ["python.pytest"]`. It provides uv
project metadata (`pyproject.toml`, minimal `uv.lock`, `[tool.uv] package = false`), a standard-library `argparse` CLI
under `src/app/` and standard-library `unittest` tests under `tests/`, with no third-party runtime dependency and no
`pytest`/`typer`/`pydantic` requirement. Gates map `python.ruff-check`, `python.ruff-format`, `python.ty` and
`python.uv-lock` in `fast`/`pre-push`/`full`; `task test` runs `python3 -m unittest discover -s tests -v`; mise pins
`ruff = "0.17.8"`, `ty = "1.5.0"` and `uv = "0.14.0"` with no pytest pin while `python.pytest` is excluded.

### TypeScript

`typescript` selects `profiles = ["core", "ci", "typescript"]`. Node LTS `22.24.0` with `npm` is the pinned default
runtime and package manager; `package.json` declares `engines.node = "22.24.0"`, an npm engine range, strict
`tsconfig.json`, `src/index.ts`, Vitest `tests/index.test.ts` and scripts for `oxlint .`, `oxfmt .`, `oxfmt --check .`,
`tsc --noEmit`, `vitest run` and `tsc -p tsconfig.json`. Exact devDependencies match DevBase pins: `oxfmt = "0.80.0"`,
`oxlint = "1.95.0"`, `typescript = "7.1.2"` and `vitest = "5.1.2"`; no runtime dependencies are added. Mise pins Node
and the four npm dev tools; the template ships no `bun` key, Bun script, `bun.lock`, `bun.lockb`, `package-lock.json`
or `node_modules`. Gates map `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc` in
`fast`/`pre-push`/`full`, and `typescript.vitest` in `pre-push`/`full`; `task test` runs `npm test`.

Bun is optional and user-installed only, never the default and never pinned: GitHub reports `NOASSERTION` plus
statically linked LGPL components, outside DevBase's permissive-only tool rule. The license policy stays unchanged and
fail-closed for Bun manifests (`bun.lock`, `bun.lockb`) and lockfile-less `package.json`. Run `npm install` to
generate and commit `package-lock.json` before the license policy check.

### Rust

`rust` selects `profiles = ["core", "ci", "rust"]`. It provides a Cargo binary package with
`clap = { version = "4.6.10", features = ["derive"] }` (MIT OR Apache-2.0), guidance for `anyhow`/`thiserror`/`serde`,
`src/main.rs`, `src/lib.rs` with unit tests, a `tests/cli.rs` integration test, project-owned
`.config/nextest.toml`, README and agent guidance. `deny.toml` is byte-identical to the managed Rust stack template
and is limited to `[bans]` and `[sources]` with no `[licenses]` or `[advisories]` section; `cargo-deny` runs
`cargo deny --offline check bans sources`, while `core.license-policy` remains the authoritative dependency license
gate and is never duplicated or weakened by `cargo-deny`. Gates map
`rust.rustfmt` in `fast`/`pre-push`/`full`, and `rust.clippy`, `rust.nextest` and `rust.deny` in `pre-push`/`full`;
`task test` runs `cargo nextest run`; mise pins `rust = "1.88.0"`, `cargo-nextest = "0.9.154"` and
`cargo-deny = "0.22.3"`. `cargo fetch --locked` populates the local cache for offline metadata and license checks.

### Go

`go` selects `profiles = ["core", "ci", "go"]`. It provides `go.mod` with module `example.com/@@PROJECT_NAME@@` and
`go 1.27.5` without a `require` block, a thin `cmd/app/main.go`, standard-library `flag` CLI behavior in
`internal/app/` and `testing` tests in `internal/app/app_test.go`. Prefer the standard library and avoid third-party
CLI frameworks without a recorded reason. Gates map `go.gofmt`, `go.vet` and `go.staticcheck` in
`fast`/`pre-push`/`full`, and `go.govulncheck` only in `full`; `task test` runs `go test ./...`; mise pins
`go = "1.27.5"`, `staticcheck = "2026.2.2"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. The tools are
`gofmt -l .`/`gofmt -w .`, `go vet ./...`, `staticcheck ./...` and `govulncheck ./...`. `govulncheck` runs only in
`full` and needs the Go vulnerability database; offline environments require a pre-populated module cache and local
vulnerability database via `-db` or an internal mirror, and an unreachable database is a failure rather than a
passing scan. `core.license-policy` reads `go.mod`/`go.sum` metadata offline.

### Tauri 2 Rust GUI

`tauri-rust-gui` is the default Rust GUI starter. Tauri 2 is the desktop shell and default Rust GUI stack; Electron is
not included in any dependency, file, script or configuration. Rune is a future stack to revisit later only, with no Rune
crates, files, scripts, dependencies or implementation exist in the template or rendered project. Its `.bootstrap.toml`
metadata declares `schema_version = 1` and `agent = "rust"`, so `AGENTS.md` is composed from `templates/agents/core.md`
plus `templates/agents/rust.md`; there is no dedicated Tauri agent template, the core H1 stays the only top-level H1 and
the Rust H1 becomes an H2 heading. Conventional Commits 1.0.0 is inherited through the core rules.

`tauri-rust-gui` selects `profiles = ["core", "ci", "rust", "typescript"]` without adding a new profile, component,
catalog entry, check or hook, and overrides `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` and
`mise.toml`. The selected `ci` profile comes from `ci-pack` and contributes mandatory `ci.actionlint` and `ci.zizmor`
checks, the `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` mise pins, and the
`ci.github` managed workflows and `.github/actions/devbase-setup/action.yml` setup action; the project-owned
`.github/workflows/ci.yml` caller references only the local `devbase-fast.yml`, `devbase-pre-push.yml` and
`devbase-full.yml` workflows and is never written by sync. The rendered `mise.toml` mirrors the canonical core, ci, Rust
and TypeScript pins plus `"npm:@tauri-apps/cli" = "2.13.1"`. `[license]` carries only `copyright_holder` and
`copyright_year` (without a `spdx` field; none is required or validated); `[license.policy]` allow/deny stay empty and
overrides configure `oxlint`/`oxfmt` paths. The minimal
TypeScript + Vite frontend uses Node LTS `22.24.0` with `npm` and committed `package-lock.json` (lockfile v3) as the
pinned default runtime and package manager, with `engines.node = "22.24.0"`, an npm engine range and scripts `dev`,
`build`, `preview`, `lint`,
`format`, `format:check`, `typecheck`, `test`, `check` and `tauri`. Exact devDependencies match the canonical pins:
`@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT), `oxfmt` `0.80.0` (MIT), `oxlint` `1.95.0` (MIT), `typescript` `7.1.2`
(Apache-2.0), `vite` `8.4.4` (MIT) and `vitest` `5.1.2` (MIT), with no runtime dependency, Bun dependency, Bun lockfile,
Electron dependency or VitePress dependency. Vite binds `127.0.0.1:1420` with `strictPort` and writes `dist`;
`tsconfig.json` enables strict/noEmit/DOM settings; `src/main.ts` exports `greeting` with a DOM mount guard and
`src/main.test.ts` is a Vitest smoke test.

Bun is optional and user-installed only, never the default and never pinned: GitHub reports `NOASSERTION` plus statically
linked LGPL components, outside the permissive-only tool rule. No `bun` key exists in the template `mise.toml`;
`bun.lock`, `bun.lockb` and lockfile-less `package.json` remain unsupported and fail-closed in `core.license-policy`.

The Rust backend uses root `Cargo.toml` workspace metadata (`resolver = "2"`, `members = ["src-tauri"]`) and
`src-tauri/Cargo.toml` with Tauri 2-line version constraints `tauri` `2.13.1` and `tauri-build` `2.8.1` (Apache-2.0 OR
MIT; exact versions are resolved via `Cargo.lock`), edition `2021`, `rust-version = "1.88"`, MIT license and library
`tauri_app_lib` (`cdylib`/`rlib`/`staticlib`). `src-tauri/build.rs` calls `tauri_build::build()`,
`src-tauri/src/main.rs` calls `tauri_app_lib::run()` with the Windows subsystem attribute and `src-tauri/src/lib.rs`
builds `tauri::Builder::default()` with `tauri::generate_context!()`, a `greeting` function and a unit test.
`src-tauri/tauri.conf.json` uses the `https://schema.tauri.app/config/2` schema with
rendered product name/identifier, `beforeDevCommand = "npm run dev"`, `devUrl = "http://127.0.0.1:1420"`,
`beforeBuildCommand = "npm run build"`, `frontendDist = "../dist"`, `withGlobalTauri = false`, a `main` window and bundle
icons.

Development and builds use node modules installed with `npm ci`: `npm run dev` serves Vite on
`http://127.0.0.1:1420`, `npm run build` type-checks and builds the frontend, `npm run tauri -- dev` runs the Tauri 2
desktop development app and `npm run tauri -- build` builds the release bundle; `task dev` and `task build` wrap the two
Tauri CLI commands. Capabilities are deny-by-default: `src-tauri/capabilities/default.json` uses the Tauri 2 desktop
capability schema with identifier `default`, windows `["main"]` and permissions `["core:default"]` only; add permissions
narrowly when a plugin needs them. `src-tauri/icons/` contains only `src-tauri/icons/README.md` with generation
instructions and no binary placeholder icons; generate `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.icns` and
`icon.ico` from a project-owned square PNG with `npm run tauri -- icon path/to/app-icon.png`. Signing keys stay outside
the repository: provide `TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` through environment
variables or CI secret stores, use platform signing secret stores for macOS notarization and Windows certificate
signing, and never commit or print key material in files, docs, fixtures or logs.

`.devbase/gates.toml` maps every selected component check under `[profile_checks]` into `full`: `core.sync-check`,
`core.lefthook-validate`, `ci.actionlint`, `ci.zizmor`, `rust.rustfmt`, `rust.clippy`, `rust.nextest`, `rust.deny`,
`typescript.oxlint`, `typescript.oxfmt-format`, `typescript.tsc` and `typescript.vitest`, plus `core.license-policy`.
`fast` runs the DevBase drift check (`task dev:check`) and hook validation plus `ci.actionlint`, `ci.zizmor`,
`rust.rustfmt`, `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc`; `pre-push` and `full` add `test`
(`npm test` and `cargo nextest run`), `dev:check-core-license-policy`, `rust.clippy`, `rust.nextest`, `rust.deny` and
`typescript.vitest`; both CI checks remain in `fast`, `pre-push` and `full`. `core.license-policy` runs only in
`pre-push` and `full`, never in `fast`, has no hook and remains the authoritative dependency license gate
(`python3 .devbase/packs/licenses/license_policy.py licenses --project .`). `deny.toml` matches the managed Rust template
limited to `[bans]` and `[sources]` with no `[licenses]` or `[advisories]` rules; `core.license-policy` is not
duplicated or weakened. `full` remains the mandatory merge gate. The template adds no `docs` component: VitePress
`1.6.4` docs-site generation and security checks remain separate boundaries, not Tauri dependencies, while the `ci`
profile contract comes from `ci-pack`.

## Dynamic discovery and separate changes

The renderer's directory discovery and optional `.bootstrap.toml` metadata are ready for future templates without
renderer edits. The bootstrap pack owns the renderer, common skeleton and base templates (`python`, `typescript`,
`rust`, `go`); the separate `docs-site` and `tauri-rust-gui` changes add optional template trees and extend these docs
pages, while the separate DevBase skill change owns the skill package and pages. VitePress `1.6.4` docs-site generation
and security checks remain separate boundaries and not Tauri dependencies; `ci-pack` owns the selected `ci` profile
contract. Root shared `AGENTS.md`, root docs and `templates/planning-rules/**` remain owned by the separate
`conventional-commits` change.

See [Bootstrap a project](../how-to/bootstrap-project.md), [Stack profiles](stacks.md),
[Gates](gates.md), [Configuration](config.md) and [License policy](license-policy.md).
