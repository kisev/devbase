# Bootstrap a project

**Language:** English | [Русский](../../ru/how-to/bootstrap-project.md)

Use the bootstrap pack to render a deterministic offline project skeleton from a local DevBase checkout, then sync the
managed DevBase files and run the verification tiers. The renderer is standard-library Python 3.12+ and never uses
the network.

## 1. Choose a template

List the templates discovered under `templates/bootstrap/`:

```bash
python3 scripts/bootstrap.py list
```

The bootstrap pack owns the renderer, common skeleton and base stack templates `python`, `typescript`, `rust` and
`go`; the separate `docs-site` and `tauri-rust-gui` changes add the optional `docs-site` and Tauri 2 Rust GUI
`tauri-rust-gui` template trees and extend these docs pages. The docs-site template has its own
[Bootstrap a docs site](bootstrap-docs-site.md) guide, and the DevBase skill remains a separate change; template
directories are discovered dynamically when present without editing the renderer.

## 2. Render the project

Run the renderer from the DevBase checkout root. The example renders the Python template into `../example-python` and
supplies all four placeholders (`@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and
`@@DEVBASE_SOURCE@@`). Values are validated before writes; unknown or unresolved placeholders fail closed, existing
files are never overwritten without explicit `--force`, and `--force` replaces only planned destinations while
preserving unrelated files:

```bash
python3 scripts/bootstrap.py render python \
  --project example-python \
  --holder "Example Organization" \
  --year 2026 \
  --devbase-source ../devbase \
  --output ../example-python
```

The rendered project contains project-owned configuration and entrypoints (`.devbase/config.toml`,
`.devbase/gates.toml`, `taskfile.yml`, `lefthook.yml`, `mise.toml`), the project-owned CI caller
`.github/workflows/ci.yml`, bilingual initial docs under `docs/en/` and `docs/ru/` and a composed `AGENTS.md` with
core and Python rules. Generated projects inherit Conventional Commits 1.0.0 from the core agent rules and surface it
in `AGENTS.md`, `README.md` and both docs indexes: `<type>[optional scope]: <description>` with type `feat`, `fix`,
`docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`, concise imperative English
description, optional body/footer, `!` and/or `BREAKING CHANGE:` for breaking changes, no secrets and no history
rewriting. The rule is a documented convention only, with no new gate, hook, tool or commit automation, and commits
remain explicit-operator-command only.

## 3. Sync, check and run fast

The rendered `.devbase/config.toml` points `source` at the local DevBase checkout. Run the initial explicit local
sync once with the source CLI, then use the Taskfile wrappers:

```bash
cd ../example-python
python3 ../devbase/scripts/devbase.py sync --project .
task dev:check
task fast
```

`task dev:sync` previews with `task dev:sync -- --dry-run`, materializes managed files and verifies drift with
`task dev:check`. `task fast` runs the DevBase drift check (`task dev:check`), hook validation, mandatory CI
`actionlint`/`zizmor` checks and the selected fast stack checks. `core.license-policy`
(`dev:check-core-license-policy`) runs only in `pre-push` and `full`, never in `fast`, and has no commit hook. Run the
heavier tiers before merge:

```bash
task pre-push
task full
```

`full` is the mandatory merge gate and includes every selected component check mapped under `[profile_checks]`.
Generate a lockfile before the license policy check for Node projects (`npm install` creates `package-lock.json`);
Bun is optional/user-installed only with `NOASSERTION`/LGPL caveats, and `bun.lock`/`bun.lockb` and lockfile-less
`package.json` stay unsupported and fail-closed.

## Tauri 2 Rust GUI project

To render the default Rust GUI starter, use the `tauri-rust-gui` template. Tauri 2 is the default Rust GUI stack;
Electron is not included as a dependency or configuration file; Rune is a future stack to revisit later only, with no
Rune crates, files, scripts or implementation. The template selects
`profiles = ["core", "ci", "rust", "typescript"]` and declares `.bootstrap.toml` metadata (`schema_version = 1`,
`agent = "rust"`), so the renderer composes `AGENTS.md`
from `templates/agents/core.md` (the only H1) and `templates/agents/rust.md` demoted (including Setext H1 if present) to
H2; there is no dedicated Tauri agent, and Conventional Commits 1.0.0 is inherited through the core rules.

```bash
python3 scripts/bootstrap.py render tauri-rust-gui \
  --project example-tauri \
  --holder "Example Organization" \
  --year 2026 \
  --devbase-source ../devbase \
  --output ../example-tauri
```

The minimal TypeScript + Vite frontend uses Node LTS `22.24.0` with `npm` and committed `package-lock.json` (lockfile
v3); the template includes no Bun dependency, no Bun pin and no Bun lockfile support. Bun is optional and user-installed
only, with `NOASSERTION` and statically linked LGPL caveats outside the permissive-only tool rule; `bun.lock`,
`bun.lockb` and lockfile-less `package.json` stay unsupported and fail-closed in `core.license-policy`. Exact pins are
`@tauri-apps/cli` `2.13.1` (Apache-2.0 OR MIT), `oxfmt` `0.80.0` (MIT), `oxlint` `1.95.0` (MIT), `typescript` `7.1.2`
(Apache-2.0), `vite` `8.4.4` (MIT), `vitest` `5.1.2` (MIT), `tauri` `2.13.1` (Apache-2.0 OR MIT) and `tauri-build`
`2.8.1` (Apache-2.0 OR MIT). The Tauri crates use Tauri 2-line version constraints `tauri` `2.13.1` and `tauri-build`
`2.8.1`, with exact versions resolved via `Cargo.lock`. The rendered `mise.toml` mirrors the canonical
`"npm:@tauri-apps/cli" = "2.13.1"`, `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"` pins;
`[license]` carries only `copyright_holder` and `copyright_year` without a `spdx` field.

Sync the rendered project and run the verification tiers, installing locked npm dependencies with `npm ci` before
frontend or Tauri commands:

```bash
cd ../example-tauri
python3 ../devbase/scripts/devbase.py sync --project .
npm ci
task dev:check
task fast
```

`task fast` runs the DevBase drift check (`task dev:check`), hook validation, mandatory `ci.actionlint` and
`ci.zizmor` checks, `rust.rustfmt`, `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc`. Run
`task pre-push` and `task full` before merge; `pre-push` and `full` add `rust.clippy`, `rust.nextest`, `rust.deny`
(`cargo deny --offline check bans sources`), `typescript.vitest`, `test` (`npm test` and `cargo nextest run`) and
`dev:check-core-license-policy` (`python3 .devbase/packs/licenses/license_policy.py licenses --project .`); both CI
checks remain in `fast`, `pre-push` and `full`. `core.license-policy` runs only in `pre-push` and `full`, never in
`fast`, with no hook, and stays the authoritative license gate; `deny.toml` is limited to `[bans]` and `[sources]`
with no license or advisory rules. `ci.github` materializes the managed `devbase-*.yml` workflows and
`.github/actions/devbase-setup/action.yml`; the project-owned `.github/workflows/ci.yml` caller references the local
`devbase-fast.yml`, `devbase-pre-push.yml` and `devbase-full.yml` workflows and is never written by sync. `full`
remains the mandatory merge gate.

Run the desktop development app and build a release bundle with the Tauri 2 CLI commands:

```bash
npm run tauri -- dev
npm run tauri -- build
```

`src-tauri/tauri.conf.json` wires `beforeDevCommand = "npm run dev"`, `beforeBuildCommand = "npm run build"`, `devUrl`
`http://127.0.0.1:1420` and `frontendDist` `../dist`. Capabilities are deny-by-default:
`src-tauri/capabilities/default.json` grants only `core:default` to the `main` window, so add permissions narrowly.
`src-tauri/icons/` contains only `src-tauri/icons/README.md` with no binary placeholder icons; generate the expected
icons from a project-owned square PNG with `npm run tauri -- icon path/to/app-icon.png`. Signing keys stay outside the
repository in environment variables or CI secret stores: use `TAURI_SIGNING_PRIVATE_KEY` and
`TAURI_SIGNING_PRIVATE_KEY_PASSWORD` plus platform signing secrets for macOS notarization and Windows certificate
signing, and never commit or print key material.

VitePress `1.6.4` docs-site generation and security checks are separate boundaries, not Tauri dependencies; the
selected `ci` profile comes from `ci-pack` and materializes the managed workflows and setup action. See the
[docs-site reference](../reference/docs-site.md) for the separate site template.

## Next steps

- [Bootstrap reference](../reference/bootstrap.md) — CLI, placeholders, validation, common skeleton, templates,
  agent composition and inherited commit rules.
- [Stack profiles](../reference/stacks.md) — per-stack components, checks, tiers, pins and caveats.
- [Gates](../reference/gates.md) and [License policy](../reference/license-policy.md) — tier mapping and the
  offline dependency license gate.
- [Configuration](../reference/config.md) — `.devbase/config.toml`, `[license]`, `[license.policy]` and overrides.

The DevBase skill and root DevBase `AGENTS.md`, root docs and `templates/planning-rules/**` (including
`templates/planning-rules/commits.md`) remain owned by separate changes, including the `conventional-commits` change.
