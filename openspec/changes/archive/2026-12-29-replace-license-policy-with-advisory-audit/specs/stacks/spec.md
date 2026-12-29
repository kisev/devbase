# Spec Delta

## MODIFIED Requirements

### Requirement: Bun is not pinned and remains unsupported by license policy

Bun MUST NOT be pinned in `core/tools.toml` or `mise.toml`, MUST NOT be a default runtime or dependency of DevBase
templates, hooks or checks, and `bun.lock`, `bun.lockb` and lockfile-less `package.json` MUST yield an incomplete
audit on supporting revisions after 0.3.0.
Documentation MAY describe Bun only as an optional user-installed tool with its license caveat:
GitHub reports `NOASSERTION` and statically linked LGPL components.

#### Scenario: Toolchain tables stay Bun-free

- **WHEN** `core/tools.toml`, `mise.toml` and `[profile_tools]` are inspected
- **THEN** no `bun` pin or Bun profile tool exists and the `typescript` profile uses `node` with `npm:typescript`,
  `npm:vitest`, `npm:oxlint` and `npm:oxfmt`

#### Scenario: Bun manifests still fail closed

- **WHEN** the 0.3.0 and advisory revisions inspect Bun locks or a lockfile-less `package.json`
- **THEN** the 0.3.0 pin fails closed, while the advisory revision names the gap and continues

#### Scenario: TypeScript docs state Node LTS default and Bun caveat

- **WHEN** a reader opens the TypeScript stack guidance in either locale
- **THEN** Node LTS with npm is documented as the pinned/default runtime, Bun is optional and user-installed with the
  license caveat, and no Bun lockfile support is claimed

### Requirement: License policy remains unchanged

Stack selection MUST leave the advisory license task in pre-push and full when selected,
outside fast and hooks. Stack components MUST NOT change findings into a pass condition,
introduce their own license policy or duplicate the audit.

#### Scenario: License pack and check semantics stay unchanged

- **WHEN** the change is reviewed or tested
- **THEN** `packs/licenses/` and `core.license-policy` retain advisory behavior, `dev:check-core-license-policy` remains
  in `pre-push`/`full`, absent from `fast`, and has no hook job

#### Scenario: Stack additions do not alter license policy

- **WHEN** `rust.deny` or any TypeScript/Python/Go component is selected
- **THEN** no new license rules, scanner or policy tier are introduced and the license pack fixtures still pass
  with nonblocking outcomes

### Requirement: Rust profile includes nextest and cargo-deny bans/sources

The `rust` profile MUST include `rust.nextest` (pin `cargo-nextest = "0.9.154"`, `cargo nextest run` in
`pre-push`/`full`) and `rust.deny` (pin `cargo-deny = "0.22.3"`, `cargo deny --offline check bans sources` in
`pre-push`/`full`). `rust.deny` MUST manage `deny.toml` from a template containing `[bans]` and `[sources]` only,
without `[licenses]` or `[advisories]`, while `core.license-policy` reports separately.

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
- **THEN** `core.license-policy` remains required and mapped in `full` and reports separately from cargo-deny
- **AND** excluding `rust.deny` removes only its bans/sources check and artifact

### Requirement: Preferred dependency guidance is documented in both locales

Documentation under `docs/en/` and `docs/ru/` with language-switch links and stack READMEs MUST record preferred
dependencies and higher-sprawl alternatives per stack with matching runnable examples, and license review plus
clean-install/binary-start/baseline evidence for each new DevBase pin, separate from advisory consumer results.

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
