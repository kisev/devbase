# Change: Stack expansion for Python, TypeScript, Rust and Go

## Why

DevBase currently exposes `core`, `docs`, `shell`, `python` (`ruff`/`ty`), `rust` (`rustfmt`/`clippy`) and `node`
(`oxlint`/`oxfmt`) profiles over a centralized component catalog. Consuming Python, TypeScript, Rust and Go projects
need a small, composable set of additional stack checks, hooks, tier mappings and pinned permissive tools without
breaking the existing foundation boundaries: additive profiles, `core` always applied, selected-component checks
required in `full`, deterministic offline hooks, centralized catalog metadata, bilingual documentation and recorded
baseline evidence.

This change is the focused stack-only slice. Larger expansion topics (CI, security, bootstrap, docs-site, Tauri and
skills) and license-policy changes (including Bun lockfile support) stay separate.

## What Changes

- **Python profile expansion**: add `python.uv` with `uv lock --check` in `fast`/`full`, a `python.uv` staged-file
  hook, and pin `uv = "0.14.0"`; add `python.pytest` with `uv run pytest` in `pre-push`/`full` (no hook) and pin
  `"pipx:pytest" = "9.2.0"`. `python` remains the preset over `python.ruff`, `python.ty`, `python.uv` and
  `python.pytest`.
- **New optional TypeScript profile**: add `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
  `typescript.vitest`. Materialize `.oxlintrc.json` and `.oxfmtrc.json` templates from `stacks/typescript/files/`,
  declare `oxlint .`, `oxfmt --check .` and `tsc --noEmit` in `fast`/`full`, `vitest run` in `pre-push`/`full`, and a
  `typescript.oxlint` hook. Pin `"npm:typescript" = "7.1.2"` and `"npm:vitest" = "5.1.2"` alongside existing
  `node = "22.24.0"`, `"npm:oxlint" = "1.95.0"` and `"npm:oxfmt" = "0.80.0"`. Node LTS with npm stays the pinned
  default runtime; Bun is not pinned. Preserve the legacy `node` profile and reject colliding `node`/`typescript`
  destinations before writes.
- **Rust profile expansion**: add `rust.nextest` with `cargo nextest run` in `pre-push`/`full` and pin
  `cargo-nextest = "0.9.154"`; add `rust.deny` with `cargo deny --offline check bans sources` in `pre-push`/`full`,
  pin `cargo-deny = "0.22.3"` and manage `deny.toml` from a template limited to `[bans]` and `[sources]` (no
  `[licenses]/[advisories]`). `core.license-policy` remains the authoritative license gate. The `rust` preset becomes
  the set of `rust.rustfmt`, `rust.clippy`, `rust.nextest` and `rust.deny`.
- **New optional Go profile**: add `go.fmt` with `gofmt -l` in `fast`/`full` and a `go.fmt` hook, `go.vet` with
  `go vet ./...` in `fast`/`full`, `go.staticcheck` with `staticcheck ./...` in `fast`/`full` and pin
  `staticcheck = "2026.2.2"`, and `go.govulncheck` with `govulncheck ./...` in `full` only (no hook) via
  `go = "1.27.5"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. Document that `gofmt`/`go vet` ship with Go,
  prefer the standard library, and record the `govulncheck` database/network caveat.
- **Architecture preserved**: keep the centralized catalog `PROFILES`/`COMPONENTS`/`COMPONENT_TOOLS`/`CATALOG` in
  `scripts/devbase.py`, `stacks/<profile>/checks.toml`, `templates/hooks/<component>.yml`, and pins in
  `core/tools.toml` plus `mise.toml`. Do not adopt declarative profile manifests or old component fragments, and do
  not port the old `core/license-policy.toml`.
- **Gates and documentation**: every new check is a selected-component check mapped in `full`; existing required gates
  stay mapped and are not weakened. Update English/Russian docs, stack READMEs, README/AGENTS guidance, offline tests
  and both baseline evidence pages.

## Out of Scope

- CI, security, bootstrap, docs-site, Tauri and skills work: no GitHub Actions workflows, composite actions or workflow
  lint tools; no gitleaks/Trivy security-stage or vulnerability-scanning changes; no bootstrap templates or agent
  instruction packs; no VitePress docs site; no Tauri/Rune GUI template; and no `npx skills` DevBase skill. Those remain
  separate optional changes.
- Bun and license-policy changes: no Bun pin, default runtime or template dependency; no `bun.lock`/`bun.lockb`
  support; no change to `packs/licenses/`, `core.license-policy`, its policy tiers, SPDX evaluation, overrides,
  Trivy `0.77.0` inventory or unsupported-manifest behavior. Bun documentation is limited to an optional user-installed
  caveat, and Bun lockfiles stay fail-closed.
- No declarative `stacks/<profile>/profile.toml`, no `stacks/<profile>/components/*.toml` loader migration and no
  `core/license-policy.toml` port; the centralized catalog remains canonical.
- No gate weakening, no network-dependent or generative hooks, and no network-dependent unit tests. No consuming
  repository is changed. No implementation, tests, docs, configuration, commit or archive is changed in this OpenSpec
  authoring step; implementation is planned in `tasks.md`.

## Capabilities

### New Capabilities

- `stacks`: Python `uv`/`pytest`, new TypeScript (`oxlint`/`oxfmt`/`tsc`/Vitest), Rust `nextest`/`cargo-deny` and new
  Go (`gofmt`/`vet`/`staticcheck`/`govulncheck`) stack components, checks, hooks, exact permissive pins, tier mappings,
  TypeScript/legacy `node` collision handling, Node LTS/npm and Bun guidance, `cargo-deny` boundary, Go
  `govulncheck` caveat, offline tests and baseline evidence.

### Modified Capabilities

- `profiles`: additive profile-catalog requirement for the new optional `typescript`/`go` presets and expanded
  `python`/`rust` presets over the centralized component catalog, while `core` remains mandatory and existing required
  gates stay intact.

## Impact

- Future implementation paths: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `stacks/python/**`,
  `stacks/typescript/**`, `stacks/rust/**`, `stacks/go/**`, `templates/hooks/python.uv.yml`,
  `templates/hooks/typescript.oxlint.yml`, `templates/hooks/go.fmt.yml`, `.devbase/**` generated resync outputs,
  `tests/test_devbase_core.py`, `tests/test_toolchain.py`, `tests/test_stack_python.py`,
  `tests/test_stack_typescript.py`, `tests/test_stack_rust.py`, `tests/test_stack_go.py`,
  `tests/test_templates_hooks.py`, `tests/test_offline_project.py`, `tests/test_docs_examples.py`, `README.md`,
  `AGENTS.md`, `docs/en/**` and `docs/ru/**` including both baseline pages.
- Consuming projects gain optional TypeScript and Go profiles and expanded Python/Rust presets; existing `node`,
  `python` and `rust` behavior remains usable, with selectable components and explicit exclusion. No license policy,
  security stage or CI behavior changes, and no Bun dependency is introduced.
