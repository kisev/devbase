# Bootstrap templates

**Language:** English | [Русский](../../ru/reference/bootstrap.md)

The optional bootstrap pack renders a new project skeleton plus one stack template from a local DevBase checkout.

`scripts/bootstrap.py` is a standard-library Python 3.12+ CLI. It works offline, uses no network and writes only
planned project-owned files.

Render a skeleton first, then run `task dev:setup` in the generated project to materialize managed DevBase files.
Generated projects use remote GitHub includes. They need no local DevBase checkout, symlink or `source` path.

## Renderer CLI

`list` discovers template directories under `templates/bootstrap/` dynamically in sorted order. It skips `_common`
and hidden directories.

Template names are never hardcoded. A future template directory added by a separate change is listed and rendered
without editing the renderer.

```text
python3 scripts/bootstrap.py list
python3 scripts/bootstrap.py render TEMPLATE --project NAME --holder HOLDER --year YEAR --output DIR [--force]
```

`render TEMPLATE` collects `_common` first and overlays the selected template tree. Template files override same-named
common files.

The renderer accepts:

- `@@PROJECT_NAME@@`;
- `@@COPYRIGHT_HOLDER@@`;
- `@@COPYRIGHT_YEAR@@`;
- optional `@@DEVBASE_SOURCE@@` for custom templates via `--devbase-source`.

Rendering needs no local checkout parameter. `task dev:setup` installs the offline Git preflight.

Text templates are substituted as UTF-8. `.tmpl` suffixes are stripped from destination names. Binary files pass
through unchanged.

### Input validation

Input validation fails closed before any write:

- All four values must be non-empty single-line strings without control characters.
- `--project` must match `[A-Za-z0-9][A-Za-z0-9._-]*`.
- `--year` must be four digits.
- `--holder` must not contain double quotes or backslashes. This keeps rendered TOML and JSON
  valid.
- Unknown or unresolved `@@...@@` tokens fail closed naming the token.

### Template collection and output

Template collection rejects:

- absolute destinations;
- `..` path components;
- backslashes;
- symlinks;
- duplicate destinations.

A template tree must not define `AGENTS.md`, because the renderer composes it from the agent templates. Rendering also
rejects an existing non-directory output path.

Existing planned destinations are reported as conflicts and abort before any file is created or changed. The default
never overwrites.

Passing `--force` explicitly overwrites only planned destinations. It preserves unrelated files, creates missing
parent directories and never deletes project files.

## Common skeleton

`templates/bootstrap/_common/` provides the shared project-owned skeleton rendered into every template.

### `.devbase/config.toml`

- Selects profiles `["core", "ci"]` plus the stack profile.
- Omits `source` for remote adoption. No local DevBase checkout is required.
- Records `[license] copyright_holder` and `copyright_year` without requiring or validating a `spdx` field.
- Keeps `[license.policy] allow`/`deny` empty.
- Keeps `[overrides]` generic.

### `.devbase/gates.toml`

Mappings:

- `core.sync-check` to `devbase-check`;
- `core.lefthook-validate` to `lefthook-validate`;
- `core.license-policy` to `dev:check-core-license-policy`;
- `ci.actionlint` to `dev:check-ci-actionlint`;
- `ci.zizmor` to `dev:check-ci-zizmor`.

Tiers:

- `test` stays in `required`/`pre-push`/`full`.
- The license policy task stays only in `required`/`pre-push`/`full` and never appears in `fast`.
- Both CI checks stay in `required`/`fast`/`pre-push`/`full`.
- Every mapped check appears in `full`.

### `taskfile.yml`

- Includes `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`.
- Provides matching `fast`, `pre-push` and `full` wrappers.
- Keeps `full` as the mandatory merge gate.

Run `task dev:setup` on a fresh project. The default ref is `main`. Release tags become normal after a release. A full
commit SHA is optional.

### `lefthook.yml`

- Uses the remote `remotes` entry with `git_url: https://github.com/kisev/devbase.git`, `ref: main` and
  `configs: [remote/lefthook.yml]`.
- Keeps hooks deterministic, file-scoped and offline against local config.
- Sets `no_auto_install: true` and runs `task --offline dev:hook-check` before shared jobs.
  Setup caches the verified launcher in Git metadata. CI uses `DEVBASE_TASKFILE` for the local include.
- Adds no generative review.

### `mise.toml`

`mise.toml` pins only permissive core and ci tools:

- `task = "3.55.0"`;
- `lefthook = "2.3.3"`;
- `python = "3.15.3"`;
- `gitleaks = "8.30.1"`;
- `trivy = "0.77.0"`;
- `"aqua:rhysd/actionlint" = "1.7.12"`;
- `"aqua:zizmorcore/zizmor" = "1.33.1"`.

No `bun` pin exists.

### `.github/workflows/ci.yml`

`.github/workflows/ci.yml` is a project-owned caller for the locally synced managed reusable workflows:

- `devbase-fast.yml`;
- `devbase-pre-push.yml`;
- `devbase-full.yml`.

The caller triggers on pull requests, pushes to `main` and `workflow_dispatch`. It uses least-privilege
`contents: read` permissions and references only local workflows. It carries the comment
`# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support`. It uses no `write-all` or unpinned remote
action.

Sync materializes managed workflows and the composite setup action from the `ci.github` component. It never writes or
manages this caller. The caller does not invoke security or docs-site workflows.

### Initial docs and changelog

`docs/en/README.md` and `docs/ru/README.md` are bilingual initial docs. They have mutual language-switch links, the
Conventional Commits 1.0.0 rule and changelog maintenance guidance.

`CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` provide the initial multilingual changelog:

- root `CHANGELOG.md` is a language chooser linking both localized files;
- each localized file has language-switch links and Keep a Changelog-style `[Unreleased]`/`Added` sections;
- new locales add `changelog/<locale>.md` with language-switch links and a chooser entry.

### Stack template overrides

Stack templates override `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` and `mise.toml`.

They select their profiles and add stack checks in their declared tiers. They keep selected core mappings and, where
selected, ci mappings. They also keep mandatory CI checks, license-policy placement and the mandatory `full` gate.

`core.license-policy` runs only in `pre-push` and `full`, never in `fast`, with no `pre-commit` hook. No stale security
checks or declarative profile manifests are generated.

## Agent composition

`AGENTS.md` is never a template file. The renderer reads mandatory `templates/agents/core.md`.

It resolves the stack agent from optional `.bootstrap.toml` metadata (`schema_version = 1` and `agent = "<stem>"`). If
metadata is absent, it falls back to `templates/agents/<template>.md`.

`.bootstrap.toml` is never materialized into the rendered project. These fail closed:

- unknown keys;
- unsupported schema versions;
- a declared agent whose `templates/agents/<stem>.md` is missing.

The renderer substitutes supported placeholders and joins non-empty sections with a blank line. It keeps the core H1
and deterministically demotes H1 headings in the optional stack section to H2. Setext-style H1 headings are demoted
too. The rendered `AGENTS.md` has exactly one top-level H1.

A missing default stack agent file produces core-only rules. Template trees that define `AGENTS.md` fail closed.

Core rules cover:

- OpenSpec workflow, owned paths and planning fields;
- English artifacts and no secrets;
- mandatory `full`;
- offline deterministic hooks without generative review;
- `core.license-policy`;
- remote includes and `dev:setup`/`dev:sync`/`dev:check` managed-file ownership without a required local DevBase
  checkout;
- project-owned file boundaries;
- Conventional Commits 1.0.0 and multilingual changelog maintenance.

Stack agents add stack guidance without weakening gates, the commit rule or the changelog rule.

## Inherited Conventional Commits 1.0.0 rule

Every future commit in DevBase and in projects generated or launched via DevBase follows Conventional Commits 1.0.0
with `<type>[optional scope]: <description>`.

Rule details:

- Type is one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Scope is optional.
- Description is a concise English imperative description.
- Body and footer are optional.
- Breaking changes are marked with `!` and/or a `BREAKING CHANGE:` footer.
- Commit messages contain no secrets.
- Apply no history rewriting.

Generated projects inherit the rule through composed `AGENTS.md` from `templates/agents/core.md`. They surface it in
project `README.md`, `docs/en/README.md` and `docs/ru/README.md`.

This is a documented convention only. It adds no commitlint, new required gate, CI check, hook, tool or commit
automation. Commits remain explicit-operator-command only.

Root DevBase `AGENTS.md`, root docs and `templates/planning-rules/**` (including
`templates/planning-rules/commits.md`) are owned manually by the separate `conventional-commits` change. Bootstrap
does not edit them.

## Inherited multilingual changelog rule

Every rendered project receives `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` with chooser and
language-switch links and initial `[Unreleased]` entries. Its composed `AGENTS.md` carries the core rule to maintain
them.

Changes with user-visible impact use:

- Keep a Changelog-style sections: `Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`, `Removed`
  and `Security`;
- concise human-written entries.

New locales add `changelog/<locale>.md` with language-switch links.

The canonical rule is
[`templates/planning-rules/changelog.md`](../../../templates/planning-rules/changelog.md). Commit messages follow
Conventional Commits 1.0.0. Changelog entries are never auto-generated and add no generator, tool, hook, task, CI
check or new required gate. Sync does not manage `CHANGELOG.md` or `changelog/`.

## Templates

The bootstrap pack owns the renderer, common skeleton and base stack templates (`python`, `typescript`, `rust`, `go`).
The separate `docs-site` and `tauri-rust-gui` changes add optional template trees and extend these docs pages.

The four base stack templates select `core`, `ci` and their own profile. `tauri-rust-gui` selects `core`, `ci`, `rust`
and `typescript`. `docs-site` selects `core`, `docs` and `ci`.

Every template preserves selected `core` and `ci` mappings, mandatory CI checks, the `full` merge gate and the
`pre-push`/`full`-only license policy placement.

### Python

`python` selects `profiles = ["core", "ci", "python"]` with `exclude_components = ["python.pytest"]`.

It provides:

- uv project metadata: `pyproject.toml`, minimal `uv.lock` and `[tool.uv] package = false`;
- a standard-library `argparse` CLI under `src/app/`;
- standard-library `unittest` tests under `tests/`;
- no third-party runtime dependency and no `pytest`/`typer`/`pydantic` requirement.

Gates map `python.ruff-check`, `python.ruff-format`, `python.ty` and `python.uv-lock` in `fast`/`pre-push`/`full`.
`task test` runs `python3 -m unittest discover -s tests -v`.

Mise pins `ruff = "0.17.8"`, `ty = "1.5.0"` and `uv = "0.14.0"`. No pytest pin is present while `python.pytest` is
excluded.

### TypeScript

`typescript` selects `profiles = ["core", "ci", "typescript"]`.

Node LTS `26.15.1` with `npm` is the pinned default runtime and package manager. `package.json` declares:

- `engines.node = "26.15.1"`;
- an npm engine range;
- strict `tsconfig.json`;
- `src/index.ts` and Vitest `tests/index.test.ts`;
- scripts for `oxlint .`, `oxfmt .`, `oxfmt --check .`, `tsc --noEmit`, `vitest run` and `tsc -p tsconfig.json`.

Exact devDependencies match DevBase pins: `oxfmt = "0.84.0"`, `oxlint = "1.99.0"`, `typescript = "7.1.2"` and
`vitest = "5.1.2"`. No runtime dependencies are added.

Mise pins Node and the four npm dev tools. The template ships no `bun` key, Bun script, `bun.lock`, `bun.lockb`,
`package-lock.json` or `node_modules`.

Gates map `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc` in `fast`/`pre-push`/`full`.
`typescript.vitest` maps in `pre-push`/`full`. `task test` runs `npm test`.

Bun is optional and user-installed only, never the default and never pinned. GitHub reports `NOASSERTION` plus
statically linked LGPL components, outside DevBase's permissive-only tool rule.

The license policy stays unchanged and fail-closed for Bun manifests (`bun.lock`, `bun.lockb`) and lockfile-less
`package.json`. Run `npm install` to generate and commit `package-lock.json` before the license policy check.

### Rust

`rust` selects `profiles = ["core", "ci", "rust"]`.

It provides:

- a Cargo binary package with `clap = { version = "4.6.10", features = ["derive"] }` (MIT OR Apache-2.0);
- guidance for `anyhow`/`thiserror`/`serde`;
- `src/main.rs` and `src/lib.rs` with unit tests;
- a `tests/cli.rs` integration test;
- project-owned `.config/nextest.toml`, README and agent guidance.

`deny.toml` is byte-identical to the managed Rust stack template. It is limited to `[bans]` and `[sources]` with no
`[licenses]` or `[advisories]` section.

`cargo-deny` runs `cargo deny --offline check bans sources`. `core.license-policy` remains the authoritative
dependency license gate and is never duplicated or weakened by `cargo-deny`.

Gates map `rust.rustfmt` in `fast`/`pre-push`/`full`. `rust.clippy`, `rust.nextest` and `rust.deny` map in
`pre-push`/`full`. `task test` runs `cargo nextest run`.

Mise pins `rust = "1.100.1"`, `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"`. `cargo fetch --locked` populates
the local cache for offline metadata and license checks.

### Go

`go` selects `profiles = ["core", "ci", "go"]`.

It provides:

- `go.mod` with module `example.com/@@PROJECT_NAME@@` and `go 1.27.5` without a `require` block;
- a thin `cmd/app/main.go`;
- standard-library `flag` CLI behavior in `internal/app/`;
- `testing` tests in `internal/app/app_test.go`.

Prefer the standard library and avoid third-party CLI frameworks without a recorded reason.

Gates map `go.gofmt`, `go.vet` and `go.staticcheck` in `fast`/`pre-push`/`full`. `go.govulncheck` maps only in `full`.
`task test` runs `go test ./...`.

Mise pins `go = "1.27.5"`, `staticcheck = "2026.2.2"` and
`"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`.

Tools are `gofmt -l .`/`gofmt -w .`, `go vet ./...`, `staticcheck ./...` and `govulncheck ./...`.

`govulncheck` runs only in `full` and needs the Go vulnerability database. Offline environments require a
pre-populated module cache and a local vulnerability database via `-db` or an internal mirror. An unreachable database
is a failure rather than a passing scan.

`core.license-policy` reads `go.mod`/`go.sum` metadata offline.

### Tauri 2 Rust GUI

`tauri-rust-gui` is the default Rust GUI starter. Tauri 2 is the desktop shell and default Rust GUI stack. Electron is
not included in any dependency, file, script or configuration.

Rune is a future stack to revisit later only. No Rune crates, files, scripts, dependencies or implementation exist in
the template or rendered project.

Its `.bootstrap.toml` metadata declares `schema_version = 1` and `agent = "rust"`. `AGENTS.md` is composed from
`templates/agents/core.md` plus `templates/agents/rust.md`. There is no dedicated Tauri agent template. The core H1
stays the only top-level H1 and the Rust H1 becomes an H2 heading. Conventional Commits 1.0.0 is inherited through
core rules.

#### Configuration and CI

`tauri-rust-gui` selects `profiles = ["core", "ci", "rust", "typescript"]` without adding a new profile, component,
catalog entry, check or hook. It overrides `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` and
`mise.toml`.

The selected `ci` profile comes from `ci-pack`. It contributes:

- mandatory `ci.actionlint` and `ci.zizmor` checks;
- mise pins `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"`;
- managed `ci.github` workflows and `.github/actions/devbase-setup/action.yml`.

The project-owned `.github/workflows/ci.yml` caller references only local `devbase-fast.yml`, `devbase-pre-push.yml`
and `devbase-full.yml` workflows. Sync never writes it.

The rendered `mise.toml` mirrors canonical core, ci, Rust and TypeScript pins plus
`"npm:@tauri-apps/cli" = "2.13.1"`.

`[license]` carries only `copyright_holder` and `copyright_year`, without requiring or validating a `spdx` field.
`[license.policy]` allow/deny stay empty. Overrides configure `oxlint`/`oxfmt` paths.

#### Frontend

The minimal TypeScript + Vite frontend uses Node LTS `26.15.1` with `npm` and committed `package-lock.json` (lockfile
v3) as the pinned default runtime and package manager. It declares:

- `engines.node = "26.15.1"` and an npm engine range;
- scripts `dev`, `build`, `preview`, `lint`, `format`, `format:check`, `typecheck`, `test`, `check` and `tauri`.

Exact devDependencies match canonical pins:

- `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT);
- `oxfmt` `0.84.0` (MIT);
- `oxlint` `1.99.0` (MIT);
- `typescript` `7.1.2` (Apache-2.0);
- `vite` `7.3.8` (MIT);
- `vitest` `5.1.2` (MIT).

The [Vite 7.3 line](https://vite.dev/releases) receives important fixes and security patches. Its optional
lightningcss peer is unused by this frontend. Review the complete lock before changing the Vite version.

There is no runtime dependency, Bun dependency, Bun lockfile, Electron dependency or VitePress dependency.

Vite binds `127.0.0.1:1420` with `strictPort` and writes `dist`. `tsconfig.json` enables strict/noEmit/DOM settings.
`src/main.ts` exports `greeting` with a DOM mount guard. `src/main.test.ts` is a Vitest smoke test.

Bun is optional and user-installed only, never the default and never pinned. GitHub reports `NOASSERTION` plus
statically linked LGPL components, outside the permissive-only tool rule. The template `mise.toml` has no `bun` key.
`bun.lock`, `bun.lockb` and lockfile-less `package.json` remain unsupported and fail-closed in `core.license-policy`.

#### Rust backend and configuration

The Rust backend uses root `Cargo.toml` workspace metadata (`resolver = "2"`, `members = ["src-tauri"]`).

`src-tauri/Cargo.toml` uses Tauri 2-line version constraints `tauri` `2.13.1` and `tauri-build` `2.8.1`
(Apache-2.0 OR MIT). Exact versions are resolved via `Cargo.lock`. It uses edition `2021`, `rust-version = "1.88"`, MIT
license and library `tauri_app_lib` (`cdylib`/`rlib`/`staticlib`).

- `src-tauri/build.rs` calls `tauri_build::build()`.
- `src-tauri/src/main.rs` calls `tauri_app_lib::run()` with the Windows subsystem attribute.
- `src-tauri/src/lib.rs` builds `tauri::Builder::default()` with `tauri::generate_context!()`, a `greeting` function
  and a unit test.

`src-tauri/tauri.conf.json` uses the `https://schema.tauri.app/config/2` schema. It contains:

- rendered product name/identifier;
- `beforeDevCommand = "npm run dev"`;
- `devUrl = "http://127.0.0.1:1420"`;
- `beforeBuildCommand = "npm run build"`;
- `frontendDist = "../dist"`;
- `withGlobalTauri = false`;
- a `main` window and bundle icons.

#### Development, capabilities and signing

Development and builds use node modules installed with `npm ci`:

- `npm run dev` serves Vite on `http://127.0.0.1:1420`;
- `npm run build` type-checks and builds the frontend;
- `npm run tauri -- dev` runs the Tauri 2 desktop development app;
- `npm run tauri -- build` builds the release bundle;
- `task dev` and `task build` wrap the two Tauri CLI commands.

Capabilities are deny-by-default. `src-tauri/capabilities/default.json` uses the Tauri 2 desktop capability schema with
identifier `default`, windows `["main"]` and permissions `["core:default"]` only. Add permissions narrowly when a
plugin needs them.

`src-tauri/icons/` contains only `src-tauri/icons/README.md` with generation instructions and no binary placeholder
icons. Generate `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.icns` and `icon.ico` from a project-owned square
PNG with `npm run tauri -- icon path/to/app-icon.png`.

Signing keys stay outside the repository:

- provide `TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` through environment variables or CI
  secret stores;
- use platform signing secret stores for macOS notarization and Windows certificate signing;
- never commit or print key material in files, docs, fixtures or logs.

#### Gates

`.devbase/gates.toml` maps every selected component check under `[profile_checks]` into `full`:

- `core.sync-check`;
- `core.lefthook-validate`;
- `ci.actionlint`;
- `ci.zizmor`;
- `rust.rustfmt`;
- `rust.clippy`;
- `rust.nextest`;
- `rust.deny`;
- `typescript.oxlint`;
- `typescript.oxfmt-format`;
- `typescript.tsc`;
- `typescript.vitest`;
- `core.license-policy`.

`fast` runs DevBase drift check (`task dev:check`), hook validation and these checks:

- `ci.actionlint`;
- `ci.zizmor`;
- `rust.rustfmt`;
- `typescript.oxlint`;
- `typescript.oxfmt-format`;
- `typescript.tsc`.

`pre-push` and `full` add:

- `test` (`npm test` and `cargo nextest run`);
- `dev:check-core-license-policy`;
- `rust.clippy`;
- `rust.nextest`;
- `rust.deny`;
- `typescript.vitest`.

Both CI checks remain in `fast`, `pre-push` and `full`.

`core.license-policy` runs only in `pre-push` and `full`, never in `fast`. It has no hook and remains the
authoritative dependency license gate
(`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`).

`deny.toml` matches the managed Rust template and is limited to `[bans]` and `[sources]` with no `[licenses]` or
`[advisories]` rules. `core.license-policy` is not duplicated or weakened.

`full` remains the mandatory merge gate. The template adds no `docs` component. VitePress `1.6.4` docs-site generation
and security checks remain separate boundaries, not Tauri dependencies. The `ci` profile contract comes from
`ci-pack`.

## Dynamic discovery and separate changes

The renderer's directory discovery and optional `.bootstrap.toml` metadata are ready for future templates without
renderer edits.

The bootstrap pack owns the renderer, common skeleton and base templates (`python`, `typescript`, `rust`, `go`). The
separate `docs-site` and `tauri-rust-gui` changes add optional template trees and extend these docs pages. The separate
DevBase skill change owns the skill package and pages.

VitePress `1.6.4` docs-site generation and security checks remain separate boundaries and not Tauri dependencies.
`ci-pack` owns the selected `ci` profile contract. Root shared `AGENTS.md`, root docs and
`templates/planning-rules/**` remain owned by the separate `conventional-commits` change.

See [Bootstrap a project](../how-to/bootstrap-project.md), [Stack profiles](stacks.md),
[Gates](gates.md), [Configuration](config.md) and [License policy](license-policy.md).
