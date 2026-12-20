# Design

## Context

DevBase's foundation renders only selected component artifacts through `scripts/devbase.py`, keeps project-owned files
outside sync, records `schema_version = 3` `base_source`/`base_fingerprint` provenance and validates gates against
`stacks/<profile>/checks.toml`. `core` always applies; `core.license` renders fixed MIT `LICENSE` from
`[license] copyright_holder`/`copyright_year` through generic placeholders; `core.license-policy` lives in
`packs/licenses/`, runs only in `pre-push`/`full` and has no hook. The active `stack-expansion` change adds Python
(`uv`/`pytest` plus existing `ruff`/`ty`), TypeScript (`oxlint`/`oxfmt`/`tsc`/Vitest), Rust (`rustfmt`/`clippy`/
`nextest`/`deny`) and Go (`gofmt`/`vet`/`staticcheck`/`govulncheck`) profiles, exact permissive pins and checks. The
active `ci-pack` change adds optional profile `ci` over `ci.actionlint`/`ci.zizmor`/`ci.github`, mandatory `actionlint`
and `zizmor` checks in `fast`/`full`, five managed reusable workflows plus the composite setup action, and keeps the
project-owned caller `.github/workflows/ci.yml` outside sync.

The old stack-expansion work-in-progress mixed bootstrap, docs-site, Tauri and `npx skills`, hardcoded template names
including docs-site/Tauri, shipped Bun-default guidance, referenced stale `core.secrets`/`core.vulnerabilities` checks,
required `[license] spdx` and placed the license policy check in `fast`. It also used `--devbase` for the initial fixture
sync, while the current foundation reserves pinned CI `--devbase` sync for a clean no-op against an existing manifest.
This change keeps only the bootstrap slice and adapts it to the current foundation and active contracts.

The operator added a shared Conventional Commits 1.0.0 rule: every future commit in DevBase and in projects
generated/launched via DevBase MUST follow it. The separate active `conventional-commits` change manually owns root
`AGENTS.md`, root docs and `templates/planning-rules/**`; bootstrap must not edit those shared files. Bootstrap instead
places the canonical agent rule in `templates/agents/core.md`, surfaces it in the common initial docs and every stack
README, composes it into generated `AGENTS.md`, and tests inheritance in rendered projects.

## Decisions

### D1. Standalone standard-library `scripts/bootstrap.py` with dynamic discovery

`scripts/bootstrap.py` is a deterministic, offline, Python 3.12+ standard-library CLI with two subcommands:

- `list` discovers directories under `templates/bootstrap/`, excluding `_common` and hidden directories, and prints
  their names sorted. It MUST NOT hardcode `docs-site`, `tauri-rust-gui` or any future template name; separate changes
  that add template directories are found automatically.
- `render TEMPLATE` requires the template name plus `--project`, `--holder`, `--year`, `--devbase-source` and
  `--output`, with `--force` as the only overwrite opt-in. It collects `_common` first and then the selected template
  tree, with template files overriding same-named common files.

Supported placeholders are limited to `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and
`@@DEVBASE_SOURCE@@`. All text files are substituted deterministically; unknown or unresolved `@@...@@` tokens fail
closed before any write. Input values must be non-empty single-line strings with no control characters; project names
match `[A-Za-z0-9][A-Za-z0-9._-]*`; the year is four digits; holder and source reject double quotes/backslashes so
rendered TOML/JSON stays valid. `.tmpl` suffixes are stripped from destination names. Template collection rejects
absolute or `..` destinations and symlinks; binary files may pass through raw without token substitution. Template trees
MUST NOT define `AGENTS.md`.

Output handling fails closed: an existing non-directory output path is rejected; planned destinations that already exist
as files or symlinks are listed as conflicts; without `--force` any conflict aborts before creating or changing any
file; with `--force` only planned destinations are overwritten and unrelated files remain untouched. Rendering never
deletes unrelated files and never uses the network.

**Rejected alternative: hardcoded known-template list.** A fixed list in the renderer would need edits in the later
docs-site and Tauri changes and drift from `templates/bootstrap/`. Dynamic discovery with a sorted deterministic order
keeps the renderer table-free.

**Rejected alternative: declarative profile/component manifests or renderer network fetch.** The current centralized
catalog in `scripts/devbase.py` is canonical; bootstrap templates only write project-owned files and select profiles in
config. Syncing managed files remains `task dev:sync` against a local checkout; no network or remote template fetch is
introduced.

### D2. Common skeleton selects `core` + `ci`; stack templates add their stack profile

`templates/bootstrap/_common/` contains project-owned files only:

- `.devbase/config.toml` — `profiles = ["core", "ci"]`, empty `components`/`exclude_components`/`extensions`,
  `source = "@@DEVBASE_SOURCE@@"`, `[license] copyright_holder`/`copyright_year` (no `spdx`), empty
  `[license.policy]` `allow`/`deny` and generic `[overrides]`.
- `.devbase/gates.toml` — core + ci checks mapped to tasks in `full`: `core.sync-check -> devbase-check`,
  `core.lefthook-validate -> lefthook-validate`, `core.license-policy -> dev:check-core-license-policy`,
  `ci.actionlint -> dev:check-ci-actionlint` and `ci.zizmor -> dev:check-ci-zizmor`. `dev:check-core-license-policy` is
  in `required`, `pre-push` and `full` only, never in `fast`; both CI checks are in `required`, `fast`, `pre-push` and
  `full`; `test` is in `required`, `pre-push` and `full`.
- `taskfile.yml` — project-owned root Taskfile including `.devbase/taskfile.yml` with `flatten: true`; `fast` runs
  `devbase-check`, `lefthook-validate` and the selected fast checks (never the license policy task); `pre-push` adds
  `test` and `dev:check-core-license-policy`; `full` includes every required check.
- `lefthook.yml` — project-owned entrypoint extending `.devbase/lefthook.yml` locally (no remote include).
- `mise.toml` — project-owned permissive pins for the selected core and ci tools: `task = "3.55.0"`,
  `lefthook = "2.3.3"`, `python = "3.12"`, `gitleaks = "8.30.1"`, `trivy = "0.77.0"`,
  `"aqua:rhysd/actionlint" = "1.7.12"` and `"aqua:zizmorcore/zizmor" = "1.33.1"`.
- `.github/workflows/ci.yml` — project-owned caller for the `ci-pack` reusable workflows
  `.github/workflows/devbase-fast.yml`, `.github/workflows/devbase-pre-push.yml` and
  `.github/workflows/devbase-full.yml`, triggered by pull requests, pushes to `main` and `workflow_dispatch`, with
  least-privilege `contents: read` permissions and the
  `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment on each local `uses: ./...` line.
  It is never a managed destination. The other managed workflows materialized by `ci.github` are reusable
  `workflow_call`-only files; the caller does not invoke the security or docs-site workflows.
- `docs/en/README.md` and `docs/ru/README.md` — initial bilingual Diátaxis entry pages naming `@@PROJECT_NAME@@` and
  `@@DEVBASE_SOURCE@@` with mutual language-switch links and no unresolved tokens.

Stack templates override `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml` and `mise.toml` to select
`["core", "ci", "<stack>"]`, add their pins, tests and component checks in their real tiers, and keep the common core/ci
mappings, mandatory `full` gate and license-policy placement intact. This selection makes the common CI caller usable out
of the box because `ci.github` materializes the referenced reusable workflows during `dev:sync`, and it makes
`actionlint`/`zizmor` mandatory in generated projects.

**Rejected alternative: leaving `ci` out of template configs while shipping `ci.yml`.** The caller would reference
missing managed workflows until the user edited config, producing a broken skeleton. Selecting `core` + `ci` keeps the
caller and workflows consistent; the optional security and docs-site workflows remain unused until a project adds their
caller and selects those packs.

**Rejected alternative: keeping license policy in `fast` or stale security checks.** The current foundation requires
`dev:check-core-license-policy` only in `pre-push`/`full` with no hook, and `security` components belong to
`security-pack`. Generated gates follow the foundation; no `core.secrets`/`core.vulnerabilities` tasks exist.

### D3. Agent composition uses core plus convention-based stack file

The renderer reads `templates/agents/core.md` (mandatory) and, when present, `templates/agents/<template>.md`; it
substitutes supported placeholders in both, joins non-empty sections with a blank line and writes deterministic
`AGENTS.md`. The composed file keeps the core H1 and deterministically demotes H1 headings in the optional stack section
to H2: ATX H1 headings such as `# Docs-site agent rules` become `## Docs-site agent rules`, and Setext-style H1
headings (a title line followed by an `===` underline) become Setext H2 underlines (`---`) while fenced code blocks are
preserved unchanged. Rendered `AGENTS.md` therefore has exactly one top-level H1 (satisfying project markdownlint
without `MD025`); raw `templates/agents/*.md` files keep their H1. Template trees MUST NOT contain `AGENTS.md`; a
template tree defining it fails closed. Missing default stack agent file
(`templates/agents/<template>.md`) is allowed and produces core-only `AGENTS.md`, so generic future templates remain
renderable; shipped stack templates require and test their own agent file. A template MAY ship optional control
metadata `templates/bootstrap/<template>/.bootstrap.toml` (TOML `schema_version = 1` and `agent = "<agent-stem>"`) that
selects `templates/agents/<agent-stem>.md`; metadata is never materialized into the rendered project, absent metadata
keeps the `<template>.md` default, a declared agent file MUST exist, and symlinks, invalid TOML, wrong `schema_version`,
unknown keys or invalid agent identifiers fail closed before writes. No hardcoded template-to-agent mapping (such as
Tauri inheriting Rust) is embedded in the renderer; Tauri can declare `agent = "rust"` while keeping no dedicated Tauri
agent file, and later templates add `templates/agents/<template>.md`, reuse core rules or declare metadata.

Core agent rules preserve OpenSpec workflow, planning fields, English artifacts/no secrets, mandatory `full` gates, no
generative review or network in hooks, license policy boundary, sync/check managed-file ownership, project-owned file
boundaries and the Conventional Commits 1.0.0 rule (see D8). Stack agents add only stack-specific guidance and never
weaken required gates.

**Rejected alternative: hardcoded agent mapping from the WIP.** Hardcoding `tauri-rust-gui -> rust` or `docs-site`
couples this change to separate templates. Convention-based file lookup is ready for later template changes without
edits here.

### D4. Template contracts and boundaries

- **Python**: uv project metadata (`pyproject.toml`, minimal `uv.lock`, `[tool.uv] package = false`, no dependencies),
  `src/app/` package with standard-library `argparse` CLI and `tests/test_cli.py` using `unittest`. Profile selection is
  `core`, `ci`, `python` with `exclude_components = ["python.pytest"]` so the starter's default tests and `task test`
  remain standard-library `unittest`; optional `python.pytest` remains available if a project re-enables it and updates
  gates. `task test` runs `python3 -m unittest discover -s tests -v`. No runtime dependency on `pytest`, `typer` or
  `pydantic`; no `pipx:pytest` pin in the rendered `mise.toml` while excluded. Mise pins core+ci plus
  `ruff = "0.17.8"`, `ty = "1.5.0"`, `uv = "0.14.0"`.
- **TypeScript**: `package.json` with `private: true`, `type: "module"`, `engines.node = "22.24.0"` and npm engine range,
  scripts `lint = oxlint .`, `format = oxfmt .`, `format:check = oxfmt --check .`, `typecheck = tsc --noEmit`,
  `test = vitest run`, `build = tsc -p tsconfig.json`, `check` combining them, and exact devDependencies
  `oxfmt = 0.80.0`, `oxlint = 1.95.0`, `typescript = 7.1.2`, `vitest = 5.1.2` matching `core/tools.toml`; strict
  `tsconfig.json`, `src/index.ts`, Vitest `tests/index.test.ts` and `.gitignore`. Node LTS `22.24.0` with `npm` is the
  pinned/default runtime; no `bun` key, `bun.lock`, `bun.lockb`, Bun script or Bun dependency is created. Bun is
  documented only as optional user-installed with the `NOASSERTION` and statically linked LGPL caveat; license policy
  remains unchanged/fail-closed for Bun manifests and lockfile-less `package.json`. The template does not ship
  `package-lock.json` or `node_modules` because rendering is offline; README/docs tell users to run `npm install` to
  generate `package-lock.json` before the license policy check. Mise pins core+ci plus `node = "22.24.0"` and the four
  npm dev tool pins.
- **Rust**: Cargo binary package with `clap = { version = "4.6.10", features = ["derive"] }` (MIT OR Apache-2.0) and
  guidance for `anyhow`/`thiserror`/`serde`; `src/main.rs` clap derive CLI, `src/lib.rs` greeting + unit tests,
  `tests/cli.rs` integration test; `.config/nextest.toml` project-owned fail-fast/retry settings; `deny.toml` with only
  `[bans]` (`multiple-versions = "warn"`, `wildcards = "allow"`) and `[sources]` (`unknown-registry = "deny"`,
  `unknown-git = "deny"`, crates.io `allow-registry`, empty `allow-git`) and no `[licenses]`/`[advisories]`. The
  bootstrap `deny.toml` is shipped as a byte-identical initial copy of `stacks/rust/files/deny.toml.tmpl` so the rendered
  project has complete nextest/deny config and sync records the identical managed destination without conflict; tests
  assert byte equality and the bans/sources boundary. `core.license-policy` remains authoritative. Mise pins core+ci plus
  `rust = "1.88.0"`, `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"`.
- **Go**: `go.mod` with `module example.com/@@PROJECT_NAME@@` and `go 1.27.5`, no `require`; `cmd/app/main.go` thin
  entry point; `internal/app/app.go` standard-library `flag` CLI (`--name`) and `Greeting`/`Run`;
  `internal/app/app_test.go` with standard-library `testing` (including unknown-flag exit 2). README/agent guidance
  prefers the standard library and `flag`, rejects `cobra`/`pflag`/`urfave/cli`/`kong` without recorded reason,
  documents `gofmt`/`go vet`/`staticcheck`, and states `govulncheck ./...` is `full` only with the Go vulnerability
  database/network and
  offline module-cache/DB caveat (including unreachable DB is failure, never a pass); the stale WIP claim about a "core
  vulnerability scan" is removed because security components are optional and separate. Mise pins core+ci plus
  `go = "1.27.5"`, `staticcheck = "2026.2.2"` and
  `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"`.

All templates include README and stack agent guidance and share the common MIT license configuration, bilingual initial
docs, composed `AGENTS.md` and project-owned wrappers. Templates never add a managed-file mechanism, a second license
policy or a weakened gate.

### D5. Offline tests and sync/check fixture contract

New tests use only the Python standard library and temporary directories; fixture environments set unreachable proxy
variables, disable git prompts/global config and never invoke network tools, `npm install`, `cargo fetch` or `go mod download`.

- `tests/test_bootstrap_contract.py` proves discovery (deterministic sorting, hidden/`_common` exclusion, temporary
  extra template discovery), render determinism, placeholder substitution/validation/fail-closed errors, destination
  validation, output path errors, no-overwrite/partial-write protection, explicit `--force` preserving unrelated files,
  common skeleton TOML parsing plus standard-library YAML structural checks (no optional external `yq` dependency or
  environment-dependent skip), config/gates/taskfile/lefthook/mise/ci-caller/docs contracts, agent composition (core +
  temporary stack file, ATX and Setext H1 demotion with fence preservation, core-only when absent, template `AGENTS.md`
  rejection), Conventional Commits 1.0.0 inheritance in `core.md`/composed `AGENTS.md`/common docs, and absence of
  secrets/unknown tokens. It uses a temporary source tree so the slice is independently mergeable before stack templates
  exist.
- Each template test file renders its template into temporary output for two runs (byte-identical snapshot), checks all
  rendered files, no unresolved placeholders/secrets, template/agent guidance, pins read from `core/tools.toml`, and
  runs an isolated DevBase fixture. The fixture performs a local explicit sync using config `source = "@@DEVBASE_SOURCE@@"`
  (not an initial pinned `--devbase` sync, which current foundation rejects without an existing manifest), then asserts
  managed outputs, `schema_version = 3`, canonical `base_source.url`/full commit from the local git checkout,
  `base_fingerprint`, selected components (`core` + `ci` + stack, without `python.pytest` for Python and without
  `core.secrets`/`core.vulnerabilities`), generated tasks, gates, license `LICENSE` MIT holder/year, unchanged
  project-owned files, idempotent repeat sync `No changes`, `dev:check` `OK`, `dev:check`/dry-run no writes, `gates`
  `ok`, and (where applicable) clean-no-op pinned `sync --devbase <checkout>` after the manifest exists. Python additionally
  runs the rendered `unittest` suite and CLI with `PYTHONPATH=src` fully offline. TypeScript/Rust/Go tests do not require
  npm/cargo/go installation or network; they prove structure, config validity, pins, gates, hooks/tasks and sync/check.
  YAML checks are standard-library structural checks (no optional `yq` test dependency or silent environment-dependent
  skips). Every template test also asserts that the rendered `AGENTS.md`, project `README.md`, `docs/en/README.md` and
  `docs/ru/README.md` surface the Conventional Commits 1.0.0 rule inherited from `templates/agents/core.md`.
- No fixture or template contains secret-like material. Secret-pattern tests cover all template trees, agent files and
  rendered output.

### D6. Documentation and baseline tasks are planned in this change

Task `1.6` creates the base versions of `docs/en/reference/bootstrap.md`, `docs/ru/reference/bootstrap.md`,
`docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`, both docs indexes and
`tests/test_docs_examples.py` with language-switch links, equivalent fenced blocks, runnable render/sync/check
examples, template profiles, Node LTS/npm + Bun caveat, Python stdlib, Rust deny boundary, Go govulncheck caveat, CI
caller contract, Conventional Commits 1.0.0 inheritance in generated projects and separation from separate
docs-site/Tauri/skill changes. Bootstrap owns these base pages/tests; the separate `docs-site` and `tauri-rust-gui`
changes add their own template trees and additive sections/assertions to these pages/tests once the base pages land, and
`devbase-skill` owns the skill package/docs. The docs test removes the bootstrap pages from `REMOVED_EXPANSION_PAGES`,
adds them to `LOCALIZED_PAGES`, verifies base needles and absence of stale WIP claims (`core.secrets`,
`core.vulnerabilities`, required `spdx`, Bun default/pin, or claims that bootstrap alone ships docs-site/Tauri/skill
artifacts), checks the Conventional Commits rule in documented and rendered examples, and runs the documented render
example offline. Task `1.7` records exact baseline commands, exit
codes and durations in both
baseline pages after implementation and docs land; it is not executed by this planning step. Baseline evidence follows
the advisory `openspec-verify-change` (`opsx verify`) closeout with CRITICAL findings fixed; verify never replaces
`task fast`, `task pre-push`, `task full`, `openspec validate --all` or operator approval.

### D7. Dependencies, sequencing and serialization

Bootstrap consumes the `stack-expansion` catalog/checks/pins/profile contract and the `ci-pack` profile/checks/pins/
managed-workflow/caller contract; implementation cannot pass sync/check fixtures until those changes are implemented and
available. Docs-site, Tauri and `devbase-skill` are separate changes; dynamic discovery and convention-based agent files
make the renderer ready for them without edits. Bootstrap owns the base docs pages/tests; docs-site and Tauri add their
template trees plus additive docs sections/tests after those base pages land, and `devbase-skill` owns the skill
package/pages. The separate active `conventional-commits` change owns root `AGENTS.md`, root docs and
`templates/planning-rules/**` (including `templates/planning-rules/commits.md`); no bootstrap task edits those files or
depends on its implementation. Bootstrap only owns its templates/generated content, base tests and base bootstrap docs
pages.

Task `1.1` owns `scripts/bootstrap.py`, all `_common` files, `templates/agents/core.md` and
`tests/test_bootstrap_contract.py`; no other task edits them. Tasks `1.2`–`1.5` own disjoint template/agent/test trees
and may run in parallel after `1.1` and the external contracts, never editing shared engine/pins/docs. Task `1.6` owns all
bootstrap docs, docs indexes and `tests/test_docs_examples.py` (single owner of shared docs tests). Task `1.7` owns both
baseline pages. Shared files have one writer and the sequence is `1.1` -> (`1.2`..`1.5`) -> `1.6` -> `1.7`.

### D8. Generated projects inherit Conventional Commits 1.0.0

Every future commit in DevBase and in projects generated/launched via DevBase MUST follow Conventional Commits 1.0.0.
`templates/agents/core.md` is the canonical agent instruction for rendered projects and MUST include the rule with
allowed types `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` and `revert`; optional
scope; English imperative description; optional body and footer; breaking changes marked via `!` and/or a
`BREAKING CHANGE` footer; no secrets in commit messages; and no history rewriting. The common initial
`docs/en/README.md`/`docs/ru/README.md` and every stack template README (`python`, `typescript`, `rust`, `go`) MUST
surface the rule with its required types, breaking-change marker and no-secrets/no-history-rewrite guidance. Composed
`AGENTS.md` inherits the rule from `core.md`; stack agent files may add stack scope examples but MUST NOT weaken or
contradict it. The rule is a documented convention only: bootstrap MUST NOT add commitlint, a new required check, CI
gate, hook, tool or commit automation, and commits remain explicit-operator-command only. Bootstrap acceptance tests in
`tests/test_bootstrap_contract.py` and each stack test file MUST assert that generated projects surface the rule in
`AGENTS.md`, `README.md`, `docs/en/README.md` and `docs/ru/README.md`.

**Rejected alternative: mentioning Conventional Commits only in root DevBase docs or root `AGENTS.md`.** Generated
projects do not receive DevBase's root `AGENTS.md` or root docs through rendering or sync, so the rule would not be
inherited. Root `AGENTS.md`, root docs and `templates/planning-rules/**` are owned manually by the separate
`conventional-commits` change; bootstrap keeps the generated-project inheritance in its own template, docs and tests.

## Rejected alternatives

- **Copying the old WIP bootstrap, docs-site, Tauri and skill as one change**: mixes separate optional packs, stale
  manifests/security/license assumptions and unreviewed scope; split into separate changes.
- **Bun as default or pinned for TypeScript/docs-site/Tauri**: Bun reports `NOASSERTION` with statically linked LGPL
  components, incompatible with permissive-only pins, and Bun lockfiles stay fail-closed in license policy. Node LTS
  `22.24.0` + npm remains default; Bun is optional user-installed only.
- **Keeping `core.secrets`/`core.vulnerabilities`, `[license] spdx` or license-in-`fast`**: contradictions with the
  archived foundation/license changes; bootstrap follows current foundation and optional `security-pack` boundary.
- **Initial `--devbase` pinned sync in fixtures**: current foundation requires pinned CI sync to be a clean no-op over an
  existing manifest; local explicit sync uses the configured local checkout, then check/dry-run/pinned no-op are proven.
- **Requiring external toolchains in bootstrap tests**: npm/cargo/go network installs or fetches would violate offline
  tests; only Python standard-library smoke runs, while other templates prove rendered structure, pins, configs, gates
  and sync/check offline.
- **Duplicating managed configurations broadly in template trees**: only the Rust `deny.toml` initial copy is kept
  byte-identical to the stack template to satisfy the nextest/deny skeleton requirement; all other managed files are
  created by `dev:sync`.
- **Network fetch or generator in renderer/hooks**: violates deterministic offline contract; templates and placeholders
  are local static content only.
- **Default-overwriting output or deleting unrelated files**: unsafe for project directories; conflicts fail before writes
  and `--force` replaces only planned destinations.

## Risks and mitigations

- **Drift between bootstrap skeleton and `stack-expansion`/`ci-pack` contracts**: tests read `core/tools.toml` pins,
  assert gates/tasks/checks match catalog contracts, assert Rust `deny.toml` byte equality with the stack template and
  validate caller markers against `ci-pack` contract wording; dependent tasks declare external dependencies.
- **Shared file conflicts**: `1.1` owns renderer/core agent/common/test and `1.6` owns docs tests; stack trees are
  disjoint and parallel after `1.1`; no task writes another task's paths; root `AGENTS.md`, root docs,
  `templates/planning-rules/**` and other active changes remain untouched.
- **Conventional Commits rule missing or contradictory in generated projects**: tests assert the required types,
  optional scope, imperative description, body/footer, `!`/`BREAKING CHANGE`, no-secrets and no-history-rewrite rules
  across `core.md`, composed `AGENTS.md`, stack READMEs and bilingual initial docs for every template; root shared
  files stay owned by the separate `conventional-commits` change.
- **Broken CI caller or missing workflows**: templates select `core` + `ci`; tests verify `ci.yml` is project-owned,
  sync materializes managed workflows/action but never modifies `ci.yml`, and caller invokes only `devbase-fast`,
  `devbase-pre-push`, `devbase-full` with least privilege and zizmor ignore comments.
- **Gate weakening or license placement regression**: tests assert every selected check maps in `full`, wrapper tiers
  call required tasks, `dev:check-core-license-policy` is absent from `fast`, CI checks are in `fast`/`full`, and
  `govulncheck` only in `full`.
- **Placeholder injection or partial writes**: strict validation, unknown-token fail-closed, relative destination/symlink
  checks, conflict preflight before writes and `--force` opt-in protect output directories.
- **Accidental network/secret in tests or templates**: unreachable proxy env, local-only git fixtures, secret-pattern scans
  over templates/agents/rendered projects, no real toolchain installs/fetches.
- **Stale WIP claims leak into docs/templates**: docs tests and template tests reject `spdx` requirement,
  `core.secrets`/`core.vulnerabilities`, Bun default/pin/lockfile support, and claims that bootstrap alone ships
  docs-site/Tauri/skill artifacts; separate changes own their additive template trees, docs sections/tests and skill
  package.
- **Future templates force renderer edits**: dynamic directory discovery and generic `templates/agents/<template>.md`
  composition avoid hardcoded template lists/mappings; `1.1` tests prove temporary extra-template discovery.
- **Duplicate Rust deny config drifts**: byte-equality test against `stacks/rust/files/deny.toml.tmpl` catches drift;
  sync conflict protection still applies if future stack changes differ.
- **Operator/gate discipline**: `task fast`, `task pre-push`, `task full`, `openspec validate --all` remain required;
  advisory `opsx verify` runs before archive with CRITICAL findings fixed; no commit/archive without explicit operator
  command.
