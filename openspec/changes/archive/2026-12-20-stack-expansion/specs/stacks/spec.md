# Stacks Specification (delta)

## Purpose

Defines the expanded Python and Rust profiles and the new optional TypeScript and Go profiles over the centralized
DevBase component catalog, including executable checks, hooks, tiers, exact permissive pins, compatibility,
preferred-dependency guidance, offline tests and baseline evidence.

## ADDED Requirements

### Requirement: Python profile includes uv and pytest components

The `python` profile MUST include `python.uv` and `python.pytest` alongside `python.ruff` and `python.ty`.
`python.uv` MUST pin `uv = "0.14.0"` and declare `uv lock --check` in `fast`/`full` with a `python.uv` hook;
`python.pytest` MUST pin `"pipx:pytest" = "9.2.0"` and declare `uv run pytest` in `pre-push`/`full` without a hook.

#### Scenario: Python preset generates uv and pytest checks

- **WHEN** a project selects the `python` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) and
  `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`), each selected check maps under `[profile_checks]` to a
  task in `full`, and the `python.uv` hook job is present

#### Scenario: Python pytest stays out of fast and commit hooks

- **WHEN** gates and lefthook output are rendered for a project selecting `python.pytest`
- **THEN** `dev:check-python-pytest` is absent from `fast`, no `pytest` hook job exists, and the hook set stays
  deterministic and file-scoped

#### Scenario: Python components are individually selectable

- **WHEN** a project selects only `python.uv` or excludes `python.pytest` from the `python` preset
- **THEN** only selected component artifacts, generated tasks and hook jobs are materialized and unselected components
  produce none

### Requirement: TypeScript profile provides Oxc, tsc and Vitest components

The new optional `typescript` profile MUST include `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest`, materialize `.oxlintrc.json`/`.oxfmtrc.json` templates, and declare checks `oxlint .`,
`oxfmt --check .` and `tsc --noEmit` in `fast`/`full`, `vitest run` in `pre-push`/`full`, plus a `typescript.oxlint`
hook.

#### Scenario: TypeScript preset generates checks, templates and hook

- **WHEN** a project selects the `typescript` profile and runs `dev:sync`
- **THEN** tasks for `oxlint .`, `oxfmt --check .`, `tsc --noEmit` (`fast`/`full`) and `vitest run`
  (`pre-push`/`full`) are generated, `.oxlintrc.json` and `.oxfmtrc.json` are rendered without leftover placeholders,
  the `typescript.oxlint` hook job is present, and every selected check maps in `full`

#### Scenario: TypeScript components are selectable and excludable

- **WHEN** a project selects an individual `typescript.*` component or excludes `typescript.vitest`
- **THEN** only selected artifacts, generated tasks and hook jobs are materialized and unselected components produce
  none

#### Scenario: Vitest stays out of fast and commit hooks

- **WHEN** gates and lefthook output are rendered for the `typescript` preset
- **THEN** `dev:check-typescript-vitest` is absent from `fast` and no hook exists for `typescript.oxfmt`,
  `typescript.tsc` or `typescript.vitest`

### Requirement: TypeScript toolchain pins Node LTS with npm

The `typescript` profile MUST use existing `node = "22.24.0"` with npm as the pinned default runtime and MUST pin
`"npm:typescript" = "7.1.2"`, `"npm:vitest" = "5.1.2"`, `"npm:oxlint" = "1.95.0"` and `"npm:oxfmt" = "0.80.0"` in the
canonical tool table and project toolchain mirror, without pinning Bun.

#### Scenario: TypeScript toolchain pins are canonical and Bun-free

- **WHEN** `core/tools.toml`, `mise.toml` and `[profile_tools]` are inspected for the `typescript` profile
- **THEN** `node = "22.24.0"` and the four npm tool pins match between canonical and project toolchain metadata, the
  profile tool list contains those five tools, and no `bun` pin or Bun profile tool exists

### Requirement: Legacy node profile and TypeScript collisions fail closed

The existing `node` profile and `node.oxlint`/`node.oxfmt` components MUST remain unchanged. Selecting effective
components that materialize the same destination, including `node` with `typescript`, `node.oxlint` with
`typescript.oxlint`, or `node.oxfmt` with `typescript.oxfmt`, MUST fail closed before writing with an error naming the
colliding destination and components, never silently overwriting, merging or sharing.

#### Scenario: Legacy node preset continues independently

- **WHEN** a project selects only the `node` profile
- **THEN** its `.oxlintrc.json`, `.oxfmtrc.json`, `oxlint`/`oxfmt` checks, tiers and `node.oxlint` hook are unchanged

#### Scenario: Selecting node and TypeScript together is rejected before writes

- **WHEN** a project selects both `node` and `typescript` profiles (or the conflicting individual components) and runs
  sync or check
- **THEN** the command exits non-zero before writing, names the colliding destination (`.oxlintrc.json` or
  `.oxfmtrc.json`) and both components, and leaves project files unchanged

#### Scenario: Excluding conflicting components resolves the selection

- **WHEN** a project excludes the conflicting component from one side, for example `node.oxlint`/`node.oxfmt`, so the
  effective selection has unique destinations
- **THEN** sync succeeds with the remaining components and no duplicate destination is materialized

### Requirement: Bun is not pinned and remains unsupported by license policy

Bun MUST NOT be pinned in `core/tools.toml` or `mise.toml`, MUST NOT be a default runtime or dependency of DevBase
templates, hooks or checks, and `bun.lock`, `bun.lockb` and lockfile-less `package.json` MUST remain fail-closed in
`core.license-policy`. Documentation MAY describe Bun only as an optional user-installed tool with its license caveat:
GitHub reports `NOASSERTION` and statically linked LGPL components, outside the permissive allow-tier toolchain.

#### Scenario: Toolchain tables stay Bun-free

- **WHEN** `core/tools.toml`, `mise.toml` and `[profile_tools]` are inspected
- **THEN** no `bun` pin or Bun profile tool exists and the `typescript` profile uses `node` with `npm:typescript`,
  `npm:vitest`, `npm:oxlint` and `npm:oxfmt`

#### Scenario: Bun manifests still fail closed

- **WHEN** a project contains `bun.lock`, `bun.lockb` or lockfile-less `package.json` and the license policy check runs
- **THEN** it exits non-zero naming the unsupported manifest, preserving the existing fail-closed contract

#### Scenario: TypeScript docs state Node LTS default and Bun caveat

- **WHEN** a reader opens the TypeScript stack guidance in either locale
- **THEN** Node LTS with npm is documented as the pinned/default runtime, Bun is optional and user-installed with the
  license caveat, and no Bun lockfile support is claimed

### Requirement: License policy remains unchanged

This change MUST NOT modify `packs/licenses/`, `core.license-policy`, its `pre-push`/`full` tier placement, no-hook
rule, SPDX evaluation, overrides or unsupported-manifest behavior. Trivy `0.77.0` MUST remain the only license inventory
scanner, and stack additions MUST NOT duplicate or relax license policy.

#### Scenario: License pack and check semantics stay unchanged

- **WHEN** the change is reviewed or tested
- **THEN** `packs/licenses/` and `core.license-policy` behavior is unchanged, `dev:check-core-license-policy` remains
  in `pre-push`/`full`, absent from `fast`, and has no hook job

#### Scenario: Stack additions do not alter license policy

- **WHEN** `rust.deny` or any TypeScript/Python/Go component is selected
- **THEN** no new license rules, scanner or policy tier are introduced and the license pack fixtures still pass
  unchanged

### Requirement: Rust profile includes nextest and cargo-deny bans/sources

The `rust` profile MUST include `rust.nextest` (pin `cargo-nextest = "0.9.154"`, `cargo nextest run` in
`pre-push`/`full`) and `rust.deny` (pin `cargo-deny = "0.22.3"`, `cargo deny --offline check bans sources` in
`pre-push`/`full`). `rust.deny` MUST manage `deny.toml` from a template containing `[bans]` and `[sources]` only,
without `[licenses]` or `[advisories]`, while `core.license-policy` remains authoritative.

#### Scenario: Rust preset generates nextest and deny checks

- **WHEN** a project selects the `rust` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-rust-nextest` (`cargo nextest run`, `pre-push`/`full`) and
  `dev:check-rust-deny` (`cargo deny --offline check bans sources`, `pre-push`/`full`), both map in `full`, and
  `deny.toml` is rendered

#### Scenario: deny.toml stays limited to bans and sources

- **WHEN** the rendered `deny.toml` and `rust.deny` hook coverage are inspected
- **THEN** it parses as TOML with `[bans]` and `[sources]` only, contains no `[licenses]` or `[advisories]` section or
  advisory database URL, and neither `rust.nextest` nor `rust.deny` has a hook

#### Scenario: Rust license policy remains authoritative

- **WHEN** `cargo-deny` reports a finding or passes and `core.license-policy` is selected
- **THEN** `core.license-policy` remains required and mapped in `full` and its result is not replaced by `cargo-deny`;
  excluding `rust.deny` removes only its bans/sources check and artifact

### Requirement: Go profile provides gofmt, go vet, staticcheck and govulncheck

The new optional `go` profile MUST include `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`. It MUST pin
`go = "1.27.5"`, `staticcheck = "2026.2.2"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. Checks MUST be
`gofmt -l` (`fast`/`full`, with a `go.fmt` hook), `go vet ./...` (`fast`/`full`), `staticcheck ./...` (`fast`/`full`) and
`govulncheck ./...` (`full` only, no hook or `pre-push`).

#### Scenario: Go preset generates checks and the gofmt hook

- **WHEN** a project selects the `go` profile and runs `dev:sync`
- **THEN** tasks for `gofmt`, `go vet`, `staticcheck` and `govulncheck` are generated with their declared tiers and
  mapped in `full`, and `go.fmt` runs `gofmt -l` on staged `*.go` files

#### Scenario: Missing Go check mapping is rejected

- **WHEN** a selected Go component check is omitted from `[profile_checks]` or its mapped task is missing from `full`
- **THEN** gate validation fails non-zero and names the missing Go check key

#### Scenario: govulncheck is full-only with a documented database caveat

- **WHEN** gates, hooks and Go documentation are inspected
- **THEN** `govulncheck ./...` appears in `full` only, has no hook or `pre-push` entry, docs state the vulnerability
  database/network caveat and offline cache/mirror behavior, and an unreachable database is treated as a failure
  rather than a passing scan; offline unit fixtures do not invoke `govulncheck` or require network

#### Scenario: Go components are selectable and Go basics are documented

- **WHEN** a project selects or excludes individual Go components, or reads Go guidance in either locale
- **THEN** only selected components materialize tasks/hooks, and docs state that `gofmt` and `go vet` ship with Go and
  recommend standard-library-first dependencies

### Requirement: Preferred dependency guidance is documented in both locales

Documentation under `docs/en/` and `docs/ru/` with language-switch links and stack READMEs MUST record preferred
dependencies and higher-sprawl alternatives per stack with matching runnable examples, and the permissive-license plus
clean-install/binary-start/baseline evidence rule for every new pin.

#### Scenario: Both locales describe per-stack preferred guidance

- **WHEN** a reader opens the stack guidance and reference pages in either locale
- **THEN** they find equivalent guidance covering Python `uv`/`ruff`/`ty`/`pytest` with explicit rejected
  higher-sprawl alternatives (no duplicate environment/lockfile manager, lint/format stack, type checker or test
  runner, and no third-party runtime dependencies for standard-library starters), one TypeScript Oxc stack plus `tsc`
  and Vitest on Node LTS/npm with the Bun optional caveat, Rust `clap`/`cargo-nextest` and the `cargo-deny` boundary,
  Go standard-library-first guidance and the `govulncheck` caveat, runnable examples and language-switch links,
  verified offline by documentation tests

#### Scenario: Documentation has no stale Bun default or lockfile claims

- **WHEN** English and Russian stack documentation is checked
- **THEN** Node LTS/npm is described as the pinned/default runtime, Bun is only optional and user-installed with the
  license caveat, and no `bun.lock` support or Bun pin claim appears

### Requirement: Stack expansion has offline tests and baseline evidence

Each expanded or new stack MUST have offline tests covering preset equivalence, component selection/exclusion,
generated task names and tiers, hooks, gate mappings, template rendering, pin/backend metadata, collision behavior and
documented examples without network or secrets. Both baseline pages MUST record exact commands, exit codes and
durations for clean install/binary starts of new tools, stack checks, sync/check, gates, tiers and validation.

#### Scenario: Offline stack suites cover all four stacks

- **WHEN** the unit suite runs offline in the repository checkout
- **THEN** Python, TypeScript, Rust and Go stack fixtures verify profiles, components, checks, hooks, templates, pins
  and collision behavior without network access or secrets

#### Scenario: Both baselines record executed evidence

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record exact commands, exit codes and durations for clean toolchain install and binary
  starts of new pins, stack checks, `task dev:sync -- --dry-run`, `task dev:check`, gates, `task fast`,
  `task pre-push`, `task full`, `task dev:measure`, the full unit suite, lint/format/type checks and
  `openspec validate --all`, with no failed command hidden and unchanged required gates in `full`

#### Scenario: Advisory verify closeout is recorded

- **WHEN** the change is ready for archive
- **THEN** the advisory `openspec-verify-change` (`opsx verify`) result is recorded and CRITICAL findings are fixed;
  `task full` and `openspec validate --all` remain required and commit/archive still requires explicit operator
  approval
