# Tasks

## Planning record

- Owned paths: `1.1` owns `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `tests/test_devbase_core.py`,
  `tests/test_toolchain.py`; `1.2` owns `stacks/python/checks.toml`, `stacks/python/README.md`,
  `templates/hooks/python.uv.yml`, `tests/test_stack_python.py`; `1.3` owns `stacks/typescript/checks.toml`,
  `stacks/typescript/files/.oxlintrc.json.tmpl`, `stacks/typescript/files/.oxfmtrc.json.tmpl`,
  `stacks/typescript/README.md`, `templates/hooks/typescript.oxlint.yml`, `tests/test_stack_typescript.py`; `1.4` owns
  `stacks/rust/checks.toml`, `stacks/rust/files/deny.toml.tmpl`, `stacks/rust/README.md`, `tests/test_stack_rust.py`;
  `1.5` owns `stacks/go/checks.toml`, `stacks/go/README.md`, `templates/hooks/go.fmt.yml`, `tests/test_stack_go.py`;
  `1.6` owns `tests/test_templates_hooks.py`, `tests/test_offline_project.py`, `tests/test_docs_examples.py`,
  `docs/en/**` excluding `docs/en/reference/baseline.md`, `docs/ru/**` excluding `docs/ru/reference/baseline.md`,
  `README.md`, `AGENTS.md`, `.devbase/devbase.py`, `.devbase/manifest.json` (and generated `.devbase/` resync outputs
  only if changed); `1.7` owns `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`.
- Dependencies: `1.1` has none; `1.2`, `1.3`, `1.4` and `1.5` each depend on `1.1` (centralized catalog, pins and
  collision contract); `1.6` depends on `1.1`, `1.2`, `1.3`, `1.4` and `1.5`; `1.7` depends on `1.6`. The dependency
  graph is acyclic.
- Contract/interface changes: `1.1` adds `typescript`/`go` profiles, expands `python`/`rust` presets, registers all new
  components in `PROFILES`/`COMPONENTS`/`COMPONENT_TOOLS`/`CATALOG`, adds artifact entries, aligns exact tool pins and
  `[profile_tools]` in `core/tools.toml`/`mise.toml`, and makes `node`/`typescript` destination collisions fail closed
  before writes with a clear error; `1.2`–`1.5` add check contracts, hooks, templates and stack guidance without
  editing shared engine files; `1.6` updates shared tests/docs and resyncs DevBase dogfooding generated outputs;
  `1.7` records evidence only. License policy and `packs/licenses/` remain unchanged; no `bun` pin or declarative
  manifest contract is added.
- Acceptance tests: `1.1` -> `tests/test_devbase_core.py`, `tests/test_toolchain.py`; `1.2` ->
  `tests/test_stack_python.py`; `1.3` -> `tests/test_stack_typescript.py`; `1.4` -> `tests/test_stack_rust.py`; `1.5` ->
  `tests/test_stack_go.py`; `1.6` -> `tests/test_templates_hooks.py`, `tests/test_offline_project.py`,
  `tests/test_docs_examples.py`; `1.7` -> recorded commands in both baselines plus full verification
  `task fast`, `task pre-push`, `task full`, `task dev:measure`, `python3 -m unittest discover -s tests -p 'test_*.py'`,
  `openspec validate --all`.
- Serialization points: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `tests/test_devbase_core.py` and
  `tests/test_toolchain.py` are owned only by `1.1`; stack checks/files/READMEs/hooks and stack test files are owned by
  their single stack task `1.2`–`1.5`; `tests/test_templates_hooks.py`, `tests/test_offline_project.py`,
  `tests/test_docs_examples.py`, non-baseline `docs/en/**`/`docs/ru/**`, `README.md`, `AGENTS.md` and generated
  `.devbase/devbase.py`/`.devbase/manifest.json` resync outputs are owned only by `1.6`; both baseline pages are owned
  only by `1.7`. No task writes another task's paths; shared/generated files are sequenced through `1.1`, `1.6` and
  `1.7`.
- Parallelism: after `1.1` lands, `1.2`, `1.3`, `1.4` and `1.5` have disjoint write sets and may run in parallel; none
  edits `scripts/devbase.py`, `core/tools.toml`, `mise.toml` or shared tests. `1.6` sequences all shared tests,
  documentation and generated resync writes after the stack tasks; `1.7` is last after `1.6`.
- Ceremony: full record (shared behavior change: profiles/components, catalog, pins, checks, hooks, gates, docs and
  baseline evidence).
- Closeout: `task full` and `openspec validate --all` are required; advisory `openspec-verify-change` (`opsx verify`)
  runs before archive with CRITICAL findings fixed and its result recorded; verify is not a required task gate or CI
  step and does not authorize commit or archive without explicit operator approval. No commit or archive is performed
  by this planning step.

## Tasks

- [x] 1.1 Extend the centralized catalog, pins and shared core/toolchain contracts for all four stacks

  - Owned paths: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `tests/test_devbase_core.py`,
    `tests/test_toolchain.py`
  - Dependencies: none
  - Contract: adds/updates the centralized catalog contracts in `scripts/devbase.py`: `PROFILES` gains `typescript` and
    `go`; `COMPONENTS`, `COMPONENT_TOOLS` and `CATALOG` gain `python.uv`, `python.pytest`, `typescript.oxlint`
    (artifact `.oxlintrc.json`), `typescript.oxfmt` (artifact `.oxfmtrc.json`), `typescript.tsc`, `typescript.vitest`,
    `rust.nextest`, `rust.deny` (artifact `deny.toml`), `go.fmt`, `go.vet`, `go.staticcheck` and `go.govulncheck`;
    existing `python` and `rust` presets expand over their components and `node` remains unchanged; adds exact pins and
    `[profile_tools]` entries in `core/tools.toml` and mirror pins in `mise.toml` for `uv = "0.14.0"`,
    `"pipx:pytest" = "9.2.0"`, `"npm:typescript" = "7.1.2"`, `"npm:vitest" = "5.1.2"`, `cargo-nextest = "0.9.154"`,
    `cargo-deny = "0.22.3"`, `go = "1.27.5"`, `staticcheck = "2026.2.2"` and
    `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` (no `bun` pin); rejects effective selections with colliding
    destinations such as `node` + `typescript` or `node.oxlint`/`typescript.oxlint` and `node.oxfmt`/`typescript.oxfmt`
    before writes with a clear error naming destination and components; keeps `core` always applied, selected-component
    checks required in `full` and existing gates unchanged; keeps `packs/licenses/` and `core.license-policy`
    untouched.
  - Acceptance tests: `tests/test_devbase_core.py` covers expanded profile/component catalog, preset-component
    equivalence, component selection/exclusion, generated checks for new components, gate mapping and missing-`full`
    rejection, node/TypeScript destination collision fail-closed before writes for profiles and individual components,
    collision resolution by exclusion, unchanged legacy node behavior, and unchanged license-policy gates;
    `tests/test_toolchain.py` covers new canonical pins, explicit backends, `[profile_tools]`, binary mappings,
    permissive pin metadata and absence of any `bun` pin, with fixture tool invocations remaining network-free.
  - Serialization points: `scripts/devbase.py`, `core/tools.toml`, `mise.toml`, `tests/test_devbase_core.py` and
    `tests/test_toolchain.py` are owned by task `1.1`; stack tasks `1.2`–`1.5` and later tasks must not edit them.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_devbase_core tests.test_toolchain -v`; `openspec validate --all`; no network in
    fixtures and no secrets.

- [x] 1.2 Expand the Python stack with uv and pytest components

  - Owned paths: `stacks/python/checks.toml`, `stacks/python/README.md`, `templates/hooks/python.uv.yml`,
    `tests/test_stack_python.py`
  - Dependencies: `1.1` (catalog/profile entries, pins and check contract)
  - Contract: adds `python.uv` check `uv-lock` (`uv lock --check`, tiers `fast`/`full`) with hook
    `python.uv` on `pyproject.toml`/`uv.lock`, and `python.pytest` check `pytest` (`uv run pytest`, tiers
    `pre-push`/`full`, no hook); documents uv/ruff/ty/pytest preferred stack guidance, explicit rejected
    higher-sprawl alternatives (no duplicate environment/lockfile manager, lint/format stack, type checker or test
    runner, and no third-party runtime dependencies for standard-library starters), component selection/exclusion and
    that pytest stays out of `fast`/hooks; references canonical pins `uv = "0.14.0"` and `"pipx:pytest" = "9.2.0"`
    without editing shared files.
  - Acceptance tests: `tests/test_stack_python.py` covers Python preset equivalence over the four components,
    generated `dev:check-python-uv-lock`/`dev:check-python-pytest` task names, commands and tiers, gate mapping and
    missing-`full` rejection, `python.uv` hook staged-file scope, absence of pytest hook/fast task, component
    selection/exclusion, pin/backend consistency read from canonical metadata, README guidance and rejected
    higher-sprawl-alternative needles, isolated offline fixture sync/check and existing ruff/ty regression.
  - Serialization points: `stacks/python/checks.toml`, `stacks/python/README.md`, `templates/hooks/python.uv.yml` and
    `tests/test_stack_python.py` only; no edits to `scripts/devbase.py`, shared pins or shared tests.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_stack_python tests.test_devbase_core -v`; isolated fixture `dev:sync`/`dev:check`;
    markdown lint/format on README/YAML; no network and no secrets.

- [x] 1.3 Add the TypeScript profile with oxlint, oxfmt, tsc and Vitest on Node LTS/npm

  - Owned paths: `stacks/typescript/checks.toml`, `stacks/typescript/files/.oxlintrc.json.tmpl`,
    `stacks/typescript/files/.oxfmtrc.json.tmpl`, `stacks/typescript/README.md`,
    `templates/hooks/typescript.oxlint.yml`, `tests/test_stack_typescript.py`
  - Dependencies: `1.1` (catalog/profile entries, pins and collision contract)
  - Contract: adds new `typescript` profile check contracts `oxlint` (`oxlint .`, `fast`/`full`), `oxfmt-format`
    (`oxfmt --check .`, `fast`/`full`), `tsc` (`tsc --noEmit`, `fast`/`full`) and `vitest` (`vitest run`,
    `pre-push`/`full`), two config templates `.oxlintrc.json`/`.oxfmtrc.json`, and `typescript.oxlint` staged-file hook;
    documents Node LTS `22.24.0` with npm as pinned/default runtime, pins `"npm:typescript" = "7.1.2"`,
    `"npm:vitest" = "5.1.2"` plus existing node/oxlint/oxfmt, Bun as optional user-installed with license caveat and no
    Bun lockfile support, and legacy `node` preservation with collision rejection.
  - Acceptance tests: `tests/test_stack_typescript.py` covers preset-component equivalence, generated task names,
    commands and tiers, gate mapping and missing-`full` rejection, `.oxlintrc.json`/`.oxfmtrc.json` rendering with
    supported placeholders and no leftover tokens, `typescript.oxlint` hook scope, absence of hooks for oxfmt/tsc/vitest
    and vitest absence from `fast`, component selection/exclusion, node/TypeScript collision fail-closed sync/check,
    docs guidance needles for Node LTS/npm and non-pinned Bun, pin consistency read from canonical metadata, and
    isolated offline fixture sync/check.
  - Serialization points: new `stacks/typescript/**` files, `templates/hooks/typescript.oxlint.yml` and
    `tests/test_stack_typescript.py` only; no edits to existing `stacks/node/**`, shared engine, pins or shared tests.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_stack_typescript tests.test_devbase_core -v`; isolated fixture `dev:sync`/`dev:check`;
    JSON template parse, markdown/YAML lint/format; no network and no secrets.

- [x] 1.4 Expand the Rust stack with cargo-nextest and cargo-deny bans/sources

  - Owned paths: `stacks/rust/checks.toml`, `stacks/rust/files/deny.toml.tmpl`, `stacks/rust/README.md`,
    `tests/test_stack_rust.py`
  - Dependencies: `1.1` (catalog/profile entries, pins and check contract)
  - Contract: adds `rust.nextest` check `nextest` (`cargo nextest run`, `pre-push`/`full`, no hook) and `rust.deny`
    check `deny` (`cargo deny --offline check bans sources`, `pre-push`/`full`, no hook) with managed `deny.toml`
    template limited to `[bans]` and `[sources]` (no `[licenses]`/`[advisories]`, no advisory database URL); documents
    `clap` preferred CLI guidance, nextest/deny roles and that `core.license-policy` remains authoritative; references
    canonical pins `cargo-nextest = "0.9.154"` and `cargo-deny = "0.22.3"` without editing shared files.
  - Acceptance tests: `tests/test_stack_rust.py` covers Rust preset equivalence over the four components, generated
    `dev:check-rust-nextest`/`dev:check-rust-deny` task names, commands and tiers, gate mapping and missing-`full`
    rejection, rendered `deny.toml` TOML validity and bans/sources-only boundary, no hooks for nextest/deny, component
    selection/exclusion, `core.license-policy` remaining required/mapped in `full`, pin/backend consistency read from
    canonical metadata, existing rustfmt/clippy regression, and isolated offline fixture sync/check.
  - Serialization points: `stacks/rust/checks.toml`, `stacks/rust/files/deny.toml.tmpl`, `stacks/rust/README.md` and
    `tests/test_stack_rust.py` only; no edits to shared engine, pins, `packs/licenses/` or shared tests.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_stack_rust tests.test_devbase_core -v`; isolated fixture `dev:sync`/`dev:check`;
    TOML template parse, markdown lint/format; no network and no secrets.

- [x] 1.5 Add the Go profile with gofmt, go vet, staticcheck and govulncheck

  - Owned paths: `stacks/go/checks.toml`, `stacks/go/README.md`, `templates/hooks/go.fmt.yml`, `tests/test_stack_go.py`
  - Dependencies: `1.1` (catalog/profile entries, pins and check contract)
  - Contract: adds new `go` profile check contracts `gofmt` (`test -z "$(gofmt -l .)"`, `fast`/`full`), `vet`
    (`go vet ./...`, `fast`/`full`), `staticcheck` (`staticcheck ./...`, `fast`/`full`) and `govulncheck`
    (`govulncheck ./...`, `full` only) with `go.fmt` staged-file hook and no hook for vet/staticcheck/govulncheck;
    documents that `gofmt`/`go vet` ship with `go = "1.27.5"`, standard-library-first guidance (`flag` default), and the
    `govulncheck` database/network caveat with offline cache/mirror behavior and `full`-only/no-hook placement; references
    pins `staticcheck = "2026.2.2"` and `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` without editing shared
    files.
  - Acceptance tests: `tests/test_stack_go.py` covers Go preset equivalence over the four components, generated
    `dev:check-go-gofmt`/`dev:check-go-vet`/`dev:check-go-staticcheck`/`dev:check-go-govulncheck` task names, commands
    and tiers, gate mapping and missing-`full` rejection naming the Go key, `go.fmt` hook staged `*.go` scope, absence
    of hooks and `pre-push` for govulncheck, component selection/exclusion, pin/backend consistency read from canonical
    metadata, Go guidance needles (bundled tooling, stdlib-first, govulncheck caveat), isolated offline fixture
    sync/check and no unit-fixture invocation of `govulncheck` or network.
  - Serialization points: new `stacks/go/**` files, `templates/hooks/go.fmt.yml` and `tests/test_stack_go.py` only; no
    edits to shared engine, pins, other stacks or shared tests.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_stack_go tests.test_devbase_core -v`; isolated fixture `dev:sync`/`dev:check`;
    markdown/YAML lint/format; no network and no secrets.

- [x] 1.6 Update shared integration tests, bilingual documentation, README/AGENTS and DevBase dogfooding resync

  - Owned paths: `tests/test_templates_hooks.py`, `tests/test_offline_project.py`, `tests/test_docs_examples.py`,
    `docs/en/**` (excluding `docs/en/reference/baseline.md`), `docs/ru/**` (excluding
    `docs/ru/reference/baseline.md`), `README.md`, `AGENTS.md`, `.devbase/devbase.py`, `.devbase/manifest.json`
    (and generated `.devbase/` resync outputs only if changed)
  - Dependencies: `1.1`, `1.2`, `1.3`, `1.4`, `1.5` (all catalog, stack contracts, hooks and templates must exist)
  - Contract: updates shared template/hook/offline fixtures for the expanded profile set and new hook/template files;
    updates EN/RU docs, stack references, how-to/adoption/toolchain/gates/components pages, README and AGENTS to
    document all new/expanded components, checks, tiers, hooks, pins/backends/licenses, preferred dependencies and
    rejected higher-sprawl Python alternatives, Node
    LTS/npm default, non-pinned Bun with license caveat and fail-closed Bun lockfiles, TypeScript/node collision
    rejection, `cargo-deny` boundary and Go govulncheck caveat with matching examples and language-switch links; runs
    `dev:sync` to resync DevBase's own managed `.devbase/devbase.py` and manifest fingerprint without changing its
    selected component set or weakening existing gates.
  - Acceptance tests: `tests/test_templates_hooks.py` discovers all expanded profiles/components dynamically and
    verifies declared templates, hooks, checks, task rendering and lefthook composition; `tests/test_offline_project.py`
    covers expanded profile/component sync/check and collision behavior offline if fixtures need updates;
    `tests/test_docs_examples.py` verifies documented config/CLI/stack examples offline, EN/RU block equality and
    language-switch links, required stack/guidance/Bun/caveat needles, absence of stale Bun default/pin or expansion
    claims, and local links; docs lint/format passes; no network in tests and no secrets.
  - Serialization points: `tests/test_templates_hooks.py`, `tests/test_offline_project.py`,
    `tests/test_docs_examples.py`, non-baseline docs, `README.md`, `AGENTS.md` and resynced `.devbase/devbase.py` /
    `.devbase/manifest.json` are owned by task `1.6`; no other task writes them.
  - Verification: markdown lint/format and YAML/TOML/JSON checks on changed docs/configs;
    `python3 -m unittest tests.test_templates_hooks tests.test_offline_project tests.test_docs_examples -v`;
    `task dev:sync` then `task dev:sync -- --dry-run` reports `No changes`; `task dev:check`; `task fast`;
    `openspec validate --all`; no secrets.

- [x] 1.7 Record baseline evidence in both locales and run final full verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.6` (and `1.1`–`1.5` through it; all implementation, tests and docs must be present)
  - Contract: no public interface change; records executed evidence for expanded Python (`uv`/`pytest`), TypeScript
    (`oxlint`/`oxfmt`/`tsc`/Vitest on Node LTS/npm), Rust (`nextest`/`cargo-deny`) and Go
    (`gofmt`/`vet`/`staticcheck`/`govulncheck`), including unchanged license policy and non-pinned Bun, with EN/RU
    equivalent content and language-switch links.
  - Acceptance tests: both baseline pages record exact commands, exit codes and durations for clean isolated toolchain
    install and binary starts of new pins (`uv 0.14.0`, `pipx:pytest 9.2.0`, `npm:typescript 7.1.2`,
    `npm:vitest 5.1.2`, `cargo-nextest 0.9.154`, `cargo-deny 0.22.3`, `go 1.27.5`, `staticcheck 2026.2.2`,
    `go:golang.org/x/vuln/cmd/govulncheck 1.11.0`), stack checks, `task dev:sync -- --dry-run`, `task dev:check`,
    gate validation, `task fast`, `task pre-push`, `task full`, `task dev:measure`, full unit suite, lint/format/type
    checks and `openspec validate --all`; both locales agree, no failed command is hidden, existing required gates remain
    in `full`, unit fixtures stay offline and no secrets appear.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned by task `1.7`;
    no other task writes them.
  - Verification: all recorded commands pass; markdown lint/format on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`; `ruff format --check`/
    `ruff check`/`ty check .`; `openspec validate --all`; advisory `openspec-verify-change` (`opsx verify`) result
    recorded before archive with CRITICAL findings fixed; no commit/archive without explicit operator approval.

## Final closeout verification

- Final baseline evidence is recorded in `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` on
  2026-12-20 with equivalent EN/RU content and language-switch links; required gates `task fast`, `task pre-push`,
  `task full` and `task dev:measure`, the full unittest suite, lint/format/type checks and `openspec validate --all`
  passed on the final tree.
- Advisory `openspec-verify-change` (`opsx verify`) was run for this change after all tasks were marked complete;
  findings were addressed and no CRITICAL findings remain. Verify is advisory only and does not replace required
  verification or operator archive approval.
- No commit, archive, push, tag or history rewrite was performed; commit or archive requires explicit operator
  approval.
