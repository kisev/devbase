# Bootstrap Specification (delta)

## Purpose

Defines the optional bootstrap pack: the standard-library offline project renderer, the shared project skeleton and
project-owned CI caller contract, composable agent instructions, Python/TypeScript/Rust/Go base stack templates, offline
smoke tests, base bilingual documentation and baseline evidence. It consumes the existing foundation and the
`stack-expansion`/`ci-pack` contracts unchanged. Bootstrap owns the renderer, common skeleton, four base templates and
the base bootstrap docs pages/tests; docs-site and Tauri remain separate changes that add their template trees and
additive sections/tests to those pages once they land, and `npx skills`/skill docs remain the separate `devbase-skill`
change. Bootstrap MUST NOT claim it alone ships docs-site, Tauri or skill artifacts.

## ADDED Requirements

### Requirement: Bootstrap renderer is a standard-library offline CLI with dynamic template discovery

DevBase MUST provide `scripts/bootstrap.py`, a Python 3.12+ standard-library-only offline CLI with `list` and `render`
subcommands. `list` MUST dynamically discover sorted template directories under `templates/bootstrap/`, excluding
`_common` and hidden directories, without a hardcoded allowlist. `render TEMPLATE` MUST require `--project`, `--holder`,
`--year`, `--devbase-source` and `--output`, accept only `--force` for overwrite, be deterministic, use only local files
offline.

#### Scenario: List discovers shipped and future templates deterministically

- **WHEN** `python3 scripts/bootstrap.py list` runs twice against the repository or against a temporary source tree
  containing `_common`, `.hidden`, `extra-stack` and stack template directories
- **THEN** both runs print identical sorted names, omit `_common` and hidden directories, and include the discovered
  `extra-stack` template without editing the renderer

#### Scenario: Unknown template fails closed before writing

- **WHEN** `render` is called with a template name that is not a discovered directory
- **THEN** the command exits non-zero naming the unknown template and available templates, and creates no output files

#### Scenario: Rendering is deterministic and offline

- **WHEN** the same template and inputs are rendered twice into separate output directories with network proxies
  unreachable
- **THEN** both output trees are byte-identical and no network access occurs

#### Scenario: Render requires explicit inputs and force-only overwrite

- **WHEN** `render` is invoked without a required argument or with any overwrite option other than `--force`
- **THEN** it exits non-zero naming the missing or unsupported option and writes no files

### Requirement: Placeholders and inputs are validated fail-closed

The renderer MUST support only `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and
`@@DEVBASE_SOURCE@@` placeholders in UTF-8 text, strip `.tmpl` suffixes, and fail closed before writing on unknown or
unresolved `@@...@@` tokens. Inputs and template destinations MUST be validated fail-closed, and template trees MUST NOT
define `AGENTS.md`.

#### Scenario: Supported placeholders are replaced in every rendered file

- **WHEN** a template containing all four supported placeholders and a `.tmpl` file is rendered
- **THEN** destination names lose `.tmpl`, all four values appear in rendered output and no `@@...@@` token remains

#### Scenario: Unknown placeholder or invalid value fails without writes

- **WHEN** a template contains `@@UNKNOWN_TOKEN@@` or an unresolved `@@...@@` token, or `render` is called with an empty
  value, a multi-line value or a two-digit year
- **THEN** rendering fails non-zero naming the token or invalid input, and the output directory is not modified

#### Scenario: Input validation enforces patterns and quoting rules

- **WHEN** `project` does not match `[A-Za-z0-9][A-Za-z0-9._-]*`, an input is empty, multi-line or contains control
  characters, `year` is not four digits, or holder/source contains double quotes or backslashes
- **THEN** rendering fails non-zero naming the invalid input and does not modify the output directory

#### Scenario: Template path and AGENTS ownership are enforced

- **WHEN** a template tree contains an absolute path, a `..` destination, a symlink or an `AGENTS.md` file
- **THEN** rendering fails closed before writing and names the offending destination

### Requirement: Output paths and overwrite protection are explicit

Rendering MUST reject an output path that exists as a non-directory file. Planned destinations that already exist as
files or symlinks MUST be detected as conflicts before any write; without `--force` the renderer MUST abort without
creating or modifying any destination, including missing files. With `--force`, the renderer MUST overwrite only planned
destinations and MUST preserve unrelated files. Rendering MUST create missing parent directories and MUST NOT delete
unrelated project files.

#### Scenario: Existing files require explicit force

- **WHEN** a rendered project has an edited `taskfile.yml`, a deleted `.devbase/config.toml`, an unrelated
  `notes.txt`, and `render` is repeated without `--force`
- **THEN** the command exits non-zero listing conflicts, leaves `taskfile.yml` and `notes.txt` unchanged and does not
  recreate `.devbase/config.toml`

#### Scenario: Forced render overwrites planned files only

- **WHEN** the same render is repeated with `--force`
- **THEN** planned destinations are restored to rendered output and `notes.txt` remains untouched

#### Scenario: Output path file is rejected

- **WHEN** `--output` points to an existing regular file
- **THEN** rendering fails closed naming the output path and writes nothing

### Requirement: Common skeleton implements current foundation contracts

`templates/bootstrap/_common/` MUST provide the shared project-owned skeleton: `.devbase/config.toml`,
`.devbase/gates.toml`, `taskfile.yml`, `lefthook.yml`, `mise.toml`, `.github/workflows/ci.yml`, `docs/en/README.md` and
`docs/ru/README.md`. Config MUST select `core`/`ci` with `source = "@@DEVBASE_SOURCE@@"`; gates/taskfile/lefthook/mise
MUST preserve core/CI checks, tiers and permissive pins; the caller MUST stay project-owned; bilingual docs MUST link and
surface Conventional Commits 1.0.0.

#### Scenario: Common skeleton renders, parses and preserves gates

- **WHEN** the common skeleton is rendered into a temporary project
- **THEN** config, gates, mise and YAML files parse deterministically; `core`/`ci` profile selections and pins are
  correct; `[profile_checks]` maps core and ci checks; `dev:check-core-license-policy` is absent from `fast`; all
  mapped and required tasks appear in `full`; `docs/en/README.md` links `../ru/README.md` and vice versa; both docs
  pages surface the Conventional Commits 1.0.0 rule

#### Scenario: CI caller stays project-owned and invokes managed reusable workflows

- **WHEN** the rendered project is synced with the `ci` profile selected
- **THEN** `dev:sync` materializes managed workflows and the setup action but never writes `.github/workflows/ci.yml`,
  and the caller invokes only `devbase-fast.yml`, `devbase-pre-push.yml` and `devbase-full.yml` with read-only
  permissions and zizmor ignore comments on local references

#### Scenario: Stack templates extend the common skeleton

- **WHEN** a stack template renders over `_common`
- **THEN** it selects `["core", "ci", "<stack>"]`, preserves common core/ci mappings and license placement, and adds its
  own check mappings, tiers, task wrapper calls and permissive tool pins

#### Scenario: Common config and tool pins follow foundation contracts

- **WHEN** rendered `.devbase/config.toml` and `mise.toml` are inspected
- **THEN** config selects `["core", "ci"]`, points `source` at the rendered DevBase source, sets
  `[license] copyright_holder`/`copyright_year` without `spdx`, keeps `[license.policy] allow/deny` and `[overrides]`
  empty, and mise pins only permissive core/ci tools `task`, `lefthook`, `python`, `gitleaks`, `trivy`, `actionlint`,
  `zizmor` with no Bun pin

#### Scenario: Common gates and task wiring preserve tiers

- **WHEN** rendered `.devbase/gates.toml`, `taskfile.yml` and `lefthook.yml` are inspected
- **THEN** gates map `core.sync-check`, `core.lefthook-validate`, `core.license-policy`, `ci.actionlint` and
  `ci.zizmor` to tasks in `full`; license policy is in `pre-push`/`full` only and absent from `fast`; both CI checks are
  in `fast`/`full`; `taskfile.yml` includes `.devbase/taskfile.yml` locally with `flatten: true`; and `lefthook.yml`
  extends `.devbase/lefthook.yml` locally

#### Scenario: Common CI caller and docs keep boundaries

- **WHEN** rendered `.github/workflows/ci.yml` and bilingual docs are inspected
- **THEN** the caller invokes only `devbase-fast.yml`, `devbase-pre-push.yml` and `devbase-full.yml` via local `./`
  references with least-privilege `contents: read`,
  `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comments, no write-all or unpinned remote
  actions; docs link each other, have no unresolved tokens and surface the Conventional Commits 1.0.0 types, scope,
  English imperative, body/footer, breaking markers, no secrets and no history rewriting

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
  boundary, `dev:sync`/`dev:check` managed-file ownership, project-owned boundaries and Conventional Commits 1.0.0; stack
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
  `[profile_checks]` mapping

### Requirement: Generated projects inherit Conventional Commits 1.0.0

Every future commit in DevBase and projects generated or launched via DevBase MUST follow Conventional Commits 1.0.0
with allowed types, optional scope, English imperative description, body/footer and breaking markers, no secrets and no
history rewriting. `templates/agents/core.md`, common docs and stack READMEs MUST surface the rule; composed `AGENTS.md`
inherits it and bootstrap tests MUST verify inheritance. The rule is convention-only; root shared files stay owned by
`conventional-commits`.

#### Scenario: Core agent rule states every Conventional Commits requirement

- **WHEN** `templates/agents/core.md` and a rendered project's `AGENTS.md` are inspected
- **THEN** both state that every commit in DevBase and generated/launched projects follows Conventional Commits 1.0.0
  and include all eleven types, optional scope, English imperative description, optional body/footer, `!` and/or
  `BREAKING CHANGE` breaking markers, no secrets and no history rewriting

#### Scenario: Generated skeletons and READMEs surface the commit rule

- **WHEN** any of the Python, TypeScript, Rust or Go templates is rendered
- **THEN** its `AGENTS.md`, `README.md`, `docs/en/README.md` and `docs/ru/README.md` surface the Conventional Commits
  1.0.0 rule and the acceptance tests fail if the rule is missing or contradictory

#### Scenario: Root shared conventional-commits files stay out of bootstrap scope

- **WHEN** bootstrap planning or implementation paths are inspected
- **THEN** bootstrap does not edit root `AGENTS.md`, root docs or `templates/planning-rules/**`; the separate
  `conventional-commits` change retains manual ownership of those shared files

#### Scenario: Commit rule remains convention-only and operator-gated

- **WHEN** bootstrap templates, hooks, gates and tool pins are inspected
- **THEN** the rule adds no commitlint, required gate, hook, tool or commit automation, commits remain
  explicit-operator-command only, and stack agent files neither weaken nor contradict it

### Requirement: Python bootstrap template is standard-library-first with uv metadata

`templates/bootstrap/python/` MUST provide uv metadata (`pyproject.toml.tmpl`, minimal `uv.lock.tmpl`) and a
standard-library-only `argparse`/`unittest` CLI under `src/app/` and `tests/` with no third-party runtime dependency,
`pytest`, `typer` or `pydantic` runtime requirement. It MUST select profiles `core`, `ci` and `python` excluding
`python.pytest`, include the selected Python checks and pins plus core/CI checks, keep license policy out of `fast`, and
surface Conventional Commits 1.0.0.

#### Scenario: Python template renders and runs stdlib smoke offline

- **WHEN** the Python template is rendered into a temporary project and `python3 -m unittest discover -s tests -v` plus
  the CLI with `PYTHONPATH=src` run offline
- **THEN** two tests pass, the CLI prints the expected greeting, and no third-party package import or network access is
  needed

#### Scenario: Python project syncs, checks and maps gates offline

- **WHEN** the rendered Python project runs explicit local `dev:sync`, `dev:check` and `gates` against the local DevBase
  checkout
- **THEN** managed files render, `python.pytest` is absent from components/tasks, all selected core/ci/python checks map
  in `full`, project-owned files are unchanged and repeat sync reports `No changes`

#### Scenario: Python template declares selected checks pins and exclusions

- **WHEN** rendered Python `.devbase/config.toml`, gates, taskfile, mise and README are inspected
- **THEN** profiles are `core`, `ci` and `python` with `exclude_components = ["python.pytest"]`; gates/tasks/mise
  include `python.ruff-check`, `python.ruff-format`, `python.ty` and `python.uv-lock` with pins `ruff = "0.17.8"`,
  `ty = "1.5.0"` and `uv = "0.14.0"` plus core/CI checks; license policy is absent from `fast`; `task test` runs
  `python3 -m unittest discover -s tests -v`; README surfaces Conventional Commits 1.0.0; and
  `dev:check-python-pytest` is neither required nor generated

### Requirement: TypeScript bootstrap template uses Node LTS and npm without pinning Bun

`templates/bootstrap/typescript/` MUST provide strict TypeScript project files, tests and README/agent guidance for
Node LTS `22.24.0` with `npm` as pinned/default runtime and package manager. It MUST select profiles `core`, `ci` and
`typescript`, pin exact devDependencies matching `core/tools.toml` with no runtime dependencies, map the selected
TypeScript checks in their tiers plus core/CI checks, and MUST NOT pin, default to, ship or depend on Bun.

#### Scenario: TypeScript template renders strict layout and pins

- **WHEN** the TypeScript template is rendered
- **THEN** `package.json`/`tsconfig.json` parse, pins match `core/tools.toml`, Node `22.24.0` and npm are default, no
  Bun lockfile or dependency exists, and README/agent guidance document the Oxc/Vitest tools and Bun caveat

#### Scenario: TypeScript project syncs and checks without npm install

- **WHEN** the rendered TypeScript project runs explicit local `dev:sync`, `dev:check` and `gates` offline without
  installing npm packages
- **THEN** managed `.oxlintrc.json`, `.oxfmtrc.json`, `LICENSE`, hooks and tasks materialize, components/gates match
  `core` + `ci` + `typescript`, project-owned files are unchanged and repeat sync reports `No changes`

#### Scenario: TypeScript template file layout and package contract

- **WHEN** rendered TypeScript template files are inspected
- **THEN** `package.json.tmpl`, `tsconfig.json.tmpl`, `src/index.ts.tmpl`, Vitest `tests/index.test.ts.tmpl`,
  `.gitignore`, README and agent guidance exist; `package.json` declares `engines.node = "22.24.0"`, an npm engine
  range, scripts for `oxlint .`, `oxfmt .`, `oxfmt --check .`, `tsc --noEmit`, `vitest run`, `tsc -p tsconfig.json` and
  a combined check, and exact devDependencies `oxfmt = "0.80.0"`, `oxlint = "1.95.0"`, `typescript = "7.1.2"` and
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
  and `rust.clippy`, `rust.nextest`, `rust.deny` in `pre-push`/`full` with pins `rust = "1.88.0"`,
  `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"` plus core/CI checks and pins; license policy stays out of
  `fast`; and README surfaces Conventional Commits 1.0.0

### Requirement: Go bootstrap template uses standard-library CLI and govulncheck caveat

`templates/bootstrap/go/` MUST provide a `go.mod` (`module example.com/@@PROJECT_NAME@@`, `go 1.27.5`, no `require`), a
standard-library `flag` CLI under `cmd/app/` and `internal/app/`, and README/agent guidance preferring the standard
library. It MUST select profiles `core`, `ci` and `go`, map `go.gofmt`, `go.vet`, `go.staticcheck` in `fast`/`full` and
`go.govulncheck` only in `full`, document the govulncheck database caveat, and surface Conventional Commits 1.0.0.

#### Scenario: Go template renders standard-library layout and guidance

- **WHEN** the Go template is rendered
- **THEN** `go.mod` has the project module and `go 1.27.5` with no `require`, sources use only `flag`/`testing` and
  local imports, README/agent guidance covers `gofmt`, `go vet`, `staticcheck`, `govulncheck` database caveat and
  `core.license-policy`, and no third-party runtime dependency appears

#### Scenario: Go project syncs, checks and maps full-only govulncheck offline

- **WHEN** the rendered Go project runs explicit local `dev:sync`, `dev:check` and `gates`
- **THEN** generated tasks include `dev:check-go-gofmt`, `dev:check-go-vet`, `dev:check-go-staticcheck` and
  `dev:check-go-govulncheck`; `govulncheck` appears in `full` but not `fast`/`pre-push`; components/gates match `core` +
  `ci` + `go`; project-owned files are unchanged; no network or Go toolchain invocation occurs

#### Scenario: Go template pins guidance and stale references

- **WHEN** rendered Go config, gates, taskfile, mise, README and agent guidance are inspected
- **THEN** pins are `go = "1.27.5"`, `staticcheck = "2026.2.2"` and
  `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`; README/agent guidance avoids `cobra`/`pflag`/`urfave/cli`/`kong`
  without recorded reason and documents `gofmt`, `go vet ./...`, `staticcheck ./...` and that offline `govulncheck`
  needs a pre-populated module cache/local DB while an unreachable database fails rather than passes; no stale
  `core.secrets`/`core.vulnerabilities` checks exist and tests do not invoke `govulncheck`

### Requirement: Rendered projects sync, check and validate gates offline with v3 provenance

Every stack template test MUST render into a temporary directory and run an isolated DevBase fixture against a local
checkout. Because pinned `--devbase` sync requires a manifest and clean no-op, the fixture MUST first run explicit local
sync using the configured local `source`, then verify managed outputs, provenance, components and
non-writing/idempotent behavior including clean-no-op pinned sync. Hooks MUST stay deterministic, offline and license
policy `pre-push`/`full` only.

#### Scenario: Isolated project fixture is idempotent and drift-free

- **WHEN** the fixture runs initial local sync, repeat sync, dry-run, check and gates for any stack template
- **THEN** all commands exit zero as specified, repeat sync prints `No changes`, dry-run/check change no bytes, project
  owned files stay byte-identical and the manifest records schema 3 with canonical base provenance and expected
  components

#### Scenario: Required gates and license boundary are preserved

- **WHEN** rendered `.devbase/gates.toml` and generated `.devbase/taskfile.yml` are inspected
- **THEN** every mapped selected check appears in `full`, required tasks appear in `full`, CI checks appear in
  `fast`/`full`, `dev:check-core-license-policy` is absent from `fast`, and no stale `core.secrets` or
  `core.vulnerabilities` task is present

#### Scenario: Fixture verifies provenance components and license metadata

- **WHEN** the isolated stack fixture inspects the rendered manifest, generated tasks and `LICENSE`
- **THEN** the manifest has `schema_version = 3`, canonical `base_source.url = "https://github.com/kisev/devbase.git"`,
  full commit SHA and content `base_fingerprint`; selected components are `core`, `ci` and the stack without
  `python.pytest` for Python or `core.secrets`/`core.vulnerabilities`; `dev:check-core-license-policy` is in
  `pre-push`/`full` only; pinned `sync --devbase <checkout>` is a clean no-op once the manifest exists; and `LICENSE`
  contains MIT text with the configured holder/year

### Requirement: Offline bootstrap smoke tests cover contract and all four templates

DevBase MUST add offline tests `tests/test_bootstrap_contract.py`, `tests/test_bootstrap_python.py`,
`tests/test_bootstrap_typescript.py`, `tests/test_bootstrap_rust.py` and `tests/test_bootstrap_go.py`. Tests MUST render
each template, reject unresolved placeholders or secrets with the path named, and verify skeleton/agent composition,
commit-rule inheritance, sync/check/gates fixtures and Python stdlib smoke.

#### Scenario: Smoke tests fail on unresolved placeholder or secret fixture

- **WHEN** a template contains an unresolved placeholder token or a secret-like string
- **THEN** the relevant test fails and names the template path rather than allowing it into a rendered project

#### Scenario: Python smoke runs offline without third-party installs

- **WHEN** `python3 -m unittest tests.test_bootstrap_python -v` runs with network proxies unreachable
- **THEN** the rendered project's standard-library tests and CLI pass without installing packages or fetching network
  resources, and the sync/check/gates fixture passes offline

#### Scenario: Contract tests cover skeleton composition and inheritance offline

- **WHEN** `python3 -m unittest tests.test_bootstrap_contract -v` runs offline using only the Python standard library,
  temporary directories, unreachable proxies and local git fixtures with no network installs
- **THEN** it renders every template with standard-library YAML structural assertions without environment-dependent
  skips for required contract checks, verifies the common skeleton and agent composition including ATX and Setext H1
  demotion with fenced-code preservation, verifies Conventional Commits 1.0.0 inheritance in `AGENTS.md`, `README.md`,
  `docs/en/README.md` and `docs/ru/README.md`, and exercises sync/check/gates fixtures

### Requirement: Documentation and baseline evidence are planned with bilingual parity

The change MUST plan bilingual docs `docs/en|ru/reference/bootstrap.md` and `docs/en|ru/how-to/bootstrap-project.md`,
index and `tests/test_docs_examples.py` updates with language-switch links and equivalent blocks. Documentation MUST
cover the current bootstrap renderer, skeleton, templates, agent composition, caveats, license and govulncheck
boundaries, and separate docs-site/Tauri/skill ownership. Baselines MUST record executed evidence in both locales.

#### Scenario: Both locales document bootstrap equivalently

- **WHEN** a reader opens the bootstrap reference and how-to pages in English and Russian
- **THEN** both pages have language-switch links, equivalent fenced runnable examples and the same renderer CLI,
  placeholders, validation, overwrite/`--force`, discovery, skeleton, CI caller, agent composition with ATX/Setext H1
  demotion, template, pin, Node/npm, Bun caveat, license, Conventional Commits inheritance, govulncheck and separate
  docs-site/Tauri/skill ownership guidance

#### Scenario: Docs tests reject stale expansion claims and prove examples

- **WHEN** `python3 -m unittest tests.test_docs_examples -v` runs after the docs task
- **THEN** bootstrap pages exist and pass local-link/language-switch/block-equality/needle checks including Conventional
  Commits inheritance, stale WIP claims fail the tests, and the documented bootstrap render example runs offline

#### Scenario: Baseline evidence records executed results

- **WHEN** the baseline task runs after implementation and docs are complete
- **THEN** both baseline pages record exact commands, exit codes and durations for the bootstrap tests, fixtures,
  required gates and `openspec validate --all`, with no failed command hidden and no secrets

#### Scenario: Bootstrap ownership boundaries and verify closeout stay intact

- **WHEN** bootstrap planning paths, docs tests and closeout are inspected
- **THEN** bootstrap owns only base docs pages/tests; docs-site and Tauri add additive sections later, `devbase-skill`
  owns skill docs, and root shared `AGENTS.md`, docs and `templates/planning-rules/**` stay owned by
  `conventional-commits`; docs tests remove bootstrap pages from removed-expansion expectations, add localized pages,
  check commit-inheritance needles and reject stale WIP claims (`core.secrets`/`core.vulnerabilities`, required `spdx`,
  Bun default/pin/lockfile support, or claims bootstrap alone ships docs-site/Tauri/skill artifacts); baseline records
  exact commands, exit codes, durations and advisory verify results in both locales while `task fast`, `task pre-push`,
  `task full` and `openspec validate --all` remain mandatory and verify never authorizes commit or archive without
  explicit operator approval
