# Spec Delta

## ADDED Requirements

### Requirement: Stack checks are independent of tier adoption

On the supporting revision after 0.3.0, all stack tier placements and mappings MUST apply
only to consumers using core.gates. Each selected stack check MUST remain directly callable
without tiers, with its documented tool, options, inputs and failure behavior.

#### Scenario: Standalone stack

- **WHEN** a project selects Python, Tombi and CI linters without core.gates
- **THEN** check validation needs no full task and direct checks run without tier definitions
- **AND** a bad source file or missing required executable still fails its check

## MODIFIED Requirements

### Requirement: Tombi respects native per-check overrides

Selected `docs.tombi` MUST retain direct offline lint and format checks and include both in adopted fast and
full tiers. Tree and staged
checks MUST honor native `[[overrides]]` and `[files]` exclusions in project-owned `tombi.toml`.
The native manager MUST pass matching root and nested files to each selected check.

#### Scenario: Preserve vendored formatting

- **WHEN** formatting is disabled for `vendor/**/pyproject.toml` and a matching file violates lint
- **THEN** lint fails and format passes in both scopes without writes

#### Scenario: Reverse the selection and mix files

- **WHEN** a root file disables only lint and a commonly excluded file is staged with it
- **THEN** the root file still fails formatting and the excluded path fails neither check

#### Scenario: Remote advances before resync

- **WHEN** the remote advances after setup
- **THEN** the delivered jobs keep handling nested paths with spaces offline

### Requirement: Rust profile includes nextest and cargo-deny bans/sources

The `rust` profile MUST include `rust.nextest` (pin `cargo-nextest = "0.9.154"`, `cargo nextest run` in
`pre-push`/`full`) and `rust.deny` (pin `cargo-deny = "0.22.3"`, `cargo deny --offline check bans sources` in
`pre-push`/`full`). `rust.deny` MUST manage `deny.toml` from a template containing `[bans]` and `[sources]` only,
without `[licenses]` or `[advisories]`, while `core.license-policy` reports separately.

#### Scenario: Rust preset generates nextest and deny checks

- **WHEN** a tiered project selects the `rust` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-rust-nextest` (`cargo nextest run`, `pre-push`/`full`) and
  `dev:check-rust-deny` (`cargo deny --offline check bans sources`, `pre-push`/`full`), both map in `full`, and
  `deny.toml` is rendered

#### Scenario: deny.toml stays limited to bans and sources

- **WHEN** the rendered `deny.toml` and `rust.deny` hook coverage are inspected
- **THEN** it parses as TOML with `[bans]` and `[sources]` only, contains no `[licenses]` or `[advisories]` section or
  advisory database URL, and neither `rust.nextest` nor `rust.deny` has a hook

#### Scenario: Rust license policy remains authoritative

- **WHEN** `cargo-deny` reports a finding or passes and `core.license-policy` is selected
- **THEN** `core.license-policy` reports separately from cargo-deny and remains mapped in `full` for tier adopters
- **AND** excluding `rust.deny` removes only its bans/sources check and artifact

### Requirement: TypeScript profile provides Oxc, tsc and Vitest components

The new optional `typescript` profile MUST include `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc` and
`typescript.vitest`, materialize `.oxlintrc.json`/`.oxfmtrc.json` templates, and declare checks `oxlint .`,
`oxfmt --check .` and `tsc --noEmit` in `fast`/`full`, `vitest run` in `pre-push`/`full`, plus a `typescript.oxlint`
hook.

#### Scenario: TypeScript preset generates checks, templates and hook

- **WHEN** a tiered project selects the `typescript` profile and runs `dev:sync`
- **THEN** tasks for `oxlint .`, `oxfmt --check .`, `tsc --noEmit` (`fast`/`full`) and `vitest run`
  (`pre-push`/`full`) are generated, `.oxlintrc.json` and `.oxfmtrc.json` are rendered without leftover placeholders,
  the `typescript.oxlint` hook job is present, and every selected check maps in `full`

#### Scenario: TypeScript components are selectable and excludable

- **WHEN** a project selects an individual `typescript.*` component or excludes `typescript.vitest`
- **THEN** only selected artifacts, generated tasks and hook jobs are materialized and unselected components produce
  none

#### Scenario: Vitest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for the `typescript` preset
- **THEN** `dev:check-typescript-vitest` is absent from `fast` and no hook exists for `typescript.oxfmt`,
  `typescript.tsc` or `typescript.vitest`

### Requirement: Python profile includes uv and pytest components

The `python` profile MUST include `python.uv` and `python.pytest` alongside `python.ruff` and `python.ty`.
`python.uv` MUST pin `uv = "0.14.0"` and declare `uv lock --check` in `fast`/`full` with a `python.uv` hook.
`python.pytest` MUST declare `uv run pytest` in pre-push/full without a hook.
DevBase and its Python starter MUST use pytest 9.2.0 and compatible pytest-xdist
from their uv locks. The standalone `"pipx:pytest" = "9.2.0"` pin remains available
for other projects.

#### Scenario: Python preset generates uv and pytest checks

- **WHEN** a tiered project selects the `python` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) and
  `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`), each selected check maps in the root Taskfile to a
  task in `full`, and the `python.uv` hook job is present
- **AND** the Python starter uses one test execution per longer tier even with both task names available

#### Scenario: Python pytest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for a project selecting `python.pytest`
- **THEN** `dev:check-python-pytest` is absent from `fast`, no `pytest` hook job exists, and the hook set stays
  deterministic and file-scoped

#### Scenario: Python components are individually selectable

- **WHEN** a project selects only `python.uv` or excludes `python.pytest` from the `python` preset
- **THEN** only selected component artifacts, generated tasks and hook jobs are materialized and unselected components
  produce none

#### Scenario: Locked project tools are sufficient

- **WHEN** DevBase or a fresh Python starter runs tests with no standalone pytest on PATH
- **THEN** the prepared uv environment provides both the runner and plugin
- **AND** selecting the generic Python component in another project neither forces
  xdist flags nor rewrites that project's dependencies

### Requirement: Go profile provides gofmt, go vet, staticcheck and govulncheck

The new optional `go` profile MUST include `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`. It MUST pin
`go = "1.27.5"`, `staticcheck = "2026.2.2"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`. Checks MUST be
`gofmt -l` (`fast`/`full`, with a `go.fmt` hook), `go vet ./...` (`fast`/`full`), `staticcheck ./...`
(`fast`/`full`) and
`govulncheck ./...` (`full` only, no hook or `pre-push`).

#### Scenario: Go preset generates checks and the gofmt hook

- **WHEN** a tiered project selects the `go` profile and runs `dev:sync`
- **THEN** tasks for `gofmt`, `go vet`, `staticcheck` and `govulncheck` are generated with their declared tiers and
  mapped in `full`, and `go.fmt` runs `gofmt -l` on staged `*.go` files

#### Scenario: Missing Go check mapping is rejected

- **WHEN** a tier adopter’s selected Go component check is omitted from the Taskfile or its mapped task is
  missing from `full`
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

### Requirement: Shell format checks share tracked file selection

With `shell.shfmt` selected, `dev:check-shell-shfmt` directly and in any adopted `fast` and `full` tiers MUST
check existing
regular tracked `.sh` working copies once each. Tree checks MUST exclude
`.git` and `.agents` directories and honor the project exclusion rules
from Taskfile inputs and native hook filters. Explicit paths MUST only narrow the selection. Empty selections
MUST pass without invoking shfmt. Git, configuration and tool failures MUST block the check.

#### Scenario: Installation and explicit paths

- **WHEN** `root.sh`, `a/b/c/two words.sh` and `vendor/tool.sh` are tracked with `vendor/**`
  excluded and untracked scripts appear in `.venv` and `node_modules`
- **THEN** only the first two scripts are checked, including when all paths are explicitly
  supplied with duplicates

#### Scenario: Project indentation

- **WHEN** a consumer excludes `core.editorconfig`, uses four spaces in `.editorconfig`
  and syncs twice at the same base revision
- **THEN** the config bytes survive, the second sync makes no changes and two-space
  indentation in a tracked conditional fails
