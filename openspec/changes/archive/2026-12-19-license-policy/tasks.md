# Tasks

## Planning record

- Owned paths: `1.1` owns the standalone `packs/licenses/**` tree and `tests/test_pack_license.py`; `1.2` owns
  `scripts/devbase.py`, thin core license component/check descriptors, generated DevBase dogfooding files under
  `.devbase/**` and shared engine/template/toolchain tests; `1.3` owns bilingual documentation, `stacks/core/README.md`
  and `tests/test_docs_examples.py`; `1.4` owns both baseline pages.
- Dependencies: `1.1` has none; `1.2` depends on `1.1`; `1.3` depends on `1.1` and `1.2`; `1.4` depends on `1.1`,
  `1.2` and `1.3`. Archive/validation order: `devbase-foundation` archives first so foundation base specs exist under
  `openspec/specs/`; then this change's MODIFIED deltas validate and license-policy archives; then `base-source` and
  later optional packs validate separately. Do not archive from implementation tasks.
- Contract/interface changes: `1.1` adds `packs/licenses/license_policy.py` standalone stdlib CLI
  `licenses [--format text|json]`, canonical `packs/licenses/license-policy.toml`, `packs/licenses/LICENSE.tmpl`,
  pack README and independent tests. `1.2` adds generic `@@CONFIG:<dotted.path>@@` template placeholders, removes all
  license domain logic/schema validation from core, makes `core.license` artifact-only and `core.license-policy` a
  thin check descriptor with command `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in
  `pre-push`/`full` only, deletes `templates/hooks/core.license-policy.yml`, manages `LICENSE` and selected pack files
  under `.devbase/packs/licenses/`, and fingerprints pack files. `[license]` scope is `copyright_holder` and
  `copyright_year` via generic placeholders; fixed MIT with no `license.spdx` validation in core. `[license.policy]`
  is read by the pack from `.devbase/config.toml`.
- Acceptance tests: `1.1` -> `tests/test_pack_license.py`; `1.2` -> `tests/test_devbase_core.py`,
  `tests/test_templates_hooks.py`, `tests/test_toolchain.py` plus retired/repointed `tests/test_devbase_license.py`;
  `1.3` -> `tests/test_docs_examples.py`, docs lint/link checks; `1.4` -> recorded commands in both baselines.
- Serialization points: `scripts/devbase.py`, thin component descriptors, `stacks/core/checks.toml` and generated
  `.devbase/**` files are owned only by `1.2`; pack files only by `1.1`; bilingual docs and docs tests only by `1.3`;
  both baseline pages only by `1.4`. No task writes another task's paths.
- Parallelism: `1.1` can proceed independently; `1.2`, `1.3` and `1.4` are sequenced because they consume the pack and
  engine contract. Optional packs (Go/TypeScript/Python/Rust test tools, CI, security, VitePress docs-site, bootstrap,
  Tauri, `npx skills`) are separate follow-up changes after license-policy and base-source, not part of this change.
- Ceremony: full record (shared behavior change with pack boundary, component/check/gate/config changes, docs and
  baseline evidence).

## Tasks

- [x] 1.1 Create the standalone `packs/licenses/` pack and independent offline tests

  - Owned paths: `packs/licenses/license_policy.py`, `packs/licenses/license-policy.toml`,
    `packs/licenses/LICENSE.tmpl`, `packs/licenses/README.md`, `tests/test_pack_license.py`
  - Dependencies: none
  - Contract: standalone standard-library CLI `license_policy.py licenses --project DIR [--format text|json]` owns all
    license domain logic: narrowed SPDX `AND`/`OR`/`WITH`/parentheses evaluation over configured IDs, tiers
    `allow`/`deny-strong`/`deny-weak`/`unknown`, project `[license.policy]` allow/deny/exceptions read from
    `.devbase/config.toml` with project deny winning, project allow never overriding canonical deny tiers, and
    per-package exceptions matching exact/leaf/compound SPDX IDs or `UNKNOWN` unless project deny applies; Trivy
    `0.77.0` generic offline lockfile inventory (Node lockfiles, Go manifests `go.mod`/`go.sum`, other Trivy-supported
    lockfiles); specialized metadata adapters only Python `.venv` dist-info and Rust cargo metadata/registry cache;
    Go/other Trivy ecosystems missing metadata fail closed `UNKNOWN`; absent-manifest clean behavior, declared-deps
    empty inventory fail-closed, unsupported manifests fail-closed (`bun.lock`, `bun.lockb`, `package.json` without a
    supported JS lockfile and existing unsupported list), and explicit `uv sync`/`cargo fetch --locked` prerequisites
    for the specialized Python/Rust metadata adapters. No imports from `scripts/devbase.py`, no network, no new tool
    pins, no secrets. `LICENSE.tmpl` is fixed MIT with `@@CONFIG:license.copyright_holder@@` and
    `@@CONFIG:license.copyright_year@@`.
  - Acceptance tests: `tests/test_pack_license.py` covers SPDX expressions and malformed/unknown fail-closed,
    allow/deny-strong/deny-weak/unknown tiers, precedence/exception matching and validation, Trivy generic lockfile
    allow/deny/unknown fixtures with JSON parsing and scanner failure, Python `.venv` MIT/Apache pass, GPL deny,
    unknown metadata, missing environment/`uv sync`, Rust cargo metadata/registry-cache MIT/Apache pass, GPL deny,
    unknown metadata and missing cache/`cargo fetch --locked`, Bun/unsupported manifest text+JSON fail-closed, absent
    manifests clean, declared-deps empty inventory fail-closed, and no network/secrets.
  - Serialization points: `packs/licenses/**` and `tests/test_pack_license.py` only; independent of core files.
  - Verification: `ruff format --check`/`ruff check` on `packs/licenses/license_policy.py` and
    `tests/test_pack_license.py`; `python3 -m unittest tests.test_pack_license -v`; markdown lint/format on pack
    README; no network in fixtures and no secrets.

- [x] 1.2 Refactor core engine to generic rendering/components/gates and wire thin license descriptors

  - Owned paths: `scripts/devbase.py`, `stacks/core/components/core.license.toml`,
    `stacks/core/components/core.license-policy.toml`, `stacks/core/checks.toml`,
    `templates/hooks/core.license-policy.yml` (delete), `core/license-policy.toml` (delete),
    `stacks/core/files/LICENSE.tmpl` (delete), `.devbase/config.toml`, `.devbase/gates.toml`,
    `.devbase/manifest.json`, `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, `.devbase/devbase.py`,
    `.devbase/packs/licenses/**`, `tests/test_devbase_core.py`, `tests/test_devbase_license.py`,
    `tests/test_templates_hooks.py`, `tests/test_toolchain.py`
  - Dependencies: `1.1`
  - Contract: remove all license imports/keywords and domain logic from `scripts/devbase.py` (no SPDX, Trivy,
    `.venv`, cargo, Bun or `[license]` schema validation); add generic `@@CONFIG:<dotted.path>@@` placeholders; make
    `core.license` an artifact-only descriptor rendering pack `LICENSE.tmpl` to `LICENSE`; make `core.license-policy`
    a thin descriptor syncing pack files under `.devbase/packs/licenses/` and declaring check `core.license-policy`
    with command `python3 .devbase/packs/licenses/license_policy.py licenses --project .` in `pre-push`/`full` only,
    never `fast`; delete the hook snippet and old in-core license files; include selected pack files in
    `base_fingerprint`; `[license]` exposes only `copyright_holder`/`copyright_year` placeholders with fixed MIT and
    no `spdx` validation; `[license.policy]` is consumed only by the pack; preserve unmanaged `LICENSE` conflict and
    component exclusion behavior; update DevBase dogfooding gates/config so the license check is in `pre-push`/`full`,
    absent from `fast` and has no hook job; no new tool pins.
  - Acceptance tests: `tests/test_devbase_core.py` covers generic config placeholders, absence of license domain
    logic/imports in core, thin descriptor artifacts/paths, sync/check/fingerprint over `LICENSE` and pack files,
    `LICENSE` conflict/exclusion, gates requiring the license check in `pre-push`/`full` and rejecting missing
    mapping/full while allowing absence from `fast`, no hook snippet task/job and old files deleted, dogfooding gates
    updated; `tests/test_templates_hooks.py` and `tests/test_toolchain.py` updated; old
    `tests/test_devbase_license.py` is removed or reduced to a thin pack integration check so pack tests live in
    `test_pack_license.py`.
  - Serialization points: `scripts/devbase.py`, component/check descriptors and all `.devbase/**` generated files are
    owned only by this task; generated files are produced by `dev:sync` and deterministic.
  - Verification: `ruff format --check`/`ruff check` on changed Python/test files;
    `python3 -m unittest tests.test_devbase_core tests.test_templates_hooks tests.test_toolchain -v`;
    `python3 -m unittest tests.test_pack_license -v`;
    `task dev:sync -- --dry-run`; `task dev:check`; gates/check fixture; `task fast` has no license policy task;
    `task pre-push`/`full` invoke the license policy task; `openspec validate --all` after foundation archive.

- [x] 1.3 Update bilingual documentation, core stack README and docs tests

  - Owned paths: `stacks/core/README.md`, `docs/en/**` (excluding `docs/en/reference/baseline.md`), `docs/ru/**`
    (excluding `docs/ru/reference/baseline.md`), `tests/test_docs_examples.py`
  - Dependencies: `1.1`, `1.2`
  - Contract: document the standalone `packs/licenses/` boundary and synced `.devbase/packs/licenses/` files,
    standalone CLI and check command, fixed MIT `LICENSE` with `copyright_holder`/`copyright_year` generic placeholders
    and no core `spdx` validation, `[license.policy]` overrides/exceptions read by the pack, tiers
    `pre-push`/`full` only with no `fast`/no pre-commit hook, Trivy `0.77.0` generic offline lockfile inventory
    (Node/Go/other supported lockfiles), specialized Python `.venv` dist-info and Rust cargo metadata/registry-cache
    adapters, Go missing-metadata fail-closed `UNKNOWN`, explicit `uv sync`/`cargo fetch --locked` prerequisites,
    absent-manifest clean and empty-inventory fail-closed, policy precedence (project deny wins; project allow never
    overrides canonical deny; per-package exception matching exact/leaf/compound SPDX or `UNKNOWN` overrides canonical
    deny/unknown unless project deny), unsupported Bun fail-closed, and no new tool pins. Update English and Russian
    pages with matching runnable examples and language-switch links; remove all stale claims that the license check runs
    in `fast`, ships a hook or supports Bun.
  - Acceptance tests: `tests/test_docs_examples.py` verifies documented config/CLI examples offline, pack/component
    names, `pre-push`/`full` tiers, no-hook/no-fast/no-Bun-supported needles, EN/RU block equality and local links;
    docs lint/markdown formatting pass; no secrets.
  - Serialization points: `stacks/core/README.md`, localized non-baseline docs and `tests/test_docs_examples.py` only.
  - Verification: markdown lint and format checks on changed docs; `python3 -m unittest tests.test_docs_examples -v`;
    `task fast`; `task dev:check`; `openspec validate --all` after foundation archive.

- [x] 1.4 Update DevBase gates evidence and record baseline evidence in both locales

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2`, `1.3`
  - Contract: record exact commands, exit codes and durations for pack tests and real offline fixtures (Node
    package-lock MIT/GPL/unknown via Trivy, Go generic Trivy inventory/missing-metadata `UNKNOWN` fail-closed, Python
    `.venv` allow/GPL/unknown and `uv sync` prerequisite, Rust cargo metadata/cache allow/GPL and
    `cargo fetch --locked` prerequisite, unsupported `bun.lock`/`bun.lockb`/`package.json` fail-closed, absent
    manifests clean, declared-deps empty inventory fail-closed), sync/check/dry-run, gates,
    `task fast` (no license policy task or hook), `task pre-push` and `task full` (license task runs), unit suite, docs
    checks and `openspec validate --all`; record unchanged tool pins (Trivy `0.77.0`, `Apache-2.0`,
    `aqua:aquasecurity/trivy`) and no secrets/network in fixtures; EN/RU equivalent with language-switch links.
  - Acceptance tests: all recorded commands pass; both locales record equivalent outcomes and contain no stale
    fast/hook/Bun-supported claims; baseline docs lint/format pass.
  - Serialization points: both baseline pages only; no other task writes them.
  - Verification: recorded commands pass; markdown lint/format on both baselines; baseline test needles;
    `task fast`; `task pre-push`; `task full`; `task dev:measure`; `openspec validate --all` after foundation
    archive; no secret material or network use in fixtures.

## Archive order note

Do not archive changes from implementation tasks. `devbase-foundation` MUST archive first so the base capabilities
`profiles`, `sync`, `gates` and `governance` exist under `openspec/specs/`; then this change's MODIFIED deltas can
validate and `license-policy` archives; then `base-source` is implemented, validated and archived. Follow-up optional
packs (Go/TypeScript/Python/Rust test tools, CI, security, VitePress docs-site, bootstrap, Tauri, `npx skills`) happen
after license-policy and base-source as separate changes, not in core.
