# docs-site Specification

## Purpose

Defines the VitePress docs-site bootstrap template rendered by the DevBase bootstrap renderer: pinned VitePress
`1.6.4` on Node LTS `22.24.0` with `npm`, static bilingual EN/RU Diátaxis documentation with locale configuration and
language-switch links, project-owned skeleton configuration/gates/taskfile/mise, GitHub Pages caller and guidance
consuming the `ci` workflow contract, optional deterministic offline `llms` generator, agent rules, offline tests,
bilingual documentation and baseline evidence.

## Requirements

### Requirement: Docs-site template is rendered by the bootstrap renderer offline

The `docs-site` bootstrap template MUST live under `templates/bootstrap/docs-site/` and MUST be rendered by the
bootstrap renderer with the shared common skeleton, stripping `.tmpl` suffixes and substituting only the supported
placeholders. Template trees MUST NOT define `AGENTS.md`. Rendering MUST be deterministic, offline, fail closed on
unknown or unresolved placeholders, and compose project `AGENTS.md` from `templates/agents/core.md` plus
`templates/agents/docs-site.md`.

#### Scenario: Fresh render contains common and docs-site files

- **WHEN** the bootstrap renderer renders `docs-site` into an empty directory with project, holder, year and local
  DevBase source values
- **THEN** the output contains the common skeleton, the docs-site package/config/docs/scripts/skeleton files and a
  composed `AGENTS.md` containing both the core and docs-site rule sections

#### Scenario: Rendering is deterministic and has no unresolved placeholders

- **WHEN** the same docs-site template is rendered twice with identical inputs
- **THEN** both snapshots are byte-identical, no `.tmpl` suffix remains, no `@@...@@` placeholder remains and no
  `AGENTS.md` file exists in the template tree

#### Scenario: Unsupported placeholder fails closed

- **WHEN** a docs-site template file contains an unknown `@@...@@` token during render
- **THEN** the renderer fails non-zero and writes no output for the invalid render

### Requirement: Docs-site pins VitePress 1.6.4 on Node LTS and npm without Bun

The template MUST pin `vitepress` exactly `1.6.4` in `package.json` and matching `package-lock.json`, and MUST pin
Node LTS `26.15.1` plus `"npm:vitepress" = "1.6.4"` in project-owned `mise.toml`. It MUST NOT ship Bun pins or
lockfiles, Electron, Fumadocs or Docusaurus. DevBase core pins MUST remain unchanged. After the 0.3.0 baseline the
advisory audit MUST identify Bun manifests as unsupported without blocking.

#### Scenario: Package, lockfile and mise pins agree

- **WHEN** the rendered project package files and `mise.toml` are inspected
- **THEN** `package.json` has `devDependencies.vitepress == "1.6.4"`, `package-lock.json` has `lockfileVersion == 3`
  and root/lock `vitepress` version `1.6.4`, and `mise.toml` pins `node = "26.15.1"` and
  `"npm:vitepress" = "1.6.4"`

#### Scenario: Bun and rejected alternatives are absent

- **WHEN** the template tree, rendered files, docs and lockfile are inspected
- **THEN** no `bun` pin, `bun.lock`, `bun.lockb`, Bun-only script, Electron dependency, Fumadocs config or Docusaurus
  config/package is present, and Bun appears only as optional/user-installed with the `NOASSERTION`/LGPL caveat

#### Scenario: Core toolchain and license policy are untouched

- **WHEN** DevBase `core/tools.toml`, `mise.toml`, `packs/licenses/` and `core.license-policy` are inspected
- **THEN** no VitePress or Bun pin is added to core tools, and unsupported Bun locks appear as incomplete coverage

### Requirement: Docs-site config is static bilingual EN/RU VitePress

`docs/.vitepress/config.ts` MUST use static VitePress `1.6.4` configuration with `en` and `ru` locales, localized
navigation/sidebar sections for `tutorials`, `how-to`, `reference` and `explanation`, localized outline/page-footer
labels and local search translations. It MUST resolve the base path from `VITEPRESS_BASE`, then `DOCS_BASE`, defaulting
to `/devbase/`, and MUST NOT use `ignoreDeadLinks` or a remote search service.

#### Scenario: Locale configuration exposes both Diátaxis trees

- **WHEN** the rendered `docs/.vitepress/config.ts` is inspected
- **THEN** it defines `en` (`/en/`) and `ru` (`/ru/`) locales with nav and sidebar entries for all four Diátaxis
  sections, English and Russian outline/footer labels, local search translations and the base-path precedence
- **AND** all footer copyright values use double-quoted TypeScript string literals so rendering with `--holder`
  `"O'Reilly"` produces valid `copyright: "Copyright © YEAR O'Reilly"` entries without breaking quoting

#### Scenario: Static output has no server requirement

- **WHEN** the rendered project runs `npm run docs:build`
- **THEN** VitePress writes static output to `docs/.vitepress/dist/` with no server runtime requirement and no
  `ignoreDeadLinks` bypass in configuration

#### Scenario: Rejected frameworks are not configured

- **WHEN** `config.ts`, `package.json` and rendered docs files are inspected
- **THEN** no Fumadocs or Docusaurus dependency, config or template is present

### Requirement: Docs-site content is bilingual EN/RU Diátaxis with language-switch links

The template MUST provide `docs/index.md` as a language chooser and complete `docs/en/` and `docs/ru/` Diátaxis trees
with `tutorials/`, `how-to/`, `reference/` and `explanation/`. Every page MUST have a counterpart in the other locale
plus an explicit relative language-switch link and locale marker in its header.

#### Scenario: Every page has a counterpart and switch link

- **WHEN** all rendered EN and RU Markdown pages are validated
- **THEN** each page has a matching counterpart path in the other locale, a relative link to that counterpart, the
  locale language marker, an H1 heading, no unresolved placeholders and no secret material

#### Scenario: Diátaxis sections are non-empty in both locales

- **WHEN** the four Diátaxis section directories under `docs/en/` and `docs/ru/` are inspected
- **THEN** each section contains at least one page and the locale index pages link all four sections

#### Scenario: Index migration and runtime guidance are documented

- **WHEN** rendered README and docs pages are inspected
- **THEN** they explain the `index.md` route mapping and `README.md` migration note, Node LTS `26.15.1` + `npm`,
  VitePress `1.6.4`, `package-lock.json`, no Bun default, optional `llms` output and the static build output path

### Requirement: Project skeleton preserves current config, gates and task contract

The template MUST provide project-owned `.devbase/config.toml`, `.devbase/gates.toml`, `taskfile.yml`, `mise.toml`,
`README.md` and `.gitignore`. Select `core`, `docs` and `ci`, license holder/year and overrides without policy lists.
Gates MUST map selected checks under `[profile_checks]` to `full`. The README MUST explain setup with a reviewed
remote Task include and exact commit. The `fast` tier MUST check the synced state without updating it.

#### Scenario: Rendered config and gates validate offline

- **WHEN** the rendered project is synced and checked with the local DevBase engine and `ci` profile contract
- **THEN** sync succeeds, gates validate with `ok`, the manifest uses `schema_version = 3`, selected profiles are
  `core`, `docs` and `ci`, and every selected component check maps to a task in `full`

#### Scenario: Fast, pre-push and full mappings stay consistent

- **WHEN** `.devbase/gates.toml` and root `taskfile.yml` are compared
- **THEN** `full` includes every selected check plus the static-build `test` task, `pre-push` includes `test` and
  `dev:check-core-license-policy`, `fast` excludes both, and root tasks include the flattened DevBase Task include
  and matching `hooks`, `test`, `devbase-check`, `prek-validate`, `fast`, `pre-push` and `full` entries

#### Scenario: Fresh-render quick start syncs from the source CLI first

The legacy scenario name identifies the workflow replaced by remote setup.

- **WHEN** the developer reviews the include checksum and runs `task dev:setup -- --target-commit <full-sha>`
  from the rendered README in a prepared repository
- **THEN** setup records the verified commit, initializes the runtime and materializes selected files and CI workflows
- **AND** the project retains its root Taskfile and passes offline `dev:check` and `dev:gates` without a local source

#### Scenario: No stale WIP configuration or network include appears

- **WHEN** replacing the legacy template that prohibited network includes
- **THEN** the root Taskfile uses the DevBase HTTPS Git include and supports the verified local CI override
- **AND** no persistent local source, `[license] spdx` requirement,
  `core.secrets`, `core.vulnerabilities`, security-profile task,
  declarative profile/component manifest or secret value appears

### Requirement: Docs-site ships a project-owned GitHub Pages caller and guidance

The template MUST ship project-owned `.github/workflows/docs.yml` triggering on push to `main` and `workflow_dispatch`,
with least-privilege job permissions and a local `./.github/workflows/devbase-docs-site.yml` reference. It MUST NOT
reference third-party actions directly or copy the managed workflow. README/docs MUST document Pages setup, permission
split and SHA pinning for third-party actions while local `./` references stay local.

#### Scenario: Project-owned caller references the managed workflow locally

- **WHEN** the rendered `.github/workflows/docs.yml` is inspected
- **THEN** it contains push to `main`, `workflow_dispatch`, least-privilege job permissions and
  `uses: ./.github/workflows/devbase-docs-site.yml` with no direct `actions/...` reference and no tag-only action pin

#### Scenario: Deployment guidance covers permissions and SHA pins

- **WHEN** the rendered README and docs pages are inspected
- **THEN** they document GitHub Actions as the Pages source, `.github/workflows/devbase-docs-site.yml` as
  `ci`/`ci.github`-managed, the build (`contents: read`, `pages: read`) and deploy (`pages: write`, `id-token: write`
  in `github-pages`) permission split, immutable full commit SHAs for third-party actions in managed workflows with
  local `./` references, `VITEPRESS_BASE`, `docs/.vitepress/dist` and the `page_url` output

#### Scenario: Caller stays within the line limit and does not copy the managed workflow

- **WHEN** rendered `.github/workflows/docs.yml` template lines are inspected
- **THEN** non-JSON template lines including the caller `uses` comment stay within the project 120-character YAML line
  limit, and the caller does not copy the managed workflow or reference third-party actions directly

#### Scenario: Sync keeps the caller project-owned

- **WHEN** the rendered project is synced and inspected
- **THEN** `.github/workflows/docs.yml` is not a managed destination, is never overwritten by sync and the managed
  workflow comes from `ci-pack` without network fetches in hooks

### Requirement: Optional offline llms generator is deterministic and non-blocking

The template MUST provide `scripts/generate-llms.mjs` and `npm run docs:llms` as an opt-in non-blocking Node ESM helper
with no third-party dependencies or network access. It MUST deterministically write `docs/.vitepress/dist/llms.txt` and
`llms-full.txt` from local sorted `docs/en` and `docs/ru` Markdown using `VITEPRESS_BASE`, then `DOCS_BASE`, defaulting
to `/devbase/`.

#### Scenario: Script generates deterministic output offline

- **WHEN** `node scripts/generate-llms.mjs` runs twice against rendered fixture content with network blocked
- **THEN** both runs exit zero, create `docs/.vitepress/dist/llms.txt` and `llms-full.txt`, produce byte-identical
  output with deterministic titles, descriptions, URLs, source markers, project/locale headings and fixture page
  content, and use no placeholder or secret material

#### Scenario: Base and origin precedence is respected

- **WHEN** the script runs with `VITEPRESS_BASE` and `DOCS_BASE` set, or with only `DOCS_BASE`, plus a
  `DOCS_ORIGIN` override
- **THEN** `VITEPRESS_BASE` wins over `DOCS_BASE`, the default `/devbase/` applies when neither is set, and emitted URLs
  join the configured origin and normalized base

#### Scenario: Generator stays optional and offline

- **WHEN** package scripts, gates and taskfile are inspected
- **THEN** `docs:llms` is opt-in, absent from `fast`/`pre-push`/`full`, uses only Node built-ins, and performs no
  network request or third-party install

### Requirement: Agent rules and docs describe the current docs-site contract in both locales

`templates/agents/docs-site.md` MUST compose with `@@PROJECT_NAME@@` and state runtime pins, no-Bun/Fumadocs/Docusaurus/
Electron rules, Diátaxis language links and index migration, config/base/search, offline builds, optional `llms`, Pages
caller/permissions, third-party action SHA pinning with local `./` references, `npm audit` advisory categories without
counts, preserved `full` gates and no secrets. EN/RU docs-site pages/indexes MUST document matching examples and pass
docs tests.

#### Scenario: Composed agent rules contain docs-site guidance

- **WHEN** the rendered project `AGENTS.md` is inspected after composing core and docs-site templates
- **THEN** both sections are present and the docs-site section covers runtime pins, no-Bun/license caveat, Diátaxis
  language links, VitePress config/base, offline build, optional `llms`, Pages permissions, third-party action SHA
  pins with local `./` path references, advisory categories without exact audit counts, `full` gates and no-secret rules

#### Scenario: Bilingual docs pages and indexes match

- **WHEN** EN/RU how-to and reference docs-site pages and documentation indexes are checked
- **THEN** each page has a language-switch link and matching runnable examples, indexes link the new pages, and docs
  tests reject stale `spdx`, `core.secrets`/`core.vulnerabilities`, Bun-default or Fumadocs/Docusaurus claims

### Requirement: Offline tests and baseline evidence prove the docs-site template

`tests/test_bootstrap_docs_site.py` MUST use pytest to check offline standard-library rendering and assert
contracts without `npm install`/`npm ci`, network requests, Pages deployment or secrets. Tests MUST enforce the
120-character non-JSON template line limit, double-quoted copyright rendering with an apostrophe holder, the fresh-render
quick-start source-sync/check/gates flow, and no hard-coded exact `npm audit` counts. Both baselines MUST record executed
evidence.

#### Scenario: Offline test suite covers every template contract

- **WHEN** `uv run --locked --offline pytest tests/test_bootstrap_docs_site.py` runs with network blocked
- **THEN** all tests pass without `npm install`, third-party downloads or secrets, covering pins, bilingual pages,
  config including `O'Reilly` double-quoted copyright, 120-character non-JSON template lines, caller/guidance and
  softened advisory wording, README fresh-render quick-start source-sync/check/gates flow, optional `llms` fixture
  output and rendered skeleton sync/check/gates after prerequisites land

#### Scenario: Baselines record executed docs-site evidence

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record exact commands, exit codes and durations for clean Node/npm/VitePress `1.6.4`
  install and static build evidence, `llms` output, template render, offline contract tests, rendered fixture
  sync/check/gates, docs checks, `task fast`, `task pre-push`, `task full`, `task dev:measure`, full unit suite and
  `openspec validate --all`, with equivalent EN/RU content and no hidden failure

#### Scenario: Advisory verify closeout is recorded

- **WHEN** the change is ready for archive
- **THEN** the advisory `openspec-verify-change` (`opsx verify`) result is recorded with CRITICAL findings fixed,
  `task full` and `openspec validate --all` remain required, and no commit or archive happens without explicit operator
  approval
