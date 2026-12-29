# Bootstrap a project

**Language:** English | [Русский](../../ru/how-to/bootstrap-project.md)

Use the bootstrap pack to render a deterministic offline project skeleton from a local DevBase checkout. Then run
`task dev:setup` in the generated project to sync managed DevBase files and run verification tiers.

The renderer is standard-library Python 3.12+ and never uses the network. The generated project attaches DevBase
through remote GitHub includes and needs no local DevBase checkout.

## 1. Choose a template

List the templates discovered under `templates/bootstrap/`:

```bash
python3 scripts/bootstrap.py list
```

The bootstrap pack owns the renderer, common skeleton and base stack templates `python`, `typescript`, `rust` and
`go`.

The separate `docs-site` and `tauri-rust-gui` changes add the optional `docs-site` and Tauri 2 Rust GUI
`tauri-rust-gui` template trees and extend these docs pages. The docs-site template has its own
[Bootstrap a docs site](bootstrap-docs-site.md) guide. The DevBase skill remains a separate change.

Template directories are discovered dynamically when present without editing the renderer.

## 2. Render the project

Run the renderer from the DevBase checkout root. The example renders the Python template into
`../example-python` and supplies all four renderer inputs:

- `@@PROJECT_NAME@@`;
- `@@COPYRIGHT_HOLDER@@`;
- `@@COPYRIGHT_YEAR@@`;
- the legacy `@@DEVBASE_SOURCE@@` placeholder.

Generated projects use remote includes and store no local checkout source. Values are validated before writes.
Unknown or unresolved placeholders fail closed. Existing files are never overwritten without explicit `--force`.
`--force` replaces only planned destinations while preserving unrelated files:

```bash
python3 scripts/bootstrap.py render python \
  --project example-python \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-python
```

The rendered project contains:

- project-owned configuration and entrypoints: `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml`,
  `mise.toml`;
- the project-owned CI caller `.github/workflows/ci.yml`;
- bilingual initial docs under `docs/en/` and `docs/ru/`;
- a composed `AGENTS.md` with core and Python rules.

Generated projects inherit Conventional Commits 1.0.0 from core agent rules and surface it in `AGENTS.md`,
`README.md` and both docs indexes. The format is `<type>[optional scope]: <description>`.

- Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Use a concise imperative English description with optional body/footer.
- Mark breaking changes with `!` and/or `BREAKING CHANGE:`.
- Use no secrets and no history rewriting.

The rule is a documented convention only. It adds no new gate, hook, tool or commit automation. Commits remain
explicit-operator-command only.

## 3. Sync, check and run fast

The rendered `.devbase/config.toml` omits `source`. The project `taskfile.yml` includes
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`.
The first sync creates `.pre-commit-config.yaml` for local prek hooks.

Run `task dev:setup` once to obtain the selected ref temporarily and sync managed files. Then use the Taskfile
wrappers:

```bash
cd ../example-python
mise install
uv sync --locked
task dev:setup -- --target-commit <full-sha>
task dev:sync -- --dry-run
task dev:check
task fast
```

With mise active, `uv sync --locked` prepares pytest and pytest-xdist for type checking and tests.
Run `task test` to execute both CLI tests in parallel offline. For serial debugging, run
`uv run --locked --offline pytest -n 0`. Each longer tier runs the suite once.

- `task dev:setup` fetches the selected DevBase ref (default `main`) and syncs with no local checkout, symlink or
  `source` path required.
- `task dev:sync -- --dry-run` previews managed changes.
- `task dev:sync` materializes managed files.
- `task dev:check` verifies drift.
- `task fast` runs the DevBase drift check (`task dev:check`), hook validation, mandatory CI `actionlint`/`zizmor`
  checks and selected fast stack checks.

`core.license-policy` (`dev:check-core-license-policy`) runs only in `pre-push` and `full`, never in `fast`. It has no
commit hook. Run the heavier tiers before merge:

```bash
task pre-push
task full
```

`full` is the mandatory merge gate and includes every selected component check mapped under `[profile_checks]`.

For Node projects, use `package-lock.json` for inventory. `npm install` creates it.

Bun is optional/user-installed only with `NOASSERTION`/LGPL caveats. `bun.lock`/`bun.lockb` and lockfile-less
`package.json` trigger nonblocking warnings about incomplete coverage.

## Tauri 2 Rust GUI project

To render the default Rust GUI starter, use the `tauri-rust-gui` template.

Tauri 2 is the default Rust GUI stack. Electron is not included as a dependency or configuration file. Rune is a
future stack to revisit later only, with no Rune crates, files, scripts or implementation.

The template selects `profiles = ["core", "ci", "rust", "typescript"]` and declares `.bootstrap.toml` metadata
(`schema_version = 1`, `agent = "rust"`). The renderer composes `AGENTS.md` from `templates/agents/core.md` (the only
H1) and `templates/agents/rust.md` demoted to H2, including Setext H1 if present. There is no dedicated Tauri agent.
Conventional Commits 1.0.0 is inherited through core rules.

```bash
python3 scripts/bootstrap.py render tauri-rust-gui \
  --project example-tauri \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-tauri
```

### Frontend and pins

The minimal TypeScript + Vite frontend uses Node LTS `26.15.1` with `npm` and committed `package-lock.json` (lockfile
v3). The template includes no Bun dependency, no Bun pin and no Bun lockfile support.

Bun is optional and user-installed only, with `NOASSERTION` and statically linked LGPL caveats outside the
permissive-only tool rule. `core.license-policy` reports incomplete coverage for `bun.lock`, `bun.lockb` and
lockfile-less `package.json` without blocking the build.

Exact pins:

- `@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT);
- `oxfmt` `0.84.0` (MIT);
- `oxlint` `1.99.0` (MIT);
- `typescript` `7.1.2` (Apache-2.0);
- `vite` `7.3.8` (MIT);
- `vitest` `5.1.2` (MIT);
- `tauri` `2.13.1` (Apache-2.0 OR MIT);
- `tauri-build` `2.8.1` (Apache-2.0 OR MIT).

The Tauri crates use Tauri 2-line version constraints `tauri` `2.13.1` and `tauri-build` `2.8.1`. Exact versions are
resolved via `Cargo.lock`.

The rendered `mise.toml` mirrors canonical `"npm:@tauri-apps/cli" = "2.13.1"`,
`"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` pins. `[license]` carries only
`copyright_holder` and `copyright_year` without a `spdx` field.

### Sync and gates

Sync the rendered project and run verification tiers. Install locked npm dependencies with `npm ci` before frontend or
Tauri commands:

```bash
cd ../example-tauri
task dev:setup -- --target-commit <full-sha>
npm ci
task dev:check
task fast
```

The rendered project uses remote Taskfile include and needs no local DevBase checkout, symlink or
`source` path. `task dev:setup` obtains the selected ref (default `main`) temporarily and syncs managed files.

`task fast` runs the DevBase drift check (`task dev:check`), hook validation, mandatory `ci.actionlint` and
`ci.zizmor` checks, `rust.rustfmt`, `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc`.

Run `task pre-push` and `task full` before merge. `pre-push` and `full` add:

- `rust.clippy`;
- `rust.nextest`;
- `rust.deny` (`cargo deny --offline check bans sources`);
- `typescript.vitest`;
- `test` (`npm test` and `cargo nextest run`);
- `dev:check-core-license-policy`
  (`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`).

Both CI checks remain in `fast`, `pre-push` and `full`.

`core.license-policy` runs only in `pre-push` and `full`, never in `fast`. It has no hook. Its findings are advisory.
`deny.toml` is limited to `[bans]` and `[sources]` with no license or advisory rules. These checks remain blocking.

`ci.github` materializes managed `devbase-*.yml` workflows and `.github/actions/devbase-setup/action.yml`. The
project-owned `.github/workflows/ci.yml` caller references local `devbase-fast.yml`, `devbase-pre-push.yml` and
`devbase-full.yml` workflows and is never written by sync. `full` remains the mandatory merge gate.

### Desktop commands, config and signing

Run the desktop development app and build a release bundle with the Tauri 2 CLI commands:

```bash
npm run tauri -- dev
npm run tauri -- build
```

`src-tauri/tauri.conf.json` wires `beforeDevCommand = "npm run dev"`, `beforeBuildCommand = "npm run build"`, `devUrl`
`http://127.0.0.1:1420` and `frontendDist` `../dist`.

Capabilities are deny-by-default. `src-tauri/capabilities/default.json` grants only `core:default` to the `main`
window. Add permissions narrowly.

`src-tauri/icons/` contains only `src-tauri/icons/README.md` with no binary placeholder icons. Generate the expected
icons from a project-owned square PNG with `npm run tauri -- icon path/to/app-icon.png` before Rust tests or builds.
Review the generated Cargo lock separately. Missing crate terms and license conflicts appear in the report
without stopping product tests or publication.

Signing keys stay outside the repository in environment variables or CI secret stores. Use
`TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` plus platform signing secrets for macOS
notarization and Windows certificate signing. Never commit or print key material.

VitePress `1.6.4` docs-site generation and security checks are separate boundaries, not Tauri dependencies. The
selected `ci` profile comes from `ci-pack` and materializes managed workflows and the setup action. See the
[docs-site reference](../reference/docs-site.md) for the separate site template.

## Next steps

- [Bootstrap reference](../reference/bootstrap.md) — CLI, placeholders, validation, common skeleton, templates,
  agent composition and inherited commit rules.
- [Stack profiles](../reference/stacks.md) — per-stack components, checks, tiers, pins and caveats.
- [Gates](../reference/gates.md) and [License policy](../reference/license-policy.md) — tier mapping and the offline
  advisory license report.
- [Configuration](../reference/config.md) — `.devbase/config.toml`, `[license]` and project overrides.

The DevBase skill and root DevBase `AGENTS.md`, root docs and `templates/planning-rules/**` (including
`templates/planning-rules/commits.md`) remain owned by separate changes, including the `conventional-commits` change.
