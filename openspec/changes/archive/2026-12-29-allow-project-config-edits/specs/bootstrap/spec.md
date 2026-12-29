# Spec Delta

## MODIFIED Requirements

### Requirement: Output paths and overwrite protection are explicit

Rendering MUST reject an output path that exists as a non-directory file. Planned destinations that already exist as
files or symlinks MUST be detected as conflicts before any write; without `--force` the renderer MUST abort without
creating or modifying any destination, including missing files. With `--force`, the renderer MUST overwrite only planned
destinations and MUST preserve unrelated files. Rendering MUST create missing parent directories and MUST NOT delete
unrelated project files.

#### Scenario: Existing files require explicit force

- **WHEN** a rendered project has an edited `taskfile.yml`, a deleted `mise.toml`, an unrelated
  `notes.txt`, and `render` is repeated without `--force`
- **THEN** the command exits non-zero listing conflicts, leaves `taskfile.yml` and `notes.txt` unchanged and does not
  recreate `mise.toml`

#### Scenario: Forced render overwrites planned files only

- **WHEN** the same render is repeated with `--force`
- **THEN** planned destinations are restored to rendered output and `notes.txt` remains untouched

#### Scenario: Output path file is rejected

- **WHEN** `--output` points to an existing regular file
- **THEN** rendering fails closed naming the output path and writes nothing

### Requirement: Common skeleton implements current foundation contracts

The common skeleton MUST provide a root Taskfile with selection and tier tasks, a prek configuration,
mise pins, agents, a CI caller and bilingual guidance. Rendering MUST work offline without a mandatory
checkout parameter. One setup MUST initialize the external runtime and install hooks from the root
`.pre-commit-config.yaml` using native prek.

#### Scenario: Common skeleton renders, parses and preserves gates

- **WHEN** the common skeleton is rendered
- **THEN** TOML and YAML parse deterministically, all required tasks map into full, and bilingual
  README pages link to each other and describe Conventional Commits 1.0.0

#### Scenario: CI caller stays project-owned and invokes managed reusable workflows

- **WHEN** a rendered project syncs CI
- **THEN** managed workflows and setup action are created without rewriting `.github/workflows/ci.yml`

#### Scenario: Stack templates extend the common skeleton

- **WHEN** a stack overlays the common skeleton
- **THEN** it adds its profile, mapped checks, tier wrappers and permissive tools to core and CI
- **AND** the renderer leaves managed destinations to sync

#### Scenario: Common config and tool pins follow foundation contracts

- **WHEN** config and mise are rendered
- **THEN** defaults select core and CI without a local source, provide license holder/year without SPDX,
  project overrides, and pin Task, prek, Python, Gitleaks, Trivy, actionlint and zizmor without Bun

#### Scenario: Common gates and task wiring preserve tiers

- **WHEN** generated entrypoints and gates are inspected
- **THEN** Task flattens the native remote include with a verified local CI override and prek runs offline
- **AND** sync, prek validation, license and both CI checks map into full, CI runs in fast and
  the advisory license task runs only in pre-push and full

#### Scenario: Common CI caller and docs keep boundaries

- **WHEN** the caller and bilingual guidance are rendered
- **THEN** the caller uses local fast, pre-push and full workflows with read-only contents and scoped
  self-repository exceptions, and linked pages retain Conventional Commits guidance without unresolved tokens

### Requirement: Agent instruction templates compose deterministically

DevBase MUST provide `templates/agents/core.md` and stack agent templates. The renderer MUST compose `AGENTS.md` from
core rules plus the template's agent file, demoting optional ATX and Setext H1 headings to H2 while preserving fenced
code and raw template H1s, so rendered `AGENTS.md` has one H1. Optional `.bootstrap.toml` (`schema_version = 1`,
`agent = "<stem>"`) selects an agent file without being materialized; invalid metadata MUST fail closed.

#### Scenario: Python project receives core and Python agent rules

- **WHEN** the Python template is rendered
- **THEN** `AGENTS.md` contains the core H1 heading followed by the demoted `## Python agent rules` H2 heading, has
  exactly one top-level H1, renders the project name placeholder and remains `core.md`-only when a generic template has
  no stack agent file

#### Scenario: Template metadata selects an alternate agent without materializing metadata

- **WHEN** a template contains `.bootstrap.toml` with `schema_version = 1` and `agent = "rust"`
- **THEN** rendered `AGENTS.md` composes core plus demoted `templates/agents/rust.md`, `.bootstrap.toml` is absent from
  the output, and invalid metadata or a missing declared agent fails before any write

#### Scenario: Template tree cannot override composed AGENTS.md

- **WHEN** a template directory contains an `AGENTS.md` file
- **THEN** rendering fails closed and names the forbidden template file

#### Scenario: Setext H1 headings in stack rules are demoted preserving fences

- **WHEN** an optional stack agent file contains a Setext H1 heading outside a fenced code block and `===` text inside
  a fenced code block
- **THEN** rendered `AGENTS.md` keeps only the core ATX H1, converts the stack Setext H1 to a Setext H2 underline, and
  leaves the fenced code block unchanged and deterministic

#### Scenario: Core and stack agent rule sets cover required guidance

- **WHEN** `templates/agents/core.md` and `templates/agents/{python,typescript,rust,go}.md` are inspected
- **THEN** core rules cover OpenSpec workflow, owned paths/dependencies/contracts/tests/serialization, English artifacts
  and no secrets, mandatory `full` gates, deterministic offline hooks without generative review, license policy
  boundary, `dev:sync`/`dev:check` managed-file ownership, project-owned boundaries and Conventional Commits
  1.0.0; stack
  files add guidance without weakening required gates or the commit rule, contain no secrets and use only supported
  placeholders; and raw templates keep their H1

#### Scenario: Agent metadata and composition validation is strict

- **WHEN** `.bootstrap.toml` is present or invalid metadata, symlinks, invalid TOML, wrong `schema_version`, unknown
  keys, invalid agent identifiers or a missing declared agent file are encountered
- **THEN** valid metadata selects `templates/agents/<agent-stem>.md` without hardcoded mapping, is not materialized and
  composes deterministically with a blank line between non-empty sections; absent metadata keeps the default
  `templates/agents/<template>.md` lookup with missing default remaining core-only; and any invalid metadata or missing
  declared agent fails closed before writes

#### Scenario: Agent templates contain no secrets or conflicting gates

- **WHEN** all agent templates are inspected in tests
- **THEN** no secret patterns or unknown placeholders appear and each stack file preserves `full` as the merge gate and
  Taskfile mappings

### Requirement: Python bootstrap template is standard-library-first with uv metadata

The Python starter MUST ship a standard-library argparse CLI and native pytest tests.
Its pyproject and uv lock MUST provide pytest and pytest-xdist as development
dependencies only. It MUST select core, ci and python including python.pytest,
use parallel tests by default, keep tests and advisory licensing out of fast, and
document Conventional Commits 1.0.0.

#### Scenario: Python template renders and runs stdlib smoke offline

- **WHEN** a fresh render runs the CLI with `PYTHONPATH=src` and no third-party packages
- **THEN** it prints the expected greeting offline
- **AND** after locked development setup, `task test` runs the default and named greeting
  tests with multiple workers offline, and both also pass in serial mode

#### Scenario: Python project syncs, checks and maps gates offline

- **WHEN** a rendered project runs explicit local `dev:sync`, `dev:check` and gate
  validation against the reviewed DevBase checkout
- **THEN** all selected core, CI and Python checks map in full, the project-owned
  files keep their bytes and repeating an unchanged sync reports `No changes`
- **AND** pre-push and full each run the pytest suite once and fail on a broken assertion

#### Scenario: Python template declares selected checks pins and exclusions

- **WHEN** the rendered root Taskfile selection, gates, Taskfile, mise, uv files, README and agent rules are inspected
- **THEN** core, ci and python include Ruff check and format, ty, uv lock and pytest,
  with Ruff 0.17.8, ty 1.5.0, uv 0.14.0, pytest 9.2.0 and a compatible locked pytest-xdist
- **AND** `dev:check-python-pytest` and `task test` use the same project environment
  and test options, with no second test invocation or test hook
- **AND** guidance covers locked preparation, serial debugging and Conventional Commits 1.0.0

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
  user-installed guidance only with the `NOASSERTION`/LGPL caveat
- **AND** on supporting revisions after 0.3.0 unsupported Bun or missing npm locks produce audit warnings
- **AND** README explains generation of `package-lock.json` with `npm install` for better coverage

#### Scenario: TypeScript gates map selected checks and pins

- **WHEN** rendered the tier tasks in `taskfile.yml` and `mise.toml` are inspected
- **THEN** `typescript.oxlint`, `typescript.oxfmt-format` and `typescript.tsc` appear in `fast`/`full`,
  `typescript.vitest` appears in `pre-push`/`full`, core/CI checks and pins are present, license policy is absent from
  `fast`, and README surfaces Conventional Commits 1.0.0

### Requirement: Rust bootstrap template uses clap with nextest and bans/sources deny config

`templates/bootstrap/rust/` MUST provide a Cargo binary package with `clap` derive `4.6.10` (MIT OR Apache-2.0),
`src/main.rs`, `src/lib.rs` unit tests, `tests/cli.rs`, README/agent guidance, and `deny.toml` with only `[bans]` and
`[sources]` byte-identical to `stacks/rust/files/deny.toml.tmpl`; `core.license-policy` reports separately. It MUST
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
- **THEN** managed `rustfmt.toml`, `clippy.toml`, `deny.toml`, `LICENSE`, tasks and hooks are present without
  a local DevBase directory,
  components/gates match `core` + `ci` + `rust`, project-owned files are unchanged and no cargo fetch occurs

#### Scenario: Rust template declares guidance checks pins and tiers

- **WHEN** rendered Rust config, gates, taskfile, mise, nextest, README and agent guidance are inspected
- **THEN** `clap` derive guidance covers `anyhow`/`thiserror`/`serde`; `.config/nextest.toml` is project-owned;
  `deny.toml` defines no `[licenses]` or `[advisories]`; gates/taskfile/mise include `rust.rustfmt` in `fast`/`full`
  and `rust.clippy`, `rust.nextest`, `rust.deny` in `pre-push`/`full` with pins `rust = "1.100.1"`,
  `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"` plus core/CI checks and pins; license policy stays out of
  `fast`; and README surfaces Conventional Commits 1.0.0

## ADDED Requirements

### Requirement: Rendered projects use pinned Task inputs and native files

Each rendered stack MUST exercise setup and verification using its root Taskfile, native
settings and reviewed source pin. No project-local DevBase directory or delivery manifest
may be required. Hooks MUST remain deterministic and offline.

#### Scenario: Repeated setup without hidden state

- **WHEN** a fixture with installed tools repeats setup, previews sync and runs check
- **THEN** existing configurations are unchanged and no `.devbase` tree appears
- **AND** neither preview nor check modifies the project

#### Scenario: Required gates and license boundary are preserved

- **WHEN** a fixture with CI and license reporting runs the configured tiers
- **THEN** full includes the mapped checks, CI runs in fast and full, and the advisory report runs
  only in pre-push and full

#### Scenario: Verify provenance, component selection and license metadata

- **WHEN** the fixture verifies the source and selected practices
- **THEN** the reviewed include identifies the exact base and CI uses the matching verified source
- **AND** the Python starter includes pytest and xdist, explicit exclusions in other projects remain effective,
  and the MIT template uses the supplied holder and year

## REMOVED Requirements

### Requirement: Rendered projects sync, check and validate gates offline with v3 provenance

**Reason**: Schema v3 described a removed delivery ledger.

**Migration**: Verify the root Taskfile pin and selected checks in a fresh rendered project.
