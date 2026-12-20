# Change: VitePress docs-site bootstrap template with bilingual Diátaxis docs and GitHub Pages

## Why

Consuming projects need a small, offline-renderable documentation site baseline that matches DevBase's current
foundation: centralized profiles/components, selected-component gates, pinned permissive tools, bilingual EN/RU
Diátaxis documentation and an optional `ci` profile that owns managed GitHub Actions workflows. The old stack-expansion
work-in-progress mixed a VitePress template with declarative `profile.toml`/component fragments, stale
`core.secrets`/`core.vulnerabilities` gates, an outdated `[license] spdx` field and a `core/license-policy.toml` port.
This change provides the focused `docs-site` pack: the template tree, composed docs-site agent rules, offline contract
tests, EN/RU documentation and baseline evidence, adapted to the current foundation and the separate bootstrap and
`ci-pack` contracts.

## What Changes

- **Docs-site bootstrap template**: add `templates/bootstrap/docs-site/` as a template rendered by the bootstrap
  renderer with the shared common skeleton. The template selects project profiles `core`, `docs` and `ci` where those
  profiles exist, overrides project-owned skeleton files (`.devbase/config.toml`, `.devbase/gates.toml`, `mise.toml`,
  `taskfile.yml`, `README.md`, `.gitignore`) and adds the VitePress site, project-owned Pages caller, optional offline
  `llms` generator and bilingual documentation trees. The rendered README quick start starts with the required initial
  explicit local source sync command before `task dev:sync` and describes `task fast` as the DevBase drift check.
  Templates MUST NOT define `AGENTS.md`; the renderer composes shared core rules with the new
  `templates/agents/docs-site.md`.
- **Pinned static VitePress toolchain**: pin VitePress exactly `1.6.4` in `package.json` and `package-lock.json`
  (lockfileVersion 3) and mirror it in the template's project-owned `mise.toml` with Node LTS `22.24.0` and `npm`.
  Do not pin Bun, ship a Bun lockfile or default any script to Bun; Bun remains optional/user-installed only with the
  `NOASSERTION`/statically linked LGPL caveat. No Electron, Fumadocs or Docusaurus is introduced. DevBase core keeps no
  VitePress pin/tool and the license policy stays unchanged and fail-closed for Bun manifests.
- **Static site configuration and bilingual Diátaxis content**: `docs/.vitepress/config.ts` defines the static build,
  `en`/`ru` locales, localized nav/sidebar/outline/footer labels, local search translations and the GitHub Pages base
  path (`VITEPRESS_BASE`, then `DOCS_BASE`, default `/devbase/`); all three footer copyright locations use double-quoted
  TypeScript string literals so copyright holders containing apostrophes render safely. Add `docs/index.md` as the
  language chooser and complete `docs/en/` and `docs/ru/` trees with `tutorials/`, `how-to/`, `reference/` and
  `explanation/` pages, a counterpart and explicit language-switch link on every page, the `README.md` vs `index.md`
  migration note, and content for commands, configuration, offline builds, Pages deployment and optional `llms` output.
  No `ignoreDeadLinks` bypass is used.
- **Project skeleton and gates**: the template `.devbase/config.toml` uses `[license] copyright_holder` and
  `copyright_year` without requiring `spdx`, keeps `[license.policy]` and overrides, and selects `core`, `docs`, `ci`.
  The `.devbase/gates.toml` skeleton maps every selected core/docs/ci check under `[profile_checks]` to a task in
  `full`, keeps `core.license-policy` in `pre-push`/`full` only, keeps the static `test` build out of `fast`, and does
  not claim `core.secrets`/`core.vulnerabilities`. The project `taskfile.yml` includes `.devbase/taskfile.yml` locally
  with `flatten: true` and defines consistent `hooks`, `test`, `devbase-check`, `lefthook-validate`, `fast`, `pre-push`
  and `full` tasks; `full` remains the complete mandatory merge gate.
- **GitHub Pages integration boundary**: the template ships only the project-owned caller `.github/workflows/docs.yml`
  (push to `main`, `workflow_dispatch`, least-privilege job permissions, local reference to the managed reusable
  workflow `./.github/workflows/devbase-docs-site.yml`, within the project 120-character YAML line limit) plus
  README/docs guidance for Pages setup, permission split, immutable full commit SHA pinning for third-party actions in
  managed workflows (local `./` references remain local path references) and the `ci` profile/`ci.github` ownership of
  the managed workflow and action pins.
  The template does not copy or hand-edit the managed workflow; `ci-pack` owns `.github/workflows/devbase-docs-site.yml`
  and `.github/actions/devbase-setup/action.yml`. Hooks and sync remain offline and never fetch workflows/configuration.
- **Optional offline `llms` generator**: add `scripts/generate-llms.mjs` and the `npm run docs:llms` script as an
  opt-in, non-blocking helper that deterministically writes `docs/.vitepress/dist/llms.txt` and `llms-full.txt` from
  local `docs/en` and `docs/ru` Markdown without network access or third-party dependencies. It does not change required
  checks or gates and is not invoked by `fast`, `pre-push` or `full`.
- **Agent rules, offline tests, bilingual docs and baselines**: add `templates/agents/docs-site.md` and
  `tests/test_bootstrap_docs_site.py` (standard-library unittest, offline, renders the template via the bootstrap
  renderer and verifies VitePress pins, EN/RU counterparts/nav, placeholders/secrets, Pages references, the optional
  `llms` output with fixture content without network and without a real npm install, and rendered skeleton
  sync/check/gates). Tests cover double-quoted copyright rendering with an apostrophe holder (`O'Reilly`), the
  documented fresh-render flow (render, source CLI sync, check/gates), and softened advisory wording without
  hard-coded `npm audit` counts. Add EN/RU how-to and reference docs-site pages as additive sections on the
  bootstrap-owned base docs pages, update EN/RU documentation indexes and `tests/test_docs_examples.py`, and record
  executed evidence in both baseline pages including clean Node/npm/VitePress install/static-build evidence. The
  advisory `openspec-verify-change` (`opsx verify`) closeout is recorded before archive with CRITICAL findings fixed.

## Out of Scope

- Bootstrap renderer/common skeleton implementation: `scripts/bootstrap.py`, `templates/bootstrap/_common/**`,
  `templates/agents/core.md` and other stack templates belong to the separate bootstrap change. This change only adds
  the `docs-site` template tree, its agent file, tests, docs and baselines.
- CI pack implementation: the `ci` profile, `ci.actionlint`/`ci.zizmor`/`ci.github`, managed workflow templates
  including `devbase-docs-site.yml` and the composite setup action, actionlint/zizmor pins/checks/hooks and release
  policy belong to `ci-pack`. This change consumes that contract and only ships the project-owned caller and guidance.
- Stack expansion, security pack, Tauri/Rune, skills or other bootstrap templates; no declarative
  `stacks/<profile>/profile.toml` or component-fragment migration; no `core/license-policy.toml` port; no change to
  `scripts/devbase.py`, `core/tools.toml`, `mise.toml` or existing profiles/components/checks.
- License policy changes: `packs/licenses/`, `core.license-policy`, policy tiers, SPDX evaluation, Trivy inventory and
  fail-closed handling of unsupported manifests including `bun.lock`/`bun.lockb` stay unchanged. No VitePress pin or
  Bun pin is added to DevBase core tools.
- No Fumadocs, Docusaurus, Electron, server runtime, automatic GitHub Pages deployment from tests, automatic
  release/publishing workflow, network dependency, generative review in hooks, gate weakening or secrets in files,
  fixtures, examples or logs.
- No implementation, tests, docs, configs, existing specs, other active changes, commits or archive are changed in this
  planning step. Only `openspec/changes/docs-site/` artifacts are created.

## Capabilities

### New Capabilities

- `docs-site`: offline-renderable VitePress `1.6.4` docs-site bootstrap template on Node LTS `22.24.0` and `npm`,
  bilingual EN/RU Diátaxis content with language-switch links and localized VitePress config, project-owned skeleton
  config/gates/taskfile/mise/README, project-owned GitHub Pages caller and least-privilege/SHA-pin guidance consuming
  the `ci` workflow contract, optional deterministic offline `llms` generator, composed agent rules, offline tests,
  EN/RU documentation and baseline evidence.

### Modified Capabilities

- None. No DevBase profile, component, catalog, check, hook, pin, license-policy or existing specification contract is
  changed; the template consumes the existing `docs` profile and the separately owned `ci` profile contract.

## Impact

- Future implementation paths: `templates/bootstrap/docs-site/**`, `templates/agents/docs-site.md`,
  `tests/test_bootstrap_docs_site.py`, `docs/en/how-to/bootstrap-docs-site.md`,
  `docs/ru/how-to/bootstrap-docs-site.md`, `docs/en/reference/docs-site.md`, `docs/ru/reference/docs-site.md`,
  `docs/en/README.md`, `docs/ru/README.md`, `tests/test_docs_examples.py`, `docs/en/reference/baseline.md` and
  `docs/ru/reference/baseline.md`.
- External prerequisites: the bootstrap change must provide the renderer/common skeleton/core agent composition and
  `ci-pack` must provide the `ci` profile and managed `devbase-docs-site.yml` workflow contract before template tests
  and rendered fixture sync/check can complete. `stack-expansion` is not strictly required; the template may use the
  existing `docs` profile.
- Consuming projects gain a static bilingual documentation site with explicit Node/npm and VitePress pins, Pages
  deployment through the project-owned caller, optional `llms` output and preserved `full` gates. DevBase core,
  existing profiles, license policy and other active changes remain compatible; shared docs/tests/baselines are
  sequenced through single owners.
