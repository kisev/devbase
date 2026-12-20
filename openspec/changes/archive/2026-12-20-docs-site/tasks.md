# Tasks

## Planning record

- Owned paths: `1.1` owns `templates/bootstrap/docs-site/**` (`.gitignore`, `README.md.tmpl`, `package.json.tmpl`,
  `package-lock.json.tmpl`, `mise.toml.tmpl`, `taskfile.yml.tmpl`, `.devbase/config.toml.tmpl`,
  `.devbase/gates.toml.tmpl`, `.github/workflows/docs.yml.tmpl`, `docs/index.md.tmpl`,
  `docs/.vitepress/config.ts.tmpl`, `docs/en/**`, `docs/ru/**`, `scripts/generate-llms.mjs.tmpl`),
  `templates/agents/docs-site.md`, and `tests/test_bootstrap_docs_site.py`; `1.2` owns additive docs-site pages and
  sections `docs/en/how-to/bootstrap-docs-site.md`, `docs/ru/how-to/bootstrap-docs-site.md`,
  `docs/en/reference/docs-site.md`, `docs/ru/reference/docs-site.md`, additive index/test integration in
  `docs/en/README.md`, `docs/ru/README.md`, `tests/test_docs_examples.py` (base bootstrap docs pages/tests are owned by
  the separate bootstrap change and docs-site adds its own sections/assertions after they land); `1.3` owns
  `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md`. No task writes paths owned by another task.
- Dependencies: `1.1` has no internal dependencies but has external prerequisites that must land before completion:
  the separate bootstrap implementation (`scripts/bootstrap.py`, `templates/bootstrap/_common/**`,
  `templates/agents/core.md`) and `ci-pack` (`ci` profile, `ci.github` and managed
  `stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl`, plus setup action contract); `1.2` depends on `1.1`
  (documents the shipped template/agent/runtime/Pages/llms contracts) and on the same external bootstrap/`ci-pack`
  contracts; `1.3` depends on `1.1` and `1.2` (records executed evidence after implementation/docs/tests complete).
  The dependency graph is acyclic. `stack-expansion` is not strictly required; the template uses the existing `docs`
  profile.
- Contract/interface changes: `1.1` adds the docs-site bootstrap template tree and composed `templates/agents/docs-site.md`
  placeholders, project-owned config/gates/taskfile/mise skeleton, project-owned Pages caller, optional deterministic
  `generate-llms.mjs` output contract and offline contract tests; `1.2` adds EN/RU docs-site how-to/reference pages,
  index links and docs-test expectations without changing source contracts; `1.3` records evidence only. No DevBase
  profile, catalog, check, hook, pin, manifest schema, license policy or existing spec contract is changed; no
  declarative profile manifests or core license logic; VitePress/Bun pins are not added to core tools.
- Acceptance tests: `1.1` -> `tests/test_bootstrap_docs_site.py` (offline standard-library unittest: bootstrap render,
  VitePress `1.6.4`/Node `22.24.0`/npm/no Bun or rejected frameworks, EN/RU Diátaxis counterparts/language links/nav,
  placeholders/secrets scans, Pages caller/guidance references, deterministic offline `llms` fixture output, skeleton
  config/gates/taskfile, rendered fixture sync/check/gates after prerequisites); `1.2` ->
  `tests/test_docs_examples.py` plus markdown/format checks on EN/RU docs-site pages and indexes; `1.3` -> recorded
  commands in both baselines plus full verification `task fast`, `task pre-push`, `task full`, `task dev:measure`,
  `python3 -m unittest discover -s tests -p 'test_*.py' -v`, `openspec validate --all`.
- Serialization points: `templates/bootstrap/docs-site/**` and `templates/agents/docs-site.md` are owned only by `1.1`;
  `tests/test_bootstrap_docs_site.py` is owned only by `1.1`; new EN/RU docs-site pages, `docs/en/README.md`,
  `docs/ru/README.md` and `tests/test_docs_examples.py` are owned only by `1.2`; both baseline pages are owned only by
  `1.3`. Shared docs indices/tests/baselines must be serialized against concurrent changes (`bootstrap`,
  `ci-pack`, `stack-expansion`, `security-pack`): only one writer at a time, rebase and re-run docs/tests/`task full`.
  Template/agent/test paths stay disjoint from `stacks/ci/**`, `packs/licenses/**`, bootstrap renderer/common skeleton,
  `scripts/devbase.py`, `core/tools.toml` and DevBase `mise.toml`.
- Parallelism: `1.1` starts first after its external bootstrap/`ci-pack` prerequisites are available; `1.2` waits for
  `1.1`; `1.3` is last after `1.2`. No two tasks have overlapping write sets within this change; if sibling changes
  land concurrently, shared docs indexes/baselines serialize through their listed owners.
- Ceremony: full record (shared behavior change: new bootstrap template/agent contract, project config/gates skeleton,
  Pages integration boundary, optional generator contract, docs and baseline evidence).
- Closeout: `task fast`, `task pre-push`, `task full` and `openspec validate --all` are required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded;
  verify is not a required task gate or CI step and does not authorize commit or archive without explicit operator
  approval. Enable the skill with `openspec config profile` and `openspec update` if missing. No commit or archive is
  performed by this planning step.

## Tasks

- [x] 1.1 Create the VitePress docs-site bootstrap template, composed agent rules and offline contract tests

  - Owned paths: `templates/bootstrap/docs-site/.gitignore`, `templates/bootstrap/docs-site/README.md.tmpl`,
    `templates/bootstrap/docs-site/package.json.tmpl`, `templates/bootstrap/docs-site/package-lock.json.tmpl`,
    `templates/bootstrap/docs-site/mise.toml.tmpl`, `templates/bootstrap/docs-site/taskfile.yml.tmpl`,
    `templates/bootstrap/docs-site/.devbase/config.toml.tmpl`,
    `templates/bootstrap/docs-site/.devbase/gates.toml.tmpl`,
    `templates/bootstrap/docs-site/.github/workflows/docs.yml.tmpl`,
    `templates/bootstrap/docs-site/docs/index.md.tmpl`,
    `templates/bootstrap/docs-site/docs/.vitepress/config.ts.tmpl`,
    `templates/bootstrap/docs-site/docs/en/**`, `templates/bootstrap/docs-site/docs/ru/**`,
    `templates/bootstrap/docs-site/scripts/generate-llms.mjs.tmpl`, `templates/agents/docs-site.md`,
    `tests/test_bootstrap_docs_site.py`
  - Dependencies: none within this change; external prerequisites: bootstrap implementation (`scripts/bootstrap.py`,
    `templates/bootstrap/_common/**`, `templates/agents/core.md`) and `ci-pack` (`ci` profile/`ci.github` workflow
    contract); `stack-expansion` not required.
  - Contract: adds the `docs-site` bootstrap template tree rendered by the bootstrap renderer with the common skeleton,
    using only `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and `@@DEVBASE_SOURCE@@` and never
    defining `AGENTS.md`; pins VitePress `1.6.4` exactly in `package.json`/`package-lock.json` (lockfileVersion 3) and
    template `mise.toml` with Node LTS `22.24.0` and npm, no Bun pin/default/lockfile and no Fumadocs/Docusaurus/Electron;
    adds static VitePress config with `en`/`ru` locales, localized nav/sidebar/outline/footer, local search,
    `VITEPRESS_BASE` -> `DOCS_BASE` -> `/devbase/` base precedence and no `ignoreDeadLinks`, with double-quoted
    TypeScript footer copyright strings in all three locations so apostrophes in holders remain valid; adds `docs/index.md`
    chooser plus EN/RU Diátaxis (`tutorials`, `how-to`, `reference`, `explanation`) pages with counterparts and
    relative language-switch links and the `README.md`/`index.md` migration note; adds project-owned
    `.devbase/config.toml` (`profiles = ["core", "docs", "ci"]`, license holder/year without `spdx`, policy/overrides),
    `.devbase/gates.toml` (all selected core/docs/ci checks mapped under `[profile_checks]` to `full`, license-policy
    only `pre-push`/`full`, static-build `test` outside `fast`, no `core.secrets`/`core.vulnerabilities`), `taskfile.yml`
    (local flattened include; `hooks`, `test` = `npm run docs:build`, `devbase-check`, `lefthook-validate`, `fast`,
    `pre-push`, `full`), `mise.toml` (selected tools + `"npm:vitepress" = "1.6.4"`, no bun), `README.md` (fresh-render
    quick start with required initial explicit local source sync before `task dev:sync` and `task fast` as DevBase
    drift check) and `.gitignore`; adds project-owned `.github/workflows/docs.yml` caller (push `main`,
    `workflow_dispatch`, least-privilege job permissions, local `uses: ./.github/workflows/devbase-docs-site.yml` with
    zizmor ignore comment within the 120-character YAML line limit, no direct third-party/tag-pinned action) plus
    README/docs Pages setup, permission split and immutable SHA-pin guidance for third-party actions in managed
    workflows (local `./` references remain local paths) referencing `ci`/`ci.github` ownership without copying the
    managed workflow, and development-server advisory categories without hard-coded `npm audit` counts; adds optional
    deterministic offline `scripts/generate-llms.mjs` (`npm run docs:llms`, Node built-ins only, no network, writes
    `llms.txt`/`llms-full.txt` in `docs/.vitepress/dist`, non-blocking) and `templates/agents/docs-site.md` composed
    after core rules with softened advisory categories and third-party/local `./` pinning wording; adds offline
    standard-library `tests/test_bootstrap_docs_site.py` covering render determinism/placeholders/secrets, 120-char
    non-JSON template line limit, pins/no-Bun/rejected frameworks, EN/RU pages/counterparts/nav, config/base and
    `O'Reilly` apostrophe copyright rendering, Pages caller/guidance and softened wording, README fresh-render quick
    start with source CLI sync + check/gates offline flow, optional llms fixture output, skeleton config/gates/taskfile
    and rendered sync/check/gates; no real npm install in unit tests.
  - Acceptance tests: `tests/test_bootstrap_docs_site.py` renders `docs-site` through the bootstrap renderer CLI
    (`scripts/bootstrap.py render` with `--project`, `--holder`, `--year`, `--devbase-source` and `--output`) in a
    network-blocked environment and asserts template/agent existence, no template `AGENTS.md`, deterministic same-input
    snapshots, no `.tmpl`/`@@...@@`/secret material, non-JSON template lines \<=120 chars, VitePress `1.6.4` in
    package/lock/mise with Node `22.24.0`/npm and no Bun/Fumadocs/Docusaurus/Electron, docs chooser plus four Diátaxis
    sections and counterpart relative language links in EN/RU, VitePress locale/nav/sidebar/search/base config without
    `ignoreDeadLinks` and with double-quoted copyright strings (validated with an `O'Reilly` holder), project caller
    reference/permissions/no direct actions and README/docs managed-workflow/SHA-pin guidance (third-party actions in
    managed workflows, local `./` references, advisory categories without exact `npm audit` counts), README fresh-render
    quick-start command order and offline source CLI sync + check/gates flow, `generate-llms.mjs` deterministic
    offline output/hash/env-precedence under `node` using fixture content without npm install, config/gates/taskfile
    skeleton current-foundation checks with no `spdx`/`core.secrets`/`core.vulnerabilities` and full gate completeness,
    and rendered fixture `dev:sync`/`dev:check`/`gates` after prerequisites; no network, npm install, Pages deployment or
    secrets.
  - Serialization points: `templates/bootstrap/docs-site/**`, `templates/agents/docs-site.md` and
    `tests/test_bootstrap_docs_site.py` are owned only by task `1.1`; no other task writes them; template/agent/test
    paths are disjoint from `stacks/ci/**`, `packs/licenses/**`, bootstrap renderer/common skeleton, `scripts/devbase.py`,
    `core/tools.toml`, DevBase `mise.toml`, docs pages/indexes and baselines.
  - Verification: `python3 -m unittest tests.test_bootstrap_docs_site -v` (offline, network blocked); template
    markdown/YAML/TOML/JSON syntax and lint/format checks on changed template/test files; optional rendered fixture
    `python3 .devbase/devbase.py sync|check|gates` after bootstrap/`ci-pack` land; `openspec validate --all`; no
    network in unit tests and no secrets.

- [x] 1.2 Document the docs-site template, runtime, Pages integration and optional llms helper in both locales

  - Owned paths: `docs/en/how-to/bootstrap-docs-site.md`, `docs/ru/how-to/bootstrap-docs-site.md`,
    `docs/en/reference/docs-site.md`, `docs/ru/reference/docs-site.md`, `docs/en/README.md`, `docs/ru/README.md`,
    `tests/test_docs_examples.py`
  - Dependencies: `1.1` (the template tree, agent rules and contract tests must exist) and the external bootstrap and
    `ci-pack` contracts (documented commands and workflow ownership must match the shipped contracts).
  - Contract: adds EN/RU how-to and reference pages with language-switch links and matching runnable examples as
    additive docs-site sections on the bootstrap-owned base docs pages, documenting
    `scripts/bootstrap.py render docs-site`, `npm ci`, initial explicit local source sync plus
    `task dev:sync`/`task dev:check`/`task fast` (drift check), VitePress `1.6.4` on Node LTS `22.24.0`/npm with
    `package-lock.json` and no Bun default
    (`NOASSERTION`/statically linked LGPL components caveat), EN/RU Diátaxis layout/language links/index migration,
    VitePress config/locales/nav/sidebar/local search/base path precedence (`VITEPRESS_BASE`, `DOCS_BASE`, `/devbase/`),
    static output `docs/.vitepress/dist`, GitHub Pages setup via project-owned `.github/workflows/docs.yml` calling
    managed `.github/workflows/devbase-docs-site.yml` from `ci`/`ci.github`, least-privilege build/deploy permissions
    and immutable SHA-pin guidance for third-party actions in managed workflows (local `./` references remain local),
    softened development-server advisory categories without exact `npm audit` counts, offline builds/hooks, optional
    non-blocking `npm run docs:llms` output and `core.license-policy` boundary; updates EN/RU documentation indexes with
    links; updates `tests/test_docs_examples.py` for localized pages, language links, EN/RU fenced-block equivalence,
    required needles and rejection of stale `spdx`, `core.secrets`/`core.vulnerabilities`, Bun-default,
    Fumadocs/Docusaurus and stale wording claims.
  - Acceptance tests: `tests/test_docs_examples.py` includes the new localized how-to/reference pages in
    `LOCALIZED_PAGES`, verifies counterpart language links and local links, matching EN/RU fenced blocks, required
    docs-site/runtime/Pages/llms/license/offline needles and absence of stale WIP claims; markdown lint/format and
    YAML/TOML checks pass on changed docs; docs pages stay offline testable with no secrets.
  - Serialization points: new EN/RU docs-site pages and additive sections/index entries in `docs/en/README.md`,
    `docs/ru/README.md` and `tests/test_docs_examples.py` are owned only by task `1.2` within this change and are
    added on top of the bootstrap-owned base docs pages/tests after they land; serialize docs index edits against
    concurrent changes and do not touch baseline pages, template files or `scripts/devbase.py`.
  - Verification: markdown lint/format on changed docs; `python3 -m unittest tests.test_docs_examples -v`;
    `python3 -m unittest tests.test_bootstrap_docs_site tests.test_docs_examples -v`; `task fast`;
    `openspec validate --all`; no network and no secrets.

- [x] 1.3 Record docs-site baseline evidence in both locales and run final full verification

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.1`, `1.2` (and external bootstrap/`ci-pack` implementation complete enough for rendered fixture
    sync/check/gates and clean baseline installation/build evidence)
  - Contract: no public interface change; records executed docs-site evidence with equivalent EN/RU content and
    language-switch links, including exact commands, exit codes and durations for bootstrap render of the docs-site
    template, Node/npm/VitePress `1.6.4` clean install/binary checks, isolated rendered fixture `npm ci` and static
    `npm run docs:build` output (`docs/.vitepress/dist`), deterministic `npm run docs:llms` output, offline
    `tests.test_bootstrap_docs_site` and `tests.test_docs_examples`, rendered fixture `dev:sync`/`dev:check`/`gates`,
    docs lint/format, `task fast`, `task pre-push`, `task full`, `task dev:measure`, full unit suite and
    `openspec validate --all`; no failed command is hidden and no secrets appear.
  - Acceptance tests: both baseline pages record exact commands, exit codes and durations for clean toolchain/dependency
    install and binary/version starts, template render, contract tests, `llms` output, rendered fixture sync/check/gates,
    docs checks and all required gates; both locales agree with language-switch links; no failed command hidden and no
    secrets; advisory `openspec-verify-change` (`opsx verify`) result recorded with CRITICAL findings fixed; no commit
    or archive without explicit operator approval.
  - Serialization points: `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` are owned only by task
    `1.3`; serialize baseline edits against concurrent changes and do not touch template, agent, docs-site pages or tests.
  - Verification: all recorded commands pass; markdown lint/format on both baselines; `task fast`; `task pre-push`;
    `task full`; `task dev:measure`; `python3 -m unittest discover -s tests -p 'test_*.py' -v`;
    `openspec validate --all`; advisory `opsx verify` closeout recorded; no commit or archive without explicit operator
    approval.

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
