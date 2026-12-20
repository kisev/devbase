# Tasks

## Planning record

- Owned paths: `1.1` owns `scripts/bootstrap.py`, `templates/bootstrap/_common/.devbase/config.toml.tmpl`,
  `templates/bootstrap/_common/.devbase/gates.toml.tmpl`,
  `templates/bootstrap/_common/.github/workflows/ci.yml.tmpl`, `templates/bootstrap/_common/docs/en/README.md`,
  `templates/bootstrap/_common/docs/ru/README.md`, `templates/bootstrap/_common/lefthook.yml.tmpl`,
  `templates/bootstrap/_common/mise.toml.tmpl`, `templates/bootstrap/_common/taskfile.yml.tmpl`,
  `templates/agents/core.md`, `tests/test_bootstrap_contract.py`; `1.2` owns `templates/bootstrap/python/**`,
  `templates/agents/python.md`, `tests/test_bootstrap_python.py`; `1.3` owns `templates/bootstrap/typescript/**`,
  `templates/agents/typescript.md`, `tests/test_bootstrap_typescript.py`; `1.4` owns `templates/bootstrap/rust/**`,
  `templates/agents/rust.md`, `tests/test_bootstrap_rust.py`; `1.5` owns `templates/bootstrap/go/**`,
  `templates/agents/go.md`, `tests/test_bootstrap_go.py`; `1.6` owns the base `docs/en/reference/bootstrap.md`,
  `docs/ru/reference/bootstrap.md`, `docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`,
  `docs/en/README.md`, `docs/ru/README.md`, `tests/test_docs_examples.py` (separate docs-site/tauri-rust-gui changes add
  their template trees and additive sections/assertions to these base pages/tests after they land); `1.7` owns
  `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md`.
- Dependencies: `1.1` has no bootstrap task dependency but depends on the external `stack-expansion` and `ci-pack`
  contracts (stack profiles/checks/pins and canonical catalog; `ci` profile/checks/pins, managed workflows and
  project-owned caller contract) being implemented/available for common skeleton alignment and contract tests; `1.2`,
  `1.3`, `1.4` and `1.5` each depend on `1.1` and on the corresponding external `stack-expansion` stack contract
  (`python`, `typescript`, `rust`, `go` respectively); `1.6` depends on `1.1`, `1.2`, `1.3`, `1.4` and `1.5`; `1.7`
  depends on `1.1`, `1.2`, `1.3`, `1.4`, `1.5` and `1.6`. The dependency graph is acyclic. `docs-site`, Tauri and
  `devbase-skill` are separate changes: docs-site and Tauri own their template trees/agents/metadata and add their own
  sections/assertions to the base bootstrap docs pages/tests after those pages land, while `devbase-skill` owns the
  skill package/docs; the separate `conventional-commits` change (manual owner of root `AGENTS.md`, root docs and
  `templates/planning-rules/**`) is also independent. None is a bootstrap task dependency, and bootstrap docs/tests MUST
  NOT claim bootstrap alone ships docs-site/Tauri/skill artifacts.
- Contract/interface changes: `1.1` adds the standalone standard-library CLI contract `scripts/bootstrap.py list` and
  `render TEMPLATE --project --holder --year --devbase-source --output [--force]`, dynamic template discovery, the four
  placeholders, input/destination/placeholder validation, no-overwrite/`--force` output semantics, agent composition
  convention (`templates/agents/core.md` + optional `templates/agents/<template>.md` + optional non-materialized
  `templates/bootstrap/<template>/.bootstrap.toml` metadata selecting `templates/agents/<agent-stem>.md` with ATX and
  Setext H1 demotion preserving fences), common skeleton config/gates/taskfile/lefthook/mise/ci-caller/bilingual docs
  contracts and core agent rules including the Conventional Commits 1.0.0 rule inherited by generated projects;
  `1.2`–`1.5` add stack template trees with README commit-rule guidance, stack agent rules and template-specific
  sync/check contracts without editing shared engine/pins; `1.6` adds base bilingual documentation and base docs tests
  (docs-site/Tauri add their own additive sections/tests later, `devbase-skill` owns skill docs); `1.7` records evidence
  only. Existing `scripts/devbase.py`, `core/tools.toml`,
  `mise.toml`, `stacks/**`, `templates/hooks/**`, `packs/licenses/**`, `profiles/checks/license policy`, root
  `AGENTS.md`, root docs, `templates/planning-rules/**` and foundation specs remain unchanged by bootstrap. No Bun
  pin/default, no declarative profile/component manifests, no core license logic and no docs-site/Tauri/skill artifacts
  are added.
- Acceptance tests: `1.1` -> `tests/test_bootstrap_contract.py`; `1.2` -> `tests/test_bootstrap_python.py`; `1.3` ->
  `tests/test_bootstrap_typescript.py`; `1.4` -> `tests/test_bootstrap_rust.py`; `1.5` ->
  `tests/test_bootstrap_go.py`; `1.6` -> `tests/test_docs_examples.py` plus markdown lint/format on changed docs; `1.7`
  -> recorded commands in both baseline pages plus full verification `task fast`, `task pre-push`, `task full`,
  `task dev:measure`, `python3 -m unittest discover -s tests -p 'test_*.py'`, `openspec validate --all`.
- Serialization points: `scripts/bootstrap.py`, `templates/bootstrap/_common/**`, `templates/agents/core.md` and
  `tests/test_bootstrap_contract.py` are owned only by `1.1`; each stack template tree, its stack agent file and its
  test file are owned only by its single stack task (`1.2`–`1.5`); the base bootstrap docs pages, both docs indexes
  and `tests/test_docs_examples.py` are owned only by `1.6` within this change (separate docs-site/Tauri changes add
  their additive sections/assertions later); both baseline pages are owned only by `1.7`. No bootstrap task writes
  another task's paths. Shared files (`scripts/bootstrap.py`, `templates/agents/core.md`, `_common`, docs tests) have a
  single owner. `stacks/rust/files/deny.toml.tmpl` remains owned by `stack-expansion`; `1.4` only reads it and asserts
  its bootstrap copy is byte-identical. Root `AGENTS.md`, root docs and `templates/planning-rules/**` (including
  `templates/planning-rules/commits.md`) remain owned manually by the separate `conventional-commits` change; no
  bootstrap task edits them.
- Parallelism: `1.1` starts first and is the single owner of renderer/common/core-agent/contract tests; after `1.1`
  lands and `stack-expansion`/`ci-pack` contracts are available, `1.2`, `1.3`, `1.4` and `1.5` have disjoint write sets
  and may run in parallel; `1.6` sequences shared docs/docs-tests writes after all templates; `1.7` is last after `1.6`.
  No two tasks have overlapping owned paths. If `stack-expansion` or `ci-pack` is being implemented concurrently, shared
  catalog/pin files are not edited by bootstrap tasks; bootstrap only consumes their contracts and tests read canonical
  metadata.
- Ceremony: full record (shared behavior change: bootstrap CLI/output contract, common skeleton and CI caller, agent
  composition, four stack templates, offline tests, bilingual docs and baseline evidence).
- Closeout: `task fast`, `task pre-push`, `task full` and `openspec validate --all` are required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded;
  verify is not a required task gate or CI step and never replaces required checks or authorizes commit or archive
  without explicit operator approval. Enable the skill with `openspec config profile` and `openspec update` if missing.
  No commit or archive is performed by this planning step; bootstrap archives only after its foundation/optional-pack
  prerequisites (`stack-expansion`, `ci-pack`) are available and with explicit operator confirmation.

## Tasks

- [x] 1.1 Add the bootstrap renderer, common project skeleton and core agent rules with offline contract tests

  - Owned paths: `scripts/bootstrap.py`, `templates/bootstrap/_common/.devbase/config.toml.tmpl`,
    `templates/bootstrap/_common/.devbase/gates.toml.tmpl`,
    `templates/bootstrap/_common/.github/workflows/ci.yml.tmpl`, `templates/bootstrap/_common/docs/en/README.md`,
    `templates/bootstrap/_common/docs/ru/README.md`, `templates/bootstrap/_common/lefthook.yml.tmpl`,
    `templates/bootstrap/_common/mise.toml.tmpl`, `templates/bootstrap/_common/taskfile.yml.tmpl`,
    `templates/agents/core.md`, `tests/test_bootstrap_contract.py`
  - Dependencies: external `stack-expansion` and `ci-pack` contracts (stack profiles/checks/pins/canonical catalog and
    `ci` profile/checks/pins/managed reusable workflow/caller contract); no bootstrap task dependency
  - Contract: adds `scripts/bootstrap.py` standard-library Python 3.12+ CLI. `list` discovers `templates/bootstrap/`
    directories dynamically in sorted order, excluding `_common` and hidden dirs, with no hardcoded template names;
    `render` accepts `TEMPLATE`, `--project`, `--holder`, `--year`, `--devbase-source`, `--output` and optional
    `--force`; supported placeholders `@@PROJECT_NAME@@`,
    `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@`, `@@DEVBASE_SOURCE@@`; single-line/non-empty validation, project regex
    `[A-Za-z0-9][A-Za-z0-9._-]*`, four-digit year, quote/backslash/control rejection, `.tmpl` suffix stripping, UTF-8
    substitution/raw binary passthrough, unknown/unresolved token fail-closed before writes, rejection of absolute/`..`/
    symlink destinations and template `AGENTS.md`; output path non-directory rejection, conflict preflight before any
    write, no-overwrite default, explicit `--force` overwriting only planned destinations while preserving unrelated
    files, parent creation, no deletion, no network; agent composition from mandatory `templates/agents/core.md` plus
    optional `templates/agents/<template>.md` with deterministic blank-line join, keeping the core H1 and demoting H1
    headings in the optional stack section to H2 so rendered `AGENTS.md` has exactly one top-level H1; optional
    template control metadata `templates/bootstrap/<template>/.bootstrap.toml` (`schema_version = 1`,
    `agent = "<agent-stem>"`) selects `templates/agents/<agent-stem>.md` without being materialized, default absent
    metadata keeps `<template>.md`, missing default remains core-only, declared missing agent fails closed, and
    symlinks/invalid TOML/wrong schema_version/unknown keys/invalid agent identifiers fail before writes; adds common
    skeleton
    `.devbase/config.toml` selecting `core` + `ci` with `source = "@@DEVBASE_SOURCE@@"`, `[license]` holder/year
    without `spdx`, empty `[license.policy]`/`[overrides]`; `.devbase/gates.toml` maps
    `core.sync-check -> devbase-check`, `core.lefthook-validate -> lefthook-validate`,
    `core.license-policy -> dev:check-core-license-policy` in `required`/`pre-push`/`full` (never `fast`),
    `ci.actionlint -> dev:check-ci-actionlint` and
    `ci.zizmor -> dev:check-ci-zizmor` in `required`/`fast`/`pre-push`/`full`, and `test` in `required`/`pre-push`/`full`;
    `taskfile.yml` local `flatten: true` include with matching wrapper tiers; `lefthook.yml` local extend; `mise.toml`
    permissive core+ci pins (`task 3.55.0`, `lefthook 2.3.3`, `python 3.12`, `gitleaks 8.30.1`, `trivy 0.77.0`,
    `"aqua:rhysd/actionlint" 1.7.12`, `"aqua:zizmorcore/zizmor" 1.33.1`, no Bun); project-owned
    `.github/workflows/ci.yml` caller invoking local `devbase-fast.yml`, `devbase-pre-push.yml` and `devbase-full.yml`
    with `contents: read`, zizmor ignore comments and no write-all/unpinned remotes; bilingual initial
    `docs/en/README.md`/`docs/ru/README.md` with language links and the Conventional Commits 1.0.0 rule; core agent
    rules covering OpenSpec, owned paths, secrets, `full`, offline hooks/no generative review, license policy,
    sync/check, project-owned boundaries and the Conventional Commits 1.0.0 rule for every commit in DevBase and
    generated/launched projects (types `feat`/`fix`/`docs`/`style`/`refactor`/`perf`/`test`/`build`/`ci`/`chore`/
    `revert`, optional scope, English imperative description, optional body/footer, breaking changes via `!` and/or
    `BREAKING CHANGE` footer, no secrets, no history rewriting); this is a documented convention only, so no commitlint,
    new required gate, CI gate, hook, tool or commit automation is added and commits remain explicit-operator-command
    only. Consumers: `1.2`–`1.6`; future docs-site/Tauri templates discovered automatically when added by separate
    changes; root `AGENTS.md`/root docs/planning-rules (including `templates/planning-rules/commits.md`) are not edited
    here.
  - Acceptance tests: `tests/test_bootstrap_contract.py` covers sorted deterministic `list` including temporary
    `extra-stack` and excluding `_common`/hidden; unknown template failure with no output; two-render byte determinism
    and offline proxies; all four placeholders replaced with no leftover tokens; invalid/empty/multi-line/year/project
    values and unknown placeholder fail before writes; path traversal/symlink/`AGENTS.md` template rejection; output
    file rejection; conflict preflight leaves edited/deleted/missing/unrelated files untouched without `--force`;
    `--force` restores planned destinations and preserves unrelated `notes.txt`; common skeleton TOML parse and
    standard-library YAML structural checks with no optional `yq` skip, config/gates/taskfile/lefthook/mise/ci-caller/
    docs assertions including license absent from `fast`, CI checks in `fast`/`full`, all required/mapped tasks in
    `full`, EN/RU links and long-source line lengths; core `AGENTS.md` composition and rendered `AGENTS.md` assert
    Conventional Commits 1.0.0 with all eleven types, optional scope, English imperative description, optional
    body/footer, `!`/`BREAKING CHANGE` breaking markers, no secrets and no history rewrite; both common docs pages
    surface the rule; no commitlint/gate/hook/tool or commit automation is added for commits; agent composition with
    temporary stack agent, single-H1 demotion for both ATX and Setext H1 headings preserving fences, core-only when
    absent, template `AGENTS.md` rejection; template `.bootstrap.toml` metadata selects an alternate agent without being
    materialized and defaults remain unchanged; invalid metadata and missing declared agents fail closed before
    writes; secret-pattern scan of templates, agent and rendered output; no network or secrets.
  - Serialization points: `scripts/bootstrap.py`, `templates/bootstrap/_common/**`, `templates/agents/core.md` and
    `tests/test_bootstrap_contract.py` are owned only by task `1.1`; no other task edits them.
  - Verification: `ruff format --check`/`ruff check` on `scripts/bootstrap.py` and `tests/test_bootstrap_contract.py`;
    `python3 -m unittest tests.test_bootstrap_contract -v`; markdown lint/format on common docs/core agent; rendered
    TOML/YAML parse checks offline; `openspec validate --all`; no network and no secrets.

- [x] 1.2 Add the Python bootstrap template and Python agent instructions

  - Owned paths: `templates/bootstrap/python/pyproject.toml.tmpl`,
    `templates/bootstrap/python/uv.lock.tmpl`, `templates/bootstrap/python/src/app/__init__.py.tmpl`,
    `templates/bootstrap/python/src/app/cli.py.tmpl`, `templates/bootstrap/python/tests/test_cli.py.tmpl`,
    `templates/bootstrap/python/README.md.tmpl`, `templates/bootstrap/python/.devbase/config.toml.tmpl`,
    `templates/bootstrap/python/.devbase/gates.toml.tmpl`, `templates/bootstrap/python/taskfile.yml.tmpl`,
    `templates/bootstrap/python/mise.toml.tmpl`, `templates/agents/python.md`, `tests/test_bootstrap_python.py`
  - Dependencies: `1.1`; external `stack-expansion` Python profile contract (`python.ruff`, `python.ty`, `python.uv`,
    `python.pytest`, pins `ruff 0.17.8`, `ty 1.5.0`, `uv 0.14.0`, `pipx:pytest 9.2.0`) and `ci-pack` contract through
    `1.1`
  - Contract: adds Python stack template selecting profiles `["core", "ci", "python"]` with
    `exclude_components = ["python.pytest"]`; uv metadata `pyproject.toml` (`requires-python >=3.12`, empty
    `dependencies`, console script `app.cli:main`, `[tool.uv] package = false`) and minimal `uv.lock` virtual package;
    standard-library-only `argparse` CLI under `src/app/` and `unittest` tests under `tests/`; no `pytest`/`typer`/
    `pydantic` runtime dependency; gates/profile_checks include core+ci and `python.ruff-check`, `python.ruff-format`,
    `python.ty`, `python.uv-lock` in `fast`/`pre-push`/`full` with `test` in `required`/`pre-push`/`full`, no
    `python.pytest`/`dev:check-python-pytest`, and license policy only `pre-push`/`full`; taskfile `test` runs
    `python3 -m unittest discover -s tests -v`, wrappers include selected tasks; mise pins core+ci plus `ruff`, `ty`,
    `uv` (no `pytest` pin while excluded); README surfaces the inherited Conventional Commits 1.0.0 rule and Python
    agent guidance (argparse/unittest/uv/ruff/ty/optional `python.pytest` exclusion note, no duplicate linters).
    Consumer: `1.6` docs.
  - Acceptance tests: `tests/test_bootstrap_python.py` covers template/agent presence, non-empty, no secret patterns;
    deterministic CLI render and no unresolved placeholders; rendering includes common skeleton, stack files, composed
    `AGENTS.md` core+Python headings and project name; `pyproject.toml`/`uv.lock` TOML parse and no third-party deps or
    pytest/typer/pydantic references; argparse/unittest source and test markers; gates exact core+ci+python
    `[profile_checks]` without `python.pytest`, required/mapped tasks in `full`, `dev:check-core-license-policy` absent
    from `fast`, CI checks in `fast`/`full`; taskfile flatten/include/unittest task/wrapper calls; mise pins against
    `core/tools.toml`; README/agent guidance needles including the inherited Conventional Commits 1.0.0 rule in
    `AGENTS.md`, `README.md`, `docs/en/README.md` and `docs/ru/README.md`; offline
    `python3 -m unittest discover -s tests -v` (2 tests) and CLI `PYTHONPATH=src` greeting; isolated sync/check/gates
    fixture using local explicit sync via config
    `source = ROOT` (not initial pinned `--devbase`), asserting manifest `schema_version = 3`, canonical `base_source`
    URL/full commit, `base_fingerprint`, components core+ci+python minus `python.pytest`, no `core.secrets`/
    `core.vulnerabilities`, synced `LICENSE` MIT holder/year, `.editorconfig`, `.devbase/devbase.py`,
    `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, manifest, `ruff.toml`, `ty.toml`, CI managed workflows, project
    owned files unchanged, repeat sync `No changes`, `check` `OK`, pinned `sync --devbase ROOT` clean no-op, dry-run no
    writes, `gates` `ok`; no network/secrets.
  - Serialization points: all listed Python template files, `templates/agents/python.md` and
    `tests/test_bootstrap_python.py` are owned only by task `1.2`; no edits to shared renderer/common/core agent/docs or
    shared tests.
  - Verification: `ruff format --check`/`ruff check` on `tests/test_bootstrap_python.py`; markdown lint/format on
    Python README/agent; `python3 -m unittest tests.test_bootstrap_python -v`; isolated offline fixture sync/check/gates;
    `openspec validate --all`; no network and no secrets.

- [x] 1.3 Add the TypeScript bootstrap template and TypeScript agent instructions

  - Owned paths: `templates/bootstrap/typescript/package.json.tmpl`,
    `templates/bootstrap/typescript/tsconfig.json.tmpl`, `templates/bootstrap/typescript/.gitignore`,
    `templates/bootstrap/typescript/src/index.ts.tmpl`, `templates/bootstrap/typescript/tests/index.test.ts.tmpl`,
    `templates/bootstrap/typescript/README.md.tmpl`, `templates/bootstrap/typescript/.devbase/config.toml.tmpl`,
    `templates/bootstrap/typescript/.devbase/gates.toml.tmpl`, `templates/bootstrap/typescript/taskfile.yml.tmpl`,
    `templates/bootstrap/typescript/mise.toml.tmpl`, `templates/agents/typescript.md`,
    `tests/test_bootstrap_typescript.py`
  - Dependencies: `1.1`; external `stack-expansion` TypeScript profile contract (`typescript.oxlint`,
    `typescript.oxfmt`, `typescript.tsc`, `typescript.vitest`, pins `node 22.24.0`, `npm:oxlint 1.95.0`,
    `npm:oxfmt 0.80.0`, `npm:typescript 7.1.2`, `npm:vitest 5.1.2`) and `ci-pack` contract through `1.1`
  - Contract: adds TypeScript template selecting profiles `["core", "ci", "typescript"]`; `package.json` (`private`,
    `type: module`, `engines.node = "22.24.0"` plus npm range, scripts `lint`, `format`, `format:check`, `typecheck`,
    `test`, `build`, `check` using `oxlint .`, `oxfmt .`, `oxfmt --check .`, `tsc --noEmit`, `vitest run`,
    `tsc -p tsconfig.json`, exact devDependencies `oxfmt 0.80.0`, `oxlint 1.95.0`, `typescript 7.1.2`,
    `vitest 5.1.2`, no runtime dependencies); strict `tsconfig.json` (`strict`, `noUncheckedIndexedAccess`,
    `exactOptionalPropertyTypes`, `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noUnusedLocals`,
    `noUnusedParameters`, ES2024 module/bundler settings); `src/index.ts` and Vitest `tests/index.test.ts`;
    `.gitignore`; no Bun pin/default/script/`bun.lock`/`bun.lockb`/`package-lock.json`/`node_modules`; README/agent
    guidance Node LTS/npm default, Bun optional user-installed `NOASSERTION`/LGPL caveat, Oxc/Vitest ownership and
    reject duplicate ESLint/Prettier/Jest, `node:util` `parseArgs` default and Commander only when justified, license
    policy fail-closed Bun/package-without-lockfile and instruction to generate `package-lock.json` with `npm install`
    before license check, and README surfaces the inherited Conventional Commits 1.0.0 rule; gates include core+ci and
    `typescript.oxlint`, `typescript.oxfmt-format`, `typescript.tsc` in
    `fast`/`pre-push`/`full` and `typescript.vitest` in `pre-push`/`full`; taskfile `test` runs `npm test`, wrappers
    include selected tasks; mise pins core+ci plus node/oxlint/oxfmt/typescript/vitest (no Bun). Consumer: `1.6` docs.
  - Acceptance tests: `tests/test_bootstrap_typescript.py` covers template/agent presence/no secrets/placeholders;
    deterministic render and snapshot equality; rendered file list including common skeleton/docs/core+TS
    `AGENTS.md`; absence of `bun.lock`, `bun.lockb`, `package-lock.json`, `node_modules`; JSON parse of
    `package.json`/`tsconfig.json`; `package.json` name/private/type/engines/scripts/devDependencies exact values
    matching `core/tools.toml` pins and no dependencies or Bun references; strict tsconfig options/include; source and
    Vitest test markers; gates/profile_checks core+ci+typescript with tet tiers, all mapped/required tasks in `full`,
    license not in `fast`, CI checks in `fast`/`full`; taskfile include/npm test/wrappers; mise pins vs canonical and no
    bun; README/agent needles including inherited Conventional Commits 1.0.0 rule in `AGENTS.md`, `README.md`,
    `docs/en/README.md` and `docs/ru/README.md`; isolated sync/check/gates fixture via local explicit sync, manifest
    `schema_version = 3`,
    canonical base_source commit URL/fingerprint, components core+ci+typescript, no `core.secrets`/`core.vulnerabilities`,
    managed `.oxlintrc.json`/`.oxfmtrc.json`/`LICENSE`/devbase files, project-owned unchanged, repeat sync `No changes`,
    `check` `OK`, pinned no-op sync, dry-run no writes, `gates` `ok`; no npm install/network/secrets.
  - Serialization points: all listed TypeScript template files, `templates/agents/typescript.md` and
    `tests/test_bootstrap_typescript.py` are owned only by task `1.3`; no edits to shared renderer/common/core agent/docs
    or shared tests.
  - Verification: `ruff format --check`/`ruff check` on `tests/test_bootstrap_typescript.py`; markdown lint/format on
    TypeScript README/agent; JSON/YAML/TOML parse checks; `python3 -m unittest tests.test_bootstrap_typescript -v`;
    isolated offline fixture sync/check/gates; `openspec validate --all`; no network and no secrets.

- [x] 1.4 Add the Rust bootstrap template and Rust agent instructions

  - Owned paths: `templates/bootstrap/rust/Cargo.toml.tmpl`, `templates/bootstrap/rust/src/main.rs.tmpl`,
    `templates/bootstrap/rust/src/lib.rs`, `templates/bootstrap/rust/tests/cli.rs.tmpl`,
    `templates/bootstrap/rust/.config/nextest.toml`, `templates/bootstrap/rust/deny.toml`,
    `templates/bootstrap/rust/README.md.tmpl`, `templates/bootstrap/rust/.devbase/config.toml.tmpl`,
    `templates/bootstrap/rust/.devbase/gates.toml.tmpl`, `templates/bootstrap/rust/taskfile.yml.tmpl`,
    `templates/bootstrap/rust/mise.toml.tmpl`, `templates/agents/rust.md`,
    `tests/test_bootstrap_rust.py`
  - Dependencies: `1.1`; external `stack-expansion` Rust profile contract (`rust.rustfmt`, `rust.clippy`,
    `rust.nextest`, `rust.deny`, pins `rust 1.88.0`, `cargo-nextest 0.9.154`, `cargo-deny 0.22.3`, managed
    `stacks/rust/files/deny.toml.tmpl`) and `ci-pack` contract through `1.1`
  - Contract: adds Rust template selecting profiles `["core", "ci", "rust"]`; `Cargo.toml` binary package with
    `clap = { version = "4.6.10", features = ["derive"] }` (MIT OR Apache-2.0) and guidance comments for
    `anyhow`/`thiserror`/`serde`, MIT license, `publish = false`; `src/main.rs` clap derive CLI, `src/lib.rs`
    greeting + unit tests, `tests/cli.rs` binary integration test using `CARGO_BIN_EXE_@@PROJECT_NAME@@`;
    `.config/nextest.toml` project-owned fail-fast/retry profile; `deny.toml` byte-identical to
    `stacks/rust/files/deny.toml.tmpl` with only `[bans]`/`[sources]` and no `[licenses]`/`[advisories]`; README/agent
    guidance clap derive, anyhow/thiserror/serde preferred after license review, `cargo nextest run`,
    `cargo deny --offline check bans sources`, `cargo fetch --locked` prerequisite, `core.license-policy` authoritative
    and not duplicated/weakened, and README surfaces the inherited Conventional Commits 1.0.0 rule;
    gates/profile_checks include core+ci and `rust.rustfmt` in `fast`/`pre-push`/`full`,
    `rust.clippy`, `rust.nextest`, `rust.deny` in `pre-push`/`full` with `test` in required/pre-push/full; taskfile `test`
    runs `cargo nextest run`, wrappers include selected tasks; mise pins core+ci plus rust/cargo-nextest/cargo-deny.
    Consumer: `1.6` docs.
  - Acceptance tests: `tests/test_bootstrap_rust.py` covers template/agent presence/no secrets/placeholders and
    `deny.toml` byte equality with `stacks/rust/files/deny.toml.tmpl`; deterministic render/snapshots; Cargo.toml TOML
    parse package/clap 4.x derive/rust-version/license; `src/main.rs`, `src/lib.rs` and integration test markers;
    nextest parse; deny TOML parse without `licenses`/`advisories` and expected bans/sources values; gates exact
    core+ci+rust profile_checks and tiers, license not in `fast`, CI checks in `fast`/`full`, all mapped/required in
    `full`; taskfile flatten/cargo nextest/task wrappers; mise pins vs canonical; README/agent needles including
    inherited Conventional Commits 1.0.0 rule in `AGENTS.md`, `README.md`, `docs/en/README.md` and
    `docs/ru/README.md`; isolated sync/check/gates fixture via local explicit sync, manifest schema 3 canonical
    base_source URL/full commit/fingerprint,
    components core+ci+rust, no `core.secrets`/`core.vulnerabilities`, managed rustfmt/clippy/deny (identical file
    recorded without conflict)/LICENSE/devbase files, project-owned unchanged, repeat sync `No changes`, `check` `OK`,
    pinned no-op sync, dry-run no writes, `gates` `ok`; no cargo invocation/network/secrets.
  - Serialization points: all listed Rust template files, `templates/agents/rust.md` and `tests/test_bootstrap_rust.py`
    are owned only by task `1.4`; no edits to shared renderer/common/core agent/docs, shared tests or
    `stacks/rust/files/deny.toml.tmpl` (read-only dependency owned by `stack-expansion`).
  - Verification: `ruff format --check`/`ruff check` on `tests/test_bootstrap_rust.py`; markdown lint/format on Rust
    README/agent; TOML parse checks; `python3 -m unittest tests.test_bootstrap_rust -v`; isolated offline fixture
    sync/check/gates; `openspec validate --all`; no network and no secrets.

- [x] 1.5 Add the Go bootstrap template and Go agent instructions

  - Owned paths: `templates/bootstrap/go/go.mod.tmpl`, `templates/bootstrap/go/cmd/app/main.go.tmpl`,
    `templates/bootstrap/go/internal/app/app.go.tmpl`, `templates/bootstrap/go/internal/app/app_test.go.tmpl`,
    `templates/bootstrap/go/README.md.tmpl`, `templates/bootstrap/go/.devbase/config.toml.tmpl`,
    `templates/bootstrap/go/.devbase/gates.toml.tmpl`, `templates/bootstrap/go/taskfile.yml.tmpl`,
    `templates/bootstrap/go/mise.toml.tmpl`, `templates/agents/go.md`, `tests/test_bootstrap_go.py`
  - Dependencies: `1.1`; external `stack-expansion` Go profile contract (`go.fmt`, `go.vet`, `go.staticcheck`,
    `go.govulncheck`, pins `go 1.27.5`, `staticcheck 2026.2.2`,
    `go:golang.org/x/vuln/cmd/govulncheck 1.11.0`) and `ci-pack` contract through `1.1`
  - Contract: adds Go template selecting profiles `["core", "ci", "go"]`; `go.mod` module `example.com/@@PROJECT_NAME@@`
    with `go 1.27.5` and no `require`; `cmd/app/main.go` thin entry point; `internal/app/app.go` standard-library `flag`
    CLI (`--name`, `Greeting`, `Run`) and `internal/app/app_test.go` standard-library `testing` tests including
    unknown-flag exit 2, no third-party runtime deps; README/agent guidance standard-library-first and `flag` default
    with `cobra`/`pflag`/`urfave/cli`/`kong` rejected unless recorded reason, `gofmt -l .`/`gofmt -w .`, `go vet ./...`,
    `staticcheck ./...`, `go test ./...`, `govulncheck ./...` `full`-only with offline module cache/local vulnerability
    database caveat (unreachable DB is failure, never pass), no stale core vulnerability scan claim,
    `core.license-policy` authoritative with `go.mod`/`go.sum` offline metadata and permissive pins, and README surfaces
    the inherited Conventional Commits 1.0.0 rule; gates/profile_checks include core+ci and
    `go.gofmt`, `go.vet`, `go.staticcheck` in `fast`/`pre-push`/`full`, `go.govulncheck` only in `full`, license policy
    only pre-push/full; taskfile `test` runs `go test ./...`, wrappers include selected tasks (govulncheck only full);
    mise pins core+ci plus go/staticcheck/govulncheck. Consumer: `1.6` docs.
  - Acceptance tests: `tests/test_bootstrap_go.py` covers template/agent presence/no secrets/placeholders; deterministic
    render/snapshots; go.mod module/go version/no require/no go.sum; source `flag`/`testing`/local imports and no
    `github.com/`/cobra/pflag/urfave/kong/testify; gates exact core+ci+go profile_checks and tiers (`govulncheck` only
    full, not fast/pre-push), license not in `fast`, CI checks in `fast`/`full`, all mapped/required in `full`; taskfile
    flatten/go test ./.../task wrappers; mise pins vs canonical; README/agent needles including govulncheck DB caveat,
    `core.license-policy`, `[profile_checks]`/`full`, secrets and inherited Conventional Commits 1.0.0 rule in
    `AGENTS.md`, `README.md`, `docs/en/README.md` and `docs/ru/README.md`; isolated sync/check/gates fixture via local
    explicit sync,
    manifest schema 3 canonical base_source URL/full commit/fingerprint, components core+ci+go, no
    `core.secrets`/`core.vulnerabilities`, generated tasks/commands including gofmt/vet/staticcheck/govulncheck, generated
    lefthook `gofmt` glob `*.go` staged files, synced LICENSE/devbase files, project-owned unchanged, repeat sync
    `No changes`, `check` `OK`, pinned no-op sync, dry-run no writes, `gates` `ok`; no network/go invocation/secrets.
  - Serialization points: all listed Go template files, `templates/agents/go.md` and `tests/test_bootstrap_go.py` are
    owned only by task `1.5`; no edits to shared renderer/common/core agent/docs or shared tests.
  - Verification: `ruff format --check`/`ruff check` on `tests/test_bootstrap_go.py`; markdown lint/format on Go
    README/agent; TOML parse checks; `python3 -m unittest tests.test_bootstrap_go -v`; isolated offline fixture
    sync/check/gates; `openspec validate --all`; no network and no secrets.

- [x] 1.6 Document bootstrap in English and Russian with language-switch links and update docs tests

  - Owned paths: `docs/en/reference/bootstrap.md`, `docs/ru/reference/bootstrap.md`,
    `docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`, `docs/en/README.md`, `docs/ru/README.md`,
    `tests/test_docs_examples.py`
  - Dependencies: `1.1`, `1.2`, `1.3`, `1.4`, `1.5` (all renderer, skeleton, templates and agents must be implemented)
  - Contract: adds the base localized Diátaxis reference/how-to pages with language-switch links and equivalent fenced
    blocks covering `scripts/bootstrap.py list`/`render`, required flags, `--force`, four placeholders, input/path
    validation, no-overwrite/conflict behavior, dynamic template discovery ready for separate docs-site/Tauri template
    trees, common skeleton files and profiles `core` + `ci` + stack, foundation config (`[license]` holder/year/no
    spdx, `[license.policy]`, `[overrides]`), gates and `full` preservation, license policy only `pre-push`/`full`
    (never `fast`), mandatory CI `actionlint`/`zizmor`, project-owned `.github/workflows/ci.yml` caller for
    `devbase-fast`/`devbase-pre-push`/`devbase-full` managed workflows, agent composition (`core.md` + stack including
    ATX/Setext H1 demotion), four base templates (Python uv/stdlib; TypeScript Node LTS `22.24.0`/npm and optional Bun
    `NOASSERTION`/LGPL caveat with unchanged fail-closed Bun/package-without-lockfile license policy; Rust
    clap/nextest/deny bans-sources/`core.license-policy`; Go stdlib `flag`/`testing`/`gofmt`/`vet`/`staticcheck`/
    `govulncheck` offline DB caveat), inherited Conventional Commits 1.0.0 rules in generated projects, and the
    cross-change ownership boundary: bootstrap owns these base pages/tests, the separate docs-site and tauri-rust-gui
    changes add their template trees plus additive sections/assertions to these pages/tests after the base pages land
    (bootstrap does not ship docs-site/Tauri/skill alone), `devbase-skill` owns skill files/docs, and root shared
    `conventional-commits` files remain separately owned; also includes a runnable render/sync/check/fast example.
    Updates both docs indexes to link the new pages. Updates `tests/test_docs_examples.py`: adds the four bootstrap
    pages to `LOCALIZED_PAGES`, removes them from `REMOVED_EXPANSION_PAGES`, verifies base required needles including
    Conventional Commits inheritance in documented and rendered examples, EN/RU fenced-block equality,
    language-switch/local links, absence of stale WIP claims (`core.secrets`, `core.vulnerabilities`, required `spdx`,
    Bun default/pin/lockfile support, or claims that bootstrap alone ships docs-site/Tauri/skill artifacts), no secrets,
    and executes the documented bootstrap render command offline into a temporary directory. Does not edit root
    `AGENTS.md`, root docs or `templates/planning-rules/**`.
  - Acceptance tests: `tests/test_docs_examples.py` passes with updated localized/removed page expectations, base
    template CLI/placeholder/pin/Node/npm/Bun/license/CI/caveat/Conventional Commits needles in both locales, equal
    EN/RU fenced blocks, resolvable local/language links, documented render example running offline with inherited
    Conventional Commits rule, and stale-claim absence (including no bootstrap-alone docs-site/Tauri/skill claim, while
    separate changes own their additive sections/tests); markdownlint/mdformat on changed docs/indexes pass; no secrets.
  - Serialization points: all four base bootstrap docs pages, `docs/en/README.md`, `docs/ru/README.md` and
    `tests/test_docs_examples.py` are owned only by task `1.6` within this change; no other bootstrap task writes them
    and `1.1`–`1.5`/`1.7` do not edit docs tests or these pages. The separate docs-site and tauri-rust-gui changes own
    additive sections/assertions to these base pages/tests and their own template trees; `devbase-skill` owns the skill
    package/pages; root shared `conventional-commits` files remain separate. Cross-change edits serialize after base
    pages land.
  - Verification: markdownlint-cli2 and mdformat --check on changed Markdown files;
    `python3 -m unittest tests.test_docs_examples -v`; `task fast`; `task dev:check`; `openspec validate --all`; local
    links/language-switch checks and no secrets; no network.

- [x] 1.7 Record bootstrap baseline evidence in both locales and run final full verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2`, `1.3`, `1.4`, `1.5`, `1.6` (all implementation, tests and docs must be present)
  - Contract: records executed bootstrap evidence in both baseline pages with equivalent EN/RU content and
    language-switch links: renderer contract tests, template smoke tests including inherited Conventional Commits 1.0.0
    assertions in generated `AGENTS.md`/README/docs, isolated sync/check/gates fixtures for all four templates, Python
    stdlib unittest/CLI smoke, real clean-render determinism and no-secret checks, docs checks, gate validation,
    `task dev:sync -- --dry-run`/`task dev:check` for DevBase dogfooding (unchanged selection/output except none),
    `task fast`, `task pre-push`, `task full`, `task dev:measure`, full unit suite, lint/format/type checks and
    `openspec validate --all`; explicitly states docs-site, Tauri, DevBase skill and root `conventional-commits` shared
    files are separate changes not edited here (docs-site/Tauri own their additive template/docs/test sections on these
    base pages, skill owns its package/docs, conventional-commits owns root shared files),
    Bun is not pinned/default and Bun lockfiles remain fail-closed, license policy is unchanged and `full` remains the
    merge gate. Records advisory `openspec-verify-change` (`opsx verify`) result with CRITICAL findings fixed before
    archive and that commit/archive requires explicit operator approval.
  - Acceptance tests: all recorded commands pass; both baseline pages record exact commands, exit codes and durations
    with no failed command hidden, including Conventional Commits 1.0.0 inheritance checks; EN/RU content equivalent;
    markdownlint/mdformat on both baselines pass; docs tests needles pass; no network-dependent evidence or secrets.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned only by task
    `1.7`; no other task writes them.
  - Verification: all recorded commands pass; markdown lint/format on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`; `ruff format --check`/
    `ruff check`/`ty check .`; `openspec validate --all`; advisory `openspec-verify-change` (`opsx verify`) result
    recorded before archive with CRITICAL findings fixed; no commit or archive without explicit operator approval.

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
