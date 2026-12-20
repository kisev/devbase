# Tasks

## Planning record

- Owned paths: `1.1` owns `templates/bootstrap/tauri-rust-gui/**`, `tests/test_bootstrap_tauri.py`, `core/tools.toml`,
  `mise.toml`, `tests/test_toolchain.py`; `1.2` owns `docs/en/reference/bootstrap.md`, `docs/ru/reference/bootstrap.md`,
  `docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`, `docs/en/reference/toolchain.md`,
  `docs/ru/reference/toolchain.md`, `tests/test_docs_examples.py`; `1.3` owns `docs/en/reference/baseline.md`,
  `docs/ru/reference/baseline.md`.
- Dependencies: `1.1` depends on the bootstrap renderer/common skeleton change (`scripts/bootstrap.py`,
  `templates/bootstrap/_common/**`, `templates/agents/{core,rust}.md`), on `stack-expansion` (Rust and TypeScript
  profile checks/artifacts/hooks/pins consumed by the template) and on `ci-pack` (`ci` profile/`ci.actionlint`/
  `ci.zizmor`/`ci.github` managed workflows and setup action); it is separate from the bootstrap base templates and does
  not edit them. `1.2` depends on `1.1` and on the bootstrap base-template docs pages existing (bootstrap owns the base
  docs pages/tests; Tauri adds additive Tauri sections/assertions after those pages are created). `1.3` depends on `1.1`
  and `1.2`. The dependency graph is acyclic.
- Contract/interface changes: `1.1` adds the `templates/bootstrap/tauri-rust-gui/` template contract consumed by
  `scripts/bootstrap.py`, including `.bootstrap.toml` metadata (`schema_version = 1`, `agent = "rust"`), selection of
  `core`/`ci`/`rust`/`typescript` profiles and the canonical `"npm:@tauri-apps/cli" = "2.13.1"` tool pin mirrored in
  `mise.toml` and toolchain tests; it adds no new profile, component, catalog entry, check, hook, workflow template or
  engine contract because `ci` checks/pins/managed workflows are consumed from `ci-pack`. `1.2` changes no
  code/interface contract and documents the template/pins/gates/boundaries, adding Tauri sections/assertions to the
  bootstrap-owned base docs pages/tests. `1.3` changes no contract and records executed evidence. Existing
  `packs/licenses/`/`core.license-policy`, bootstrap renderer/common skeleton/base templates, profiles, hooks and gates
  remain unchanged; no `spdx` field, `core.secrets`/`core.vulnerabilities`, Bun/Electron/VitePress pin, Rune
  implementation or declarative manifest contract is added.
- Acceptance tests: `1.1` -> `tests/test_bootstrap_tauri.py` (new) and `tests/test_toolchain.py`; `1.2` ->
  `tests/test_docs_examples.py` plus markdown/docs checks on changed EN/RU pages; `1.3` -> recorded commands in both
  baseline pages plus full verification `task fast`, `task pre-push`, `task full`, `task dev:measure`,
  `python3 -m unittest discover -s tests -p 'test_*.py' -v`, `openspec validate --all`.
- Serialization points: `templates/bootstrap/tauri-rust-gui/**` and `tests/test_bootstrap_tauri.py` are owned only by
  `1.1`; shared `core/tools.toml`, `mise.toml` and `tests/test_toolchain.py` are owned only by `1.1` within this change
  and MUST be sequenced after `stack-expansion` and coordinated with other active pin-touching changes (`ci-pack`,
  docs-site) rather than edited concurrently. Bootstrap renderer/common skeleton, agent templates and base templates are
  read-only dependency contracts and are not edited. Non-baseline docs pages and `tests/test_docs_examples.py` are owned
  only by `1.2`, sequenced after the bootstrap base-template docs change creates those pages. Both baseline pages are
  owned only by `1.3`. No task writes another task's paths; shared/generated files are sequenced through `1.1`, `1.2`
  and `1.3`.
- Parallelism: `1.1` starts first within this change and is the single owner of template/pin/shared-toolchain writes;
  `1.2` waits for `1.1` and bootstrap docs pages; `1.3` is last after `1.2`. No two tasks in this change have overlapping
  write sets. If other active optional-pack changes touch shared pins/docs/baselines concurrently, their shared paths must
  be serialized/rebased from this change's single owners rather than edited by their tasks.
- Ceremony: full record (shared behavior change: bootstrap template contract, canonical tool pin, docs and baseline
  evidence).
- Closeout: `task full` and `openspec validate --all` are required; advisory `openspec-verify-change` (`opsx verify`)
  runs before archive with CRITICAL findings fixed and its result recorded; verify is not a required task gate or CI
  step and does not authorize commit or archive without explicit operator approval. No commit or archive is performed by
  this planning step.

## Tasks

- [x] 1.1 Add the Tauri 2 Rust GUI template tree, canonical CLI pin and offline bootstrap tests

  - Owned paths: `templates/bootstrap/tauri-rust-gui/**`, `tests/test_bootstrap_tauri.py`, `core/tools.toml`,
    `mise.toml`, `tests/test_toolchain.py`
  - Dependencies: bootstrap renderer/common skeleton change (`scripts/bootstrap.py`, `templates/bootstrap/_common/**`,
    `templates/agents/{core,rust}.md`) and `stack-expansion` (Rust and TypeScript profile contracts/pins/checks/hooks);
    separate from bootstrap base templates, which are only read if needed and never edited.
  - Contract: adds the Tauri 2 default Rust GUI template tree under `templates/bootstrap/tauri-rust-gui/`: template
    `.bootstrap.toml` metadata (`schema_version = 1`, `agent = "rust"`, never materialized) selecting
    `templates/agents/rust.md` composition; project `.devbase/config.toml.tmpl`
    (`profiles = ["core", "ci", "rust", "typescript"]`, rendered `source`, `[license]` holder/year only with no `spdx`,
    `[license.policy]` and overrides), `.devbase/gates.toml.tmpl` mapping `core.sync-check`,
    `core.lefthook-validate`, `core.license-policy`, `ci.actionlint`, `ci.zizmor`, `rust.rustfmt`, `rust.clippy`,
    `rust.nextest`, `rust.deny`, `typescript.oxlint`, `typescript.oxfmt-format`, `typescript.tsc` and
    `typescript.vitest` to tasks in `required`/`fast`/`pre-push`/`full` with `core.license-policy` in `pre-push`/`full`
    only and no hook, no `core.secrets`/`core.vulnerabilities`; `mise.toml.tmpl` with explicit canonical core/ci/rust/
    typescript pins including `"aqua:rhysd/actionlint" = "1.7.12"`, `"aqua:zizmorcore/zizmor" = "1.33.1"` and
    `"npm:@tauri-apps/cli" = "2.13.1"` and no Bun/Electron/VitePress key; `taskfile.yml.tmpl` with `test`, `dev`,
    `build`, `fast` (including CI actionlint/zizmor checks), `pre-push`, `full`; `README.md.tmpl` with explicit initial
    local source sync before `task dev:sync`, icon generation instructions, Bun `NOASSERTION`/statically linked LGPL
    components wording and managed-workflow third-party action SHA-pinning with local `./` references;
    `package.json.tmpl`/`package-lock.json` pinned to Node LTS `22.24.0` + `npm` and exact devDependencies
    `@tauri-apps/cli` `2.13.1`, `oxfmt` `0.80.0`, `oxlint` `1.95.0`, `typescript` `7.1.2`, `vite` `8.4.4`,
    `vitest` `5.1.2` with npm scripts and no runtime/Bun/Electron/VitePress dependency; `tsconfig.json.tmpl`,
    `vite.config.ts.tmpl`, `index.html.tmpl`, `src/main.ts.tmpl`, `src/main.test.ts.tmpl`; project workspace `Cargo.toml`,
    `src-tauri/Cargo.toml` (Tauri 2-line crate version constraints `tauri = "2.13.1"`, `tauri-build = "2.8.1"` resolved
    exactly through `Cargo.lock`, `tauri_app_lib` cdylib/rlib/staticlib, edition 2021, rust-version `1.88`, MIT, no
    Rune/Electron), `src-tauri/build.rs`, `src-tauri/src/main.rs`,
    `src-tauri/src/lib.rs`, `src-tauri/tauri.conf.json.tmpl` (schema config/2, npm dev/build hooks, devUrl
    `http://127.0.0.1:1420`, frontendDist `../dist`, `withGlobalTauri: false`, `main` window, bundle icons),
    `src-tauri/capabilities/default.json` (desktop schema, windows `main`, permissions `core:default` only),
    `src-tauri/icons/README.md` (generation instructions only, no binary placeholder icons), `.gitignore`,
    `.config/nextest.toml` and bans/sources-only `deny.toml` matching `stacks/rust/files/deny.toml.tmpl`; template tree
    defines no `AGENTS.md` so the renderer composes core + Rust agent rules. Selecting `ci` makes sync materialize the
    managed `devbase-*.yml` reusable workflows and `.github/actions/devbase-setup/action.yml` so the project-owned
    `.github/workflows/ci.yml` caller references existing local workflows. Adds canonical
    `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT) to `core/tools.toml`, mirrors it in `mise.toml`, updates
    `tests/test_toolchain.py` binary/expected-pin/absent-tool assertions and adds no new profile/component/catalog/check/
    hook, no Bun/Electron/VitePress pin, no Rune implementation and no license-policy change. Consumers: `1.2` docs/tests.
  - Acceptance tests: new `tests/test_bootstrap_tauri.py` (standard library only, offline unreachable proxies, no
    network installs/secrets, stdlib YAML structural checks without optional `yq` skips) covers required template files
    non-empty including `.bootstrap.toml`; allowed placeholders only and no unresolved placeholders after render;
    secret-pattern scan; icons directory only `README.md` with `tauri -- icon`/expected file/secrets notes and no binary
    placeholders; deterministic render snapshots; README quick-start command order with explicit initial local source
    sync before `task dev:sync` and offline execution of the documented source sync; wording checks for icon generation,
    Bun `NOASSERTION`/statically linked LGPL components, Tauri 2-line crate constraints, managed-workflow third-party
    action SHA pinning with local `./` references and rejection of "greeting command"; parsed Tauri 2
    markers/Cargo workspace/`src-tauri` crate/build.rs/main.rs/lib.rs; package.json and lockfile v3 exact pins, Node
    `22.24.0`/npm engines, scripts, no Bun/Electron/VitePress/dependencies; tsconfig strict/noEmit/DOM, Vite
    host/port/strictPort/outDist, index/main/test markers; no Rune implementation/Electron references outside
    README/docs; `.devbase` config/gates (`profiles = ["core", "ci", "rust", "typescript"]`, no `spdx`, license-policy
    absent from `fast`/hooks and present in `pre-push`/`full`, no `core.secrets`/`core.vulnerabilities`,
    `ci.actionlint`/`ci.zizmor` mapped in `fast`/`pre-push`/`full`, every selected check mapped in `full`); mise pins
    parsed and matched to canonical including actionlint/zizmor with no Bun; Taskfile/nextest/deny boundary; isolated
    fixture render -> `devbase.py sync --project <dir> --devbase <root>`, manifest `schema_version = 3` with
    `base_source` full commit/`base_fingerprint` and selected components (`core.*`, `ci.*`, `rust.*`, `typescript.*`),
    managed CI workflows/setup action materialized while project-owned `.github/workflows/ci.yml` stays unchanged,
    repeated sync `No changes`, check/gates pass, dry-run unchanged snapshot, generated tasks/hooks only for selected
    components, `LICENSE` MIT with holder/year and no `spdx`, project-owned files unchanged; `AGENTS.md` contains core
    rules followed by Rust rules and no TypeScript/Tauri agent section or template `AGENTS.md`, composed via
    `.bootstrap.toml` metadata not materialized. `tests/test_toolchain.py` covers canonical/template
    `npm:@tauri-apps/cli` `2.13.1` consistency, binary mapping `tauri`, explicit backend, permissive metadata and absence
    of Bun/Electron/VitePress pins, with no network.
  - Serialization points: `templates/bootstrap/tauri-rust-gui/**`, `tests/test_bootstrap_tauri.py`, `core/tools.toml`,
    `mise.toml` and `tests/test_toolchain.py` are owned only by task `1.1`; shared pin files are sequenced after
    `stack-expansion` and coordinated with concurrent pin-touching active changes; `1.2`/`1.3` do not edit them;
    bootstrap renderer/common/base templates are dependency-owned and read-only.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_bootstrap_tauri tests.test_toolchain -v`; isolated fixture `dev:sync`, repeated
    `dev:sync`, `dev:check`, `gates --project .` and `--dry-run`; JSON/TOML/YAML parse checks on template files;
    `openspec validate --all`; no network in unit tests and no secrets.

- [x] 1.2 Document the Tauri 2 template in EN/RU guidance/reference with offline docs tests

  - Owned paths: `docs/en/reference/bootstrap.md`, `docs/ru/reference/bootstrap.md`,
    `docs/en/how-to/bootstrap-project.md`, `docs/ru/how-to/bootstrap-project.md`, `docs/en/reference/toolchain.md`,
    `docs/ru/reference/toolchain.md`, `tests/test_docs_examples.py`
  - Dependencies: `1.1` (implemented template/pins/gates/README) and bootstrap base-template docs pages (bootstrap
    reference/how-to exist and are owned by the separate bootstrap change before Tauri additions).
  - Contract: changes no code/interface; adds Tauri 2 template guidance/reference in both locales with language-switch
    links and matching runnable examples: Tauri 2 default Rust GUI, Rune future-only/no implementation, no Electron,
    minimal TypeScript + Vite frontend on Node LTS `22.24.0` + `npm`, Bun optional user-installed
    `NOASSERTION`/statically linked LGPL caveat and no pin/template dependency/fail-closed Bun lockfiles, exact
    exact `@tauri-apps/cli` `2.13.1` pin and Tauri 2-line crate constraints (`tauri` `2.13.1`/`tauri-build` `2.8.1`)
    with permissive licenses, Tauri build/dev/signing environment variables,
    capabilities deny-by-default, icon generation, gates/`full` and `core.license-policy` `pre-push`/`full` no-hook
    placement, Rust/TypeScript profile guidance and core+Rust agent inheritance; documents VitePress `1.6.4` docs-site,
    `ci-pack` and security as separate boundaries, not Tauri dependencies; updates toolchain reference with canonical
    `npm:@tauri-apps/cli` pin; no stale claims of Rune implementation, Electron, Bun default/pin/lockfile support, `spdx`
    field, `core.secrets`/`core.vulnerabilities`, license in `fast`/hooks or VitePress in Tauri template.
  - Acceptance tests: `tests/test_docs_examples.py` adds Tauri needles in EN/RU bootstrap reference/how-to and toolchain
    pages (base pages owned by bootstrap, Tauri additions owned here), verifies EN/RU fenced-block equality,
    language-switch/local links, Tauri 2/Rune future/Node-npm/Bun caveat/license/gate/signing/icon/agent needles, `ci`
    profile/pins/workflow materialization and quick-start initial sync needles, absence of stale default/Bun pin/Rune
    implementation/Electron/spdx/license-in-fast/greeting-command claims and no secrets/placeholders; markdownlint/
    mdformat on changed docs pass offline.
  - Serialization points: listed EN/RU docs pages and `tests/test_docs_examples.py` are owned only by task `1.2` within
    this change and are sequenced after the bootstrap base-template docs change; `1.1`/`1.3` do not edit them; baseline
    pages are excluded and owned by `1.3`.
  - Verification: `markdownlint-cli2` and `mdformat --check` on changed Markdown files;
    `python3 -m unittest tests.test_docs_examples -v`; `task dev:check`; `task fast`; `openspec validate --all`; local
    links/language-switch checks and no secrets; no network.

- [x] 1.3 Record Tauri template baseline evidence in both locales and run final verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2` (implementation, offline tests, docs and docs tests must be present)
  - Contract: changes no public interface; records equivalent EN/RU baseline evidence with language-switch links for the
    Tauri template, canonical `npm:@tauri-apps/cli` `2.13.1` pin and Tauri 2-line crate constraints, template
    render/sync/check/gates
    fixture, unchanged license policy/fail-closed Bun manifests, no Rune implementation/Electron/Bun pin and gates/full
    preservation.
  - Acceptance tests: both baseline pages record exact commands, exit codes and wall-clock durations for clean isolated
    toolchain install and binary starts of `npm:@tauri-apps/cli` `2.13.1` and existing selected pins, Tauri 2-line
    crate metadata verification for `tauri` `2.13.1`/`tauri-build` `2.8.1` (resolved versions when Cargo resolution/build
    runs; otherwise `cargo metadata --no-deps` plus the recorded limitation; failures never hidden),
    `python3 -m unittest tests.test_bootstrap_tauri tests.test_toolchain -v`, isolated fixture
    sync/check/gates/dry-run, `task dev:sync -- --dry-run`, `task dev:check`,
    `python3 .devbase/devbase.py gates --project .`, `task fast`, `task pre-push`, `task full`,
    `task dev:measure`, full unit suite, docs/lint/format/type checks and `openspec validate --all`; both locales
    agree, no secret material or hidden failure, unit fixtures remain
    offline and existing required gates stay in `full`. Records advisory `openspec-verify-change` (`opsx verify`) result
    with CRITICAL findings fixed and states that commit/archive requires explicit operator approval.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned only by task
    `1.3`; no other task in this change writes them.
  - Verification: all recorded commands pass; markdownlint/mdformat on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`; `ruff format --check`/
    `ruff check`/`ty check .`; `openspec validate --all`; advisory `openspec-verify-change` (`opsx verify`) result
    recorded before archive with CRITICAL findings fixed; no commit/archive without explicit operator approval.

## Closeout

- Required verification: `task fast`; `task pre-push`; `task full`; `openspec validate --all`.
- Advisory review: run `openspec-verify-change` (`opsx verify`) before archive, fix CRITICAL findings and record the
  result here; verify is advisory only and does not replace required verification or operator archive approval. If the
  skill is missing, enable it with `openspec config profile` and `openspec update`.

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
