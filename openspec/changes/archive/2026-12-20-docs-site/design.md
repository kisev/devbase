# Design

## Context

DevBase composes projects from additive profiles over first-class components using the centralized Python catalog in
`scripts/devbase.py` (`PROFILES`, `COMPONENTS`, `COMPONENT_TOOLS`, `CATALOG`). `core` always applies; `docs` is an
existing optional profile over `docs.ryl`, `docs.tombi`, `docs.markdownlint` and `docs.mdformat`; `ci-pack` adds the
optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github`, including the managed reusable workflow
`.github/workflows/devbase-docs-site.yml` and composite setup action. A separate `bootstrap` change owns
`scripts/bootstrap.py`, the common skeleton under `templates/bootstrap/_common/` and `templates/agents/core.md`.
License policy lives in the standalone `packs/licenses/` pack and the thin `core.license-policy` component mapped only
to `pre-push`/`full`; core renders generic `@@CONFIG:<path>@@` values and `[license]` has no required `spdx` field.

The old stack-expansion WIP mixed a VitePress template with declarative `profile.toml`/component fragments, stale
`core.secrets`/`core.vulnerabilities` gates, an outdated `[license] spdx` field, a `core/license-policy.toml` port and
extra helpers such as `scripts/audit-licenses.mjs`. This change adapts only the docs-site template scope to the current
foundation and the separate bootstrap and `ci-pack` contracts.

## Decisions

### D1. Docs-site is a bootstrap template pack, not a new profile

The capability `docs-site` owns `templates/bootstrap/docs-site/**`, `templates/agents/docs-site.md`,
`tests/test_bootstrap_docs_site.py`, the EN/RU docs-site pages and docs tests, and both baseline pages. It does not add
a DevBase profile, component, catalog entry, check, hook or tool pin; no `profiles` delta spec is needed. The rendered
project's `.devbase/config.toml` is project-owned configuration that selects existing `core`, `docs` and (once
`ci-pack` lands) `ci` profiles. The template tree overrides project-owned common skeleton files where needed
(`.devbase/config.toml`, `.devbase/gates.toml`, `mise.toml`, `taskfile.yml`, `README.md`) and adds site files; it MUST
NOT contain `AGENTS.md`, which the bootstrap renderer composes deterministically from `templates/agents/core.md` plus
`templates/agents/docs-site.md`.

Dependencies are explicit: template tests render through the bootstrap renderer/common skeleton and therefore require
the bootstrap implementation; rendered fixture sync/check/gates and Pages workflow expectations require the `ci-pack`
`ci` profile and `devbase-docs-site.yml` contract. `stack-expansion` is not a hard dependency; the docs-site template may
use the existing `docs` profile. Until the external prerequisites land, later implementation tasks remain blocked on
those contracts rather than duplicating renderer or CI logic.

**Rejected alternative: adding a `docs-site` profile or VitePress tool to DevBase core.** A docs site is a project
template and dependency pin, not a shared DevBase checker/profile; adding it to core would expand core tools, mix
project site dependencies into every project and split ownership with `ci-pack`. No core pin or catalog entry is added.

### D2. VitePress 1.6.4 on Node LTS 22.24.0 with npm; no Bun pin/default

The template pins:

- Node LTS `22.24.0` and `npm` in project-owned `mise.toml`;
- `"npm:vitepress" = "1.6.4"` in project-owned `mise.toml` as a project toolchain mirror;
- `"vitepress": "1.6.4"` exactly in `package.json` `devDependencies`;
- matching `package-lock.json` (`lockfileVersion = 3`) resolved from the npm registry, with permissive dependency
  metadata validated by `core.license-policy` in `pre-push`/`full` (no hand-maintained package counts in tests/docs
  beyond lockfile agreement).

No `bun` key, `bun.lock`, `bun.lockb`, Bun-only script or Bun dependency appears in the template or project
skeleton. Bun is described only as optional/user-installed with the license caveat: its metadata is `NOASSERTION` and
its distribution includes statically linked LGPL components, which fails the permissive-only pinned-tool rule. License
policy remains unchanged and `bun.lock`/`bun.lockb` stay unsupported fail-closed. No VitePress pin is added to DevBase
`core/tools.toml` or DevBase `mise.toml`. No Electron, Fumadocs or Docusaurus dependency, config or template is
shipped; VitePress is the chosen static Markdown framework, while Fumadocs and Docusaurus are rejected alternatives for
extra API surface/runtime or heavier dependency footprint without a concrete requirement.

**Rejected alternative: Bun as default or pinned tool.** Already rejected by the foundation/permissive policy; pinning
it would require a non-permissive exception and Bun lockfile inventory, and Node/npm already matches the existing
`node = "22.24.0"` pin and `package-lock.json` license inventory path.

### D3. Static VitePress configuration and bilingual Diátaxis trees

`docs/.vitepress/config.ts` uses `defineConfig` from `vitepress` with:

- `normalizeBase` reading `process.env.VITEPRESS_BASE || process.env.DOCS_BASE` and defaulting to `/devbase/`, ensuring
  a leading and trailing slash;
- `title`/`description` derived from the rendered project name, footer copyright from holder/year placeholders using
  double-quoted TypeScript string literals in all three footer locations so apostrophes in the holder render safely;
- `locales.en` (`label: 'English'`, `lang: 'en-US'`, `link: '/en/'`) and `locales.ru` (`label: 'Русский'`,
  `lang: 'ru-RU'`, `link: '/ru/'`);
- localized nav and sidebar sections for `tutorials`, `how-to`, `reference` and `explanation`, plus localized
  `outline`/`docFooter` labels;
- local search (`provider: 'local'`) with English/Russian translations, no remote search service;
- no `ignoreDeadLinks` bypass.

Content layout:

- `docs/index.md` is the language chooser linking `en/index.md` and `ru/index.md` and noting the `README.md`/`index.md`
  migration.
- `docs/en/index.md` and `docs/ru/index.md` are locale home pages linking all four Diátaxis sections.
- Each locale has one page per section: `tutorials/getting-started.md`, `how-to/publish-docs.md`,
  `reference/site-config.md`, `explanation/architecture.md`, with matching relative links and a header language-switch
  line (`**Language:** English | [Русский](...)` / `**Язык:** [English](...) | Русский`).
- Pages document Node/npm/VitePress pins, no Bun/Fumadocs/Docusaurus/Electron, commands (`docs:dev`, `docs:build`,
  `docs:preview`, `docs:llms`), static output, base path precedence, Pages deployment through the project-owned caller,
  the `ci`/`ci.github` managed workflow boundary, offline boundaries, optional `llms` output and license/dev-server
  advisories. `README.md` remains ordinary project documentation; the template uses `index.md` for locale routes and
  explains that VitePress does not rewrite `README.md` index links automatically.

The template uses only the four supported placeholders `@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`,
`@@COPYRIGHT_YEAR@@` and `@@DEVBASE_SOURCE@@`; no `@@CONFIG:` or stale `spdx` snippets appear.

### D4. Project-owned skeleton valid now and after `ci-pack` lands

Rendered project files remain project-owned; `dev:sync` materializes only managed DevBase files. The docs-site skeleton:

- `.devbase/config.toml`: `profiles = ["core", "docs", "ci"]`, empty `components`/`exclude_components`,
  `source = "@@DEVBASE_SOURCE@@"`, `extensions = []`; `[license] copyright_holder/copyright_year` from placeholders
  without `spdx`; `[license.policy] allow = []`, `deny = []`; `[overrides] exclude = []`, `excluded_tools = []`;
  per-tool path arrays for `markdownlint`, `mdformat`, `ryl`, `tombi`.
- `.devbase/gates.toml`: `required` lists project `test`, `devbase-check`, `lefthook-validate`, and every selected check;
  `fast` contains `devbase-check`, `lefthook-validate`, docs checks and `ci.actionlint`/`ci.zizmor` tasks; `pre-push`
  and `full` add `test` and `dev:check-core-license-policy`; `full` contains every selected check plus `test`.
  `[profile_checks]` maps `core.sync-check` -> `devbase-check`, `core.lefthook-validate` -> `lefthook-validate`,
  `core.license-policy` -> `dev:check-core-license-policy`, all six docs checks (`docs.ryl-check`, `docs.ryl-format`,
  `docs.tombi-lint`, `docs.tombi-format`, `docs.markdownlint`, `docs.mdformat`) and `ci.actionlint`/`ci.zizmor` to their
  generated tasks. No `core.secrets`, `core.vulnerabilities`, security tasks or `spdx` field are included.
- `taskfile.yml`: local `includes.devbase` with `flatten: true`; tasks `hooks` (`lefthook install`), `test`
  (`npm run docs:build`), `devbase-check` (`task dev:check`), `lefthook-validate` (`lefthook validate`), `fast`,
  `pre-push` and `full` matching the gates skeleton. No remote includes or URLs. `full` is the complete merge gate;
  `docs:llms` is not a gate. Template `README.md.tmpl` documents the fresh-render quick start with the required initial
  explicit local source sync command before `task dev:sync` (matching the bootstrap how-to pattern) and describes
  `task fast` as running the DevBase drift check (`task dev:check`), not as running sync.
- `mise.toml`: selected project tool pins (task, lefthook, python, node `22.24.0`, gitleaks, trivy, ryl, tombi,
  markdownlint-cli2, mdformat, actionlint, zizmor, `"npm:vitepress" = "1.6.4"`), no `bun`.

**Rejected alternative: copying old WIP skeleton files.** The WIP gates referenced removed `core.secrets`/
`core.vulnerabilities`, placed `core.license-policy` in `fast` and required `[license] spdx`; those are stale and fail
current gate/config contracts. The skeleton is reconciled with the current foundation and `ci-pack` mappings instead.

### D5. GitHub Pages caller and managed-workflow boundary

`ci-pack` owns the reusable `workflow_call` template `.github/workflows/devbase-docs-site.yml`, the composite setup
action and all their third-party action SHA pins. The docs-site template ships only the project-owned caller
`.github/workflows/docs.yml`:

- triggers on `push` to `main` and `workflow_dispatch`; top-level `contents: read`; non-cancelling concurrency;
- job `docs-site` invokes `uses: ./.github/workflows/devbase-docs-site.yml` with the
  `# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support` comment for the local `./` reference; the line
  stays within the project 120-character YAML line limit (single space before the comment);
- job permissions `contents: read`, `pages: write`, `id-token: write`;
- no direct third-party `uses:` reference and no tag-only pin.

README and rendered docs document GitHub Pages setup (Pages source = GitHub Actions), the managed workflow's build
permission (`contents: read`, `pages: read`) and deploy permission (`pages: write`, `id-token: write` in
`github-pages`) split, immutable full commit SHA pinning for third-party actions in managed workflows (local `./`
workflow/action references remain local path references), SHA-pinning consumers of DevBase workflows/actions,
`VITEPRESS_BASE` from `actions/configure-pages`, `npm ci`/`npm run docs:build`, upload of `docs/.vitepress/dist` and
`page_url`. Development-server advisory wording cites `npm audit` advisory categories without hard-coded exact counts
unless verified by baselines. The template MUST NOT duplicate the managed workflow or hard-code its action pin
table (which would drift from `ci-pack`); tests verify the caller/guidance and that sync never manages or overwrites
the project-owned caller.

**Rejected alternative: copying `devbase-docs-site.yml` into the template or adding a push trigger there.** That would
split ownership with `ci-pack`, create drift in permissions/SHA pins and mix managed workflow updates with project
requires review. The caller stays project-owned; the managed workflow stays `ci.github`.

### D6. Optional offline `llms` generator

`scripts/generate-llms.mjs` is standard Node ESM using only `node:fs`, `node:path` and `node:url`. It:

- is invoked via `npm run docs:llms` only when a project opts in; it is not called by `fast`, `pre-push`, `full` or
  CI build/deploy and does not replace any required check;
- walks `docs/en` and `docs/ru` sorted deterministically, skips dot entries, derives titles from H1 (fallback filename),
  skips language-switch lines/headings/code fences for descriptions, computes routes (`/en/`, `/en/<path>.html`),
  joins `DOCS_ORIGIN` (default `https://example.invalid`) with normalized base;
- resolves base as `VITEPRESS_BASE` then `DOCS_BASE` default `/devbase/`, matching `config.ts`;
- writes deterministic `docs/.vitepress/dist/llms.txt` (project heading, locale headings `English`/`Русский`, sorted
  page list with URL and description) and `llms-full.txt` (source/url HTML comments and trimmed Markdown per page);
- performs no network request, requires no third-party dependency/npm install beyond Node and contains no secrets or
  unresolved placeholders.

Tests run the script with rendered fixture content and unreachable proxies, asserting deterministic hashes, locale
headings, URLs/source comments, origin/base precedence and no placeholder/secrets. The old WIP `scripts/audit-licenses.mjs`
and `docs:licenses` helper are not shipped: `core.license-policy` remains the authoritative dependency license gate and
no duplicate helper is needed.

**Rejected alternative: making `llms` generation a required gate or running `npm install` in unit tests.** Networked or
dependency-installing tests are slow/non-deterministic and violate offline testing; making it a gate would weaken
project freedom without a shared requirement. Clean `npm ci` + build evidence belongs in the baseline record, not unit
tests.

### D7. Agent rules, bilingual docs and offline tests

`templates/agents/docs-site.md` is composed after `templates/agents/core.md` into rendered `AGENTS.md`. It states the
runtime pins and no-Bun caveat, Diátaxis/language-switch/index migration rules, VitePress config/base/search/offline
build and dev-server advisory categories reported by `npm audit` without hard-coded exact counts, optional `llms`,
Pages caller/managed workflow permissions, third-party action SHA pinning with local `./` path references preserved,
`full` gates and no secrets. It uses `@@PROJECT_NAME@@` and must not contain stale `spdx`, `core.secrets`/
`core.vulnerabilities` or Bun-default claims.

New DevBase docs pages: `docs/en/how-to/bootstrap-docs-site.md` and `docs/ru/how-to/bootstrap-docs-site.md` (task flow:
render template, install/sync, edit bilingual pages, configure Pages, verify) and `docs/en/reference/docs-site.md` and
`docs/ru/reference/docs-site.md` (exact template layout, pins, config, scripts, Pages contract, llms output contract,
license/offline caveats and rejected alternatives), plus links in `docs/en/README.md` and `docs/ru/README.md`.
`tests/test_docs_examples.py` adds localized page entries, language-switch/link checks, EN/RU fenced-block equivalence,
required needles (VitePress `1.6.4`, Node LTS `22.24.0`, `npm`, `package-lock.json`, `docs:llms`, `VITEPRESS_BASE`,
`DOCS_BASE`, `devbase-docs-site.yml`, `docs.yml`, `pages: write`, `id-token: write`, `NOASSERTION`, `LGPL`, static
build) and rejects stale/out-of-scope claims (`spdx` requirement, `core.secrets`/`core.vulnerabilities`, Bun default,
Fumadocs/Docusaurus as shipped defaults).

`tests/test_bootstrap_docs_site.py` is standard-library `unittest` only and runs offline (unreachable proxies,
`GIT_TERMINAL_PROMPT=0`, no network). It invokes `scripts/bootstrap.py render docs-site ...` via subprocess, verifies
template/agent files and deterministic snapshots, non-JSON template lines within 120 characters, VitePress/Node pins
and no Bun/rejected frameworks, every EN/RU page and counterpart/language link, config locales/nav/sidebar/search/base,
double-quoted copyright rendering with an `O'Reilly` holder in all three locations, Pages caller/README guidance and
softened advisory wording (no exact `npm audit` counts), README fresh-render quick-start command order plus an offline
test that renders, runs the documented source CLI sync command, materializes managed docs/CI files and passes
check/gates, optional `llms` script output using fixture content without network, skeleton config/gates/taskfile, and
rendered fixture `dev:sync`/`dev:check`/`gates` after bootstrap and `ci-pack` prerequisites land. It never runs
`npm install`/`npm ci`, deploys Pages or uses secrets; the `llms` subtest runs local `node` from the pinned toolchain
with no dependencies.

### D8. Serialization, baseline evidence and closeout

Owned paths are disjoint per task: `1.1` owns the template tree, docs-site agent file and `tests/test_bootstrap_docs_site.py`;
`1.2` owns the new EN/RU docs-site pages, EN/RU docs indexes and `tests/test_docs_examples.py`; `1.3` owns both baseline
pages. Shared docs/tests/baselines are single-owner and sequenced; template paths stay disjoint from `stacks/ci/**`
(`ci-pack`), `packs/licenses/**`, bootstrap renderer/common skeleton and other stack templates. If concurrent changes
touch docs indexes or baselines, rebase/serialize through the owning task and re-run docs/tests and `task full`.

Both baselines record exact commands, exit codes and wall-clock durations for: bootstrap render of the docs-site
template; Node/npm/VitePress `1.6.4` clean install and binary/version checks plus `npm ci` and static
`npm run docs:build` in an isolated rendered fixture (baseline evidence outside unit tests); `npm run docs:llms`
deterministic output; `tests.test_bootstrap_docs_site` and `tests.test_docs_examples`; rendered fixture
`dev:sync`/`dev:check`/`gates`; docs lint/format; `task fast`, `task pre-push`, `task full`, `task dev:measure`; full
unit suite; `openspec validate --all`. No failed command is hidden and no secrets appear. Before archive, advisory
`openspec-verify-change` (`opsx verify`) is run, CRITICAL findings are fixed and the result recorded; it is not a
required gate or CI step and never replaces `task full`/`openspec validate --all` or authorizes commit/archive without
explicit operator approval.

## Risks and mitigations

- **External bootstrap/`ci-pack` contracts not yet landed**: task dependencies and planning record name the external
  prerequisites explicitly; template tests and rendered fixture sync/check run only against the landed renderer/CI
  contract, never against a duplicated fake implementation in docs-site.
- **Placeholder or secret leakage**: renderer fails unknown/resolved placeholders; tests assert no `@@...@@` remains,
  only supported placeholders exist in template sources and secret-pattern scans cover template, rendered fixtures and
  docs.
- **Stale WIP config/gates**: tests reject `[license] spdx` requirements, `core.secrets`/`core.vulnerabilities`,
  security-profile tasks, declarative manifests, license-pack ports and hard-coded time-sensitive `npm audit` counts;
  gates/taskfile checks enforce current `core.license-policy` placement and `full` completeness.
- **Bun/rejected framework creep**: static and lockfile tests reject Bun pins/lockfiles, Electron, Fumadocs and
  Docusaurus; docs state the permissive-license rationale and Bun remains fail-closed in license policy.
- **Bilingual drift or broken links**: tests require every EN/RU page counterpart and relative language-switch link,
  non-empty Diátaxis sections, locale nav/sidebar entries and docs-test link/EN-RU checks; `ignoreDeadLinks` is
  forbidden.
- **Pages permission or action-pin drift**: caller tests assert local managed workflow reference, least-privilege job
  permissions and no direct third-party/tag-only actions; `ci-pack` retains ownership of managed workflow/SHA pins and
  docs reference the contract without duplicating it.
- **`llms` script nondeterminism/network creep**: script uses only Node built-ins, deterministic sorting/base/origin
  precedence and fixture-based hash tests with network blocked; it stays opt-in and non-blocking.
- **Networked or fragile unit tests**: unit tests never run `npm install`/`npm ci` or real deployment; offline proxies,
  temporary directories and fixture content isolate tests; clean npm install/build evidence is recorded only in
  baseline runs.
- **Shared-file conflicts with concurrent changes**: template, agent/tests, docs/tests and baseline paths have single
  owners; shared docs/baselines are sequenced and rebased; no DevBase core files are touched.
- **Gate weakening**: `full` includes every selected check plus static build test; `fast` excludes heavy `license-policy`
  and build test; `pre-push`/`full` retain `core.license-policy`; no new required gate is weakened or bypassed.

## Rejected alternatives

- **Fumadocs or Docusaurus as the shipped site framework**: rejected for added runtime/API surface or dependency
  footprint with no concrete requirement; VitePress `1.6.4` provides static Markdown, i18n and local search on the
  already pinned Node/npm toolchain.
- **Pinning/defaulting Bun for scripts or installs**: rejected due `NOASSERTION`/statically linked LGPL metadata and
  unchanged permissive/fail-closed license policy; Bun is optional/user-installed only.
- **Electron desktop shell or server runtime**: rejected; docs-site is a static artifact with no Electron, server or
  production runtime requirement.
- **Declarative `profile.toml`/component fragments and `core/license-policy.toml` port from old WIP**: rejected; the
  current centralized catalog and standalone license pack remain canonical.
- **Placing VitePress or docs-site pins in DevBase core tools**: rejected; project template owns the dependency pin,
  DevBase core keeps no docs-site tool and `ci-pack` owns the build/deploy workflow contract.
- **Template shipping the managed docs-site workflow or hard-coding action pins**: rejected; `ci-pack` owns managed
  workflow and SHA pins; template ships only the project-owned caller and guidance to avoid drift and permission
  duplication.
- **Making `llms` generation required or running `npm install` in unit tests**: rejected for non-blocking opt-in
  semantics and offline deterministic unit tests; clean install/build verification belongs in baseline evidence.
- **Adding `scripts/audit-licenses.mjs`/`docs:licenses` from WIP**: rejected as duplicate license scanning;
  `core.license-policy` remains the single authoritative offline license gate.
