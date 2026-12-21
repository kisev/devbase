# bootstrap specification delta

## MODIFIED Requirements

### Requirement: TypeScript bootstrap template uses Node LTS and npm without pinning Bun

`templates/bootstrap/typescript/` MUST provide strict TypeScript project files, tests and README/agent guidance for
Node LTS `26.15.1` with `npm` as pinned/default runtime and package manager. It MUST select profiles `core`, `ci` and
`typescript`, pin exact devDependencies matching `core/tools.toml` with no runtime dependencies, map the selected
TypeScript checks in their tiers plus core/CI checks, and MUST NOT pin, default to, ship or depend on Bun.

#### Scenario: TypeScript template renders strict layout and pins

- **WHEN** the TypeScript template is rendered
- **THEN** `package.json`/`tsconfig.json` parse, pins match `core/tools.toml`, Node `26.15.1` and npm are default, no
  Bun lockfile or dependency exists, and README/agent guidance document the Oxc/Vitest tools and Bun caveat

#### Scenario: TypeScript project syncs and checks without npm install

- **WHEN** the rendered TypeScript project runs explicit local `dev:sync`, `dev:check` and `gates` offline without
  installing npm packages
- **THEN** managed `.oxlintrc.json`, `.oxfmtrc.json`, `LICENSE`, hooks and tasks materialize, components/gates match
  `core` + `ci` + `typescript`, project-owned files are unchanged and repeat sync reports `No changes`

#### Scenario: TypeScript template file layout and package contract

- **WHEN** rendered TypeScript template files are inspected
- **THEN** `package.json.tmpl`, `tsconfig.json.tmpl`, `src/index.ts.tmpl`, Vitest `tests/index.test.ts.tmpl`,
  `.gitignore`, README and agent guidance exist; `package.json` declares `engines.node = "26.15.1"`, an npm engine
  range, scripts for `oxlint .`, `oxfmt .`, `oxfmt --check .`, `tsc --noEmit`, `vitest run`, `tsc -p tsconfig.json` and
  a combined check, and exact devDependencies `oxfmt = "0.84.0"`, `oxlint = "1.99.0"`, `typescript = "7.1.2"` and
  `vitest = "5.1.2"` with no runtime dependencies

#### Scenario: TypeScript Bun boundary and license guidance

- **WHEN** the template tree, README/agent guidance and license inputs are inspected
- **THEN** no `bun` mise pin, `bun.lock`/`bun.lockb`, Bun script or `node_modules` exists; Bun documentation is optional
  user-installed guidance only with the `NOASSERTION`/LGPL caveat; license policy stays fail-closed for Bun manifests
  and lockfile-less `package.json`; and README instructs generating `package-lock.json` with `npm install` before the
  license check

#### Scenario: TypeScript gates map selected checks and pins

- **WHEN** rendered `.devbase/gates.toml`, `taskfile.yml` and `mise.toml` are inspected
- **THEN** `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc` appear in `fast`/`full`,
  `typescript.vitest` appears in `pre-push`/`full`, core/CI checks and pins are present, license policy is absent from
  `fast`, and README surfaces Conventional Commits 1.0.0

### Requirement: Rust bootstrap template uses clap with nextest and bans/sources deny config

`templates/bootstrap/rust/` MUST provide a Cargo binary package with `clap` derive `4.6.10` (MIT OR Apache-2.0),
`src/main.rs`, `src/lib.rs` unit tests, `tests/cli.rs`, README/agent guidance, and `deny.toml` with only `[bans]` and
`[sources]` byte-identical to `stacks/rust/files/deny.toml.tmpl`; `core.license-policy` remains authoritative. It MUST
select profiles `core`, `ci` and `rust`, map selected Rust checks in declared tiers plus core/CI checks, and surface
Conventional Commits 1.0.0.

#### Scenario: Rust template renders clap sources, nextest and deny boundary

- **WHEN** the Rust template is rendered
- **THEN** Cargo/nextest/deny TOML parses, `clap` derive and library/integration tests are present, `deny.toml` matches
  the stack template byte-for-byte and defines no license or advisory rules, and README/agent guidance documents
  `cargo nextest run`, `cargo deny --offline check bans sources` and `core.license-policy`

#### Scenario: Rust project syncs and checks offline without cargo network

- **WHEN** the rendered Rust project runs explicit local `dev:sync`, `dev:check` and `gates` with network proxies
  unreachable
- **THEN** managed `rustfmt.toml`, `clippy.toml`, `deny.toml`, `LICENSE`, tasks and hooks materialize/record in manifest
  schema v3, components/gates match `core` + `ci` + `rust`, project-owned files are unchanged and no cargo fetch occurs

#### Scenario: Rust template declares guidance checks pins and tiers

- **WHEN** rendered Rust config, gates, taskfile, mise, nextest, README and agent guidance are inspected
- **THEN** `clap` derive guidance covers `anyhow`/`thiserror`/`serde`; `.config/nextest.toml` is project-owned;
  `deny.toml` defines no `[licenses]` or `[advisories]`; gates/taskfile/mise include `rust.rustfmt` in `fast`/`full`
  and `rust.clippy`, `rust.nextest`, `rust.deny` in `pre-push`/`full` with pins `rust = "1.100.1"`,
  `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"` plus core/CI checks and pins; license policy stays out of
  `fast`; and README surfaces Conventional Commits 1.0.0
