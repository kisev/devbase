# Change: Optional bootstrap pack with project templates and agent instructions

## Why

New consuming projects need a deterministic, offline way to start from the current DevBase foundation instead of copying
configuration by hand or resurrecting the old stack-expansion work-in-progress. The foundation already provides
`scripts/devbase.py`, additive profiles and components, must-pass `full` gates, `schema_version = 3` base provenance,
the license policy pack and planning rules. The active `stack-expansion` change adds the Python/TypeScript/Rust/Go
profiles, checks and permissive pins, and the active `ci-pack` change adds the optional `ci` profile, mandatory
`actionlint`/`zizmor` checks and managed reusable GitHub Actions workflows whose project-owned caller stays outside
sync.

Bootstrap is the next optional pack. It must render a small shared project skeleton plus one stack template, compose
project `AGENTS.md` from core and stack agent rules, and keep every generated project compatible with the current
zero-declarative-manifest catalog, license-policy boundary and gate contract. A new shared rule requires every future
commit in DevBase and in projects generated or launched via DevBase to follow Conventional Commits 1.0.0; bootstrap
must surface and test that inheritance in generated projects while the separate active `conventional-commits` change
owns root `AGENTS.md`, root docs and planning-rules text manually. The old work-in-progress mixed bootstrap
with docs-site, Tauri, `npx skills`, Bun as a default, stale `core.secrets`/`core.vulnerabilities` checks, an
`[license] spdx` field and declarative profile/component manifests; this change adapts the bootstrap scope to the
current foundation and leaves those topics to separate changes.

## What Changes

- **Standard-library bootstrap renderer**: add `scripts/bootstrap.py` with `list` and `render` commands, no third-party
  dependencies and no network access. `list` dynamically discovers template directories under `templates/bootstrap/`
  (excluding `_common` and hidden directories) in sorted order, so later docs-site and Tauri templates are discovered
  without renderer edits. `render TEMPLATE` requires `--project`, `--holder`, `--year`, `--devbase-source` and
  `--output`; renders the shared `_common` skeleton plus the selected template tree; substitutes only
  `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and `@@DEVBASE_SOURCE@@`; validates all inputs and
  template destinations; fails closed on unknown or unresolved placeholders; strips `.tmpl` suffixes; and refuses to
  overwrite existing destination files or symlinks unless `--force` is passed explicitly. Output path validation rejects
  non-directory outputs and prevents partial writes when any conflict exists.
- **Shared common project skeleton**: add `templates/bootstrap/_common/` with project-owned `.devbase/config.toml`,
  `.devbase/gates.toml`, `taskfile.yml`, `lefthook.yml`, `mise.toml`, `.github/workflows/ci.yml` and bilingual initial
  `docs/en/README.md`/`docs/ru/README.md` with language-switch links and a Conventional Commits 1.0.0 rule summary.
  `AGENTS.md` is not a template file; the renderer composes it from `templates/agents/core.md` and optional stack
  instructions.
- **Foundation-compatible config and gates**: templates select `core`, `ci` and the stack profile; `.devbase/config.toml`
  uses `[license] copyright_holder`/`copyright_year` without requiring or validating `spdx`, keeps empty
  `[license.policy]` and generic `[overrides]`, and points `source` at `@@DEVBASE_SOURCE@@`. Gates and root task
  wrappers preserve every selected component check in `full`, keep `dev:check-core-license-policy` in `pre-push`/`full`
  only (never `fast`), include mandatory `ci.actionlint` (`dev:check-ci-actionlint`) and `ci.zizmor`
  (`dev:check-ci-zizmor`) from `ci-pack`, and leave no stale `core.secrets`/`core.vulnerabilities` requirements.
- **Project-owned CI caller contract**: the common `.github/workflows/ci.yml` invokes the locally synced reusable
  workflows `devbase-fast.yml`, `devbase-pre-push.yml` and `devbase-full.yml` from `ci-pack` with least-privilege
  permissions, no direct `write-all`, and the local-reference zizmor ignore comment. Sync never writes or manages the
  caller; managed workflows and the composite setup action come from the selected `ci.github` component.
- **Composable agent instructions**: add `templates/agents/core.md` and
  `templates/agents/{python,typescript,rust,go}.md`. The renderer composes `AGENTS.md` from core plus an optional stack
  agent resolved by `templates/agents/<template>.md` or optional `.bootstrap.toml` metadata, keeps the core H1 and
  demotes both ATX and Setext H1 headings in the stack section to H2 while preserving fenced code blocks so rendered
  `AGENTS.md` always has one top-level H1. Core rules cover OpenSpec, owned paths, secrets, mandatory `full`,
  offline deterministic hooks, license policy, sync/check, project-owned vs managed files and Conventional Commits
  1.0.0 for every commit in DevBase and generated/launched projects (types
  `feat`/`fix`/`docs`/`style`/`refactor`/`perf`/`test`/`build`/`ci`/`chore`/`revert`, optional scope, English
  imperative description, optional body/footer, breaking changes via `!` and/or `BREAKING CHANGE` footer, no secrets
  and no history rewriting). Every stack README and the common initial docs surface the same commit rule, and composed
  `AGENTS.md` inherits it from `core.md`; it is a documented convention only, not a new required gate, hook or tool, and
  commits remain explicit-operator-command only. Stack agent files cover
  standard-library-first Python with `argparse`/`unittest` and optional uv/ruff/ty/pytest; TypeScript on Node LTS
  `22.24.0` with `npm`, Oxc/Vitest and optional user-installed Bun caveat; Rust `clap` guidance, cargo-nextest and
  `cargo-deny` bans/sources with `core.license-policy` authoritative; and Go standard-library `flag`/`testing` with
  `gofmt`, `go vet`, `staticcheck` and `govulncheck` caveats. Stack templates never define `AGENTS.md`.
- **Python template**: `templates/bootstrap/python/` with uv project metadata and lockfile, standard-library-only
  `argparse`/`unittest` CLI and tests under `src/app/` and `tests/`, no third-party runtime dependency, the `python`
  profile selected with `python.pytest` excluded, matching gates/taskfile/mise pins and README.
- **TypeScript template**: `templates/bootstrap/typescript/` pinned/defaulted to Node LTS `22.24.0` with `npm`, strict
  `tsconfig.json`, `package.json` scripts and exact `oxlint`/`oxfmt`/`typescript`/`vitest` devDependencies matching
  `core/tools.toml`, `src/index.ts`, Vitest `tests/index.test.ts`, `.gitignore` and README/agent guidance. No Bun pin,
  default, script, `bun.lock`, `bun.lockb` or Bun-based license exception is introduced; Bun remains optional
  user-installed with the `NOASSERTION`/LGPL caveat, and license policy stays fail-closed for Bun manifests and
  lockfile-less `package.json`.
- **Rust template**: `templates/bootstrap/rust/` with a Cargo binary package, `clap` derive guidance, minimal library
  surface and unit/integration tests, project-owned `.config/nextest.toml`, `deny.toml` limited to `[bans]`/`[sources]`
  (byte-compatible with the `stack-expansion` template, no `[licenses]`/`[advisories]`), selected `rust` profile,
  gates/taskfile/mise pins and README/agent guidance. `core.license-policy` remains the authoritative license gate.
- **Go template**: `templates/bootstrap/go/` with `go.mod` (`go 1.27.5`, no `require` block), standard-library CLI in
  `cmd/app/` and reusable behavior/tests in `internal/app/` using `flag` and `testing`, selected `go` profile,
  gates/taskfile/mise pins, and README/agent guidance for `gofmt`, `go vet`, `staticcheck` and the `full`-only
  `govulncheck` offline database/module-cache caveat.
- **Offline tests and later docs/baseline tasks**: plan new `tests/test_bootstrap_contract.py`,
  `tests/test_bootstrap_python.py`, `tests/test_bootstrap_typescript.py`, `tests/test_bootstrap_rust.py` and
  `tests/test_bootstrap_go.py` using only the Python standard library, temporary directories, unreachable-proxy
  environments and isolated fixture sync/check/gates runs with no network or secrets; YAML templates use
  standard-library structural checks rather than optional external tools such as `yq`. Plan later bilingual
  `docs/en`/`docs/ru` base reference and how-to pages, docs tests and baseline evidence in the same change, with owned
  paths, dependencies and serialization points recorded in `tasks.md`; separate docs-site/Tauri changes add their own
  template sections/assertions to those base pages after they exist, and `devbase-skill` owns skill documentation.

## Out of Scope

- Docs-site template, VitePress pin/template work (`1.6.4` later), Tauri 2 GUI template (no Electron; Rune later), and
  the DevBase skill for `npx skills`: separate optional changes. Bootstrap owns the renderer, common skeleton, four base
  stack templates and the base versions of its bilingual bootstrap docs pages/tests; the separate `docs-site` and
  `tauri-rust-gui` changes own their template trees (including `templates/agents/docs-site.md` and Tauri
  `.bootstrap.toml` metadata) and add their own sections and assertions to those base docs pages/tests once the base
  pages land, and `devbase-skill` owns the skill package and skill docs. Bootstrap alone does not ship docs-site, Tauri
  or skill artifacts: the renderer only needs dynamic template discovery and the agent-file/metadata convention so those
  changes can add template directories later without renderer edits.
- Implementing `stack-expansion` profiles/checks/pins/hooks or `ci-pack` profile/checks/pins/managed workflow templates:
  bootstrap consumes their contracts; no `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `stacks/**`,
  `templates/hooks/**` or `packs/licenses/**` edits are planned here.
- `security-pack` profile/components/checks, `core.secrets`/`core.vulnerabilities`, security workflow caller changes
  or scanner behavior. No security profile is selected by bootstrap templates.
- License-policy changes, Bun lockfile support or exemptions, `[license] spdx` validation, declarative
  `profile.toml`/component fragments or loader migration, and core license domain logic.
- Gate weakening, network-dependent hooks or tests, generative LLM/OCR review in hooks, overwriting user files by
  default, or touching consuming repositories.
- Editing root `AGENTS.md`, root documentation or `templates/planning-rules/**` (including
  `templates/planning-rules/commits.md`) for the conventional-commit rule: the separate active `conventional-commits`
  change owns those shared files manually. Bootstrap edits only its templates, generated skeleton/docs/README content,
  tests and planned bootstrap docs, and describes the inherited rule.
- No implementation, tests, documentation, configuration, existing specs, other active changes, commit or archive is
  created or modified by this planning step; only `openspec/changes/bootstrap/` artifacts are authored.

## Capabilities

### New Capabilities

- `bootstrap`: deterministic offline bootstrap renderer (`list`/`render`, dynamic template discovery, four placeholders,
  validation, output path and no-overwrite/`--force` protection), shared common project skeleton and project-owned CI
  caller contract, composable agent instruction templates including inherited Conventional Commits 1.0.0 rules in
  generated projects, Python/TypeScript/Rust/Go stack skeletons, offline smoke tests, bilingual documentation and
  baseline evidence.

### Modified Capabilities

- None. Bootstrap consumes the existing `profiles`, `sync`, `gates`, `licenses` and new `stacks`/`ci` contracts
  unchanged; no foundation or optional-pack delta spec is modified by this change.

## Impact

- Future implementation paths: `scripts/bootstrap.py`, `templates/bootstrap/_common/**`,
  `templates/agents/{core,python,typescript,rust,go}.md`, `templates/bootstrap/{python,typescript,rust,go}/**`,
  `tests/test_bootstrap_contract.py`, `tests/test_bootstrap_python.py`, `tests/test_bootstrap_typescript.py`,
  `tests/test_bootstrap_rust.py`, `tests/test_bootstrap_go.py`, `docs/en/reference/bootstrap.md`,
  `docs/ru/reference/bootstrap.md`, `docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`,
  `docs/en/README.md`, `docs/ru/README.md`, `tests/test_docs_examples.py`,
  `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md`. The separate docs-site/Tauri changes add their
  template trees and additive docs-page sections/tests on top of these base pages; `devbase-skill` adds skill files/pages,
  and the separate `conventional-commits` change owns root `AGENTS.md`, root docs and `templates/planning-rules/**`.
- Consuming projects gain a deterministic local `python3 scripts/bootstrap.py list|render ...` entrypoint that renders
  a project selecting `core` + `ci` + stack profile, composed agent rules (including Conventional Commits 1.0.0 in
  `AGENTS.md`, project `README.md` and bilingual docs) and initial bilingual documentation. After `task dev:sync`,
  rendered projects use the existing component catalog, gates, license policy and `schema_version = 3` provenance without
  new runtime dependencies for the renderer.
- Dependencies: the common skeleton, gates, pins and CI caller encode the `stack-expansion` profile/check/pin contract and
  the `ci-pack` profile/check/managed-workflow and caller contract. Implementation tasks depend on those active contracts
  being implemented/available. Base docs pages/tests are owned here; the separate `docs-site` and `tauri-rust-gui`
  changes consume them additively (their template trees plus additive docs sections/tests), `devbase-skill` owns the
  skill package/pages, and root shared `conventional-commits` files remain owned by that separate change. Bootstrap docs
  and tests must not claim bootstrap alone ships docs-site, Tauri or skill artifacts.
