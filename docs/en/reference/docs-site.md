# Docs-site template

**Language:** English | [Русский](../../ru/reference/docs-site.md)

The `docs-site` bootstrap template provides a static bilingual VitePress `1.6.4` documentation site rendered by
`scripts/bootstrap.py` with the shared DevBase common skeleton. The rendered project keeps its own content,
configuration and package files while DevBase sync manages selected profile artifacts.

## Template layout

Template source lives under `templates/bootstrap/docs-site/` and uses only `@@PROJECT_NAME@@`,
`@@COPYRIGHT_HOLDER@@` and `@@COPYRIGHT_YEAR@@` placeholders (the renderer also accepts the legacy
`@@DEVBASE_SOURCE@@` substitution, but generated projects attach DevBase through remote includes and store no local
checkout source):

- `.gitignore`, `README.md.tmpl`, `package.json.tmpl`, `package-lock.json.tmpl`, `mise.toml.tmpl`, `taskfile.yml.tmpl`
- `.devbase/config.toml.tmpl` and `.devbase/gates.toml.tmpl`
- `.github/workflows/docs.yml.tmpl` (project-owned Pages caller)
- `docs/index.md.tmpl`, `docs/.vitepress/config.ts.tmpl` and `docs/en/**`, `docs/ru/**`
- `scripts/generate-llms.mjs.tmpl` (optional helper)

The template does not contain `AGENTS.md`; the renderer composes rendered `AGENTS.md` from `templates/agents/core.md`
and `templates/agents/docs-site.md` after stripping `.tmpl` suffixes and substituting placeholders. Unknown
placeholders and unresolved tokens fail closed without writing output.

## Runtime and pins

- Node LTS `22.24.0` with `npm` and committed `package-lock.json` (`lockfileVersion` 3) is the default runtime and
  package manager.
- `package.json` pins `vitepress` exactly `1.6.4`; `mise.toml` mirrors `node = "22.24.0"` and
  `"npm:vitepress" = "1.6.4"` as project toolchain pins.
- Bun is optional/user-installed only and not a default: GitHub reports `NOASSERTION` with statically linked LGPL
  components, outside the permissive-only rule. Do not add a Bun pin or lockfile; `bun.lock` and `bun.lockb` remain
  unsupported and fail-closed in `core.license-policy`. DevBase core pins no VitePress or Bun tool.
- Fumadocs, Docusaurus and Electron are rejected and not shipped; VitePress is the static Markdown framework with no
  server runtime requirement.
- VitePress `1.6.4` resolves Vite 5 and esbuild 0.21 with development/preview-server advisories reported by
  `npm audit` (severity counts depend on the advisory database snapshot). Treat `docs:build` output as the production
  artifact and keep `docs:dev`/`docs:preview` local.

## VitePress configuration

`docs/.vitepress/config.ts` defines:

- `en` (`label: 'English'`, `lang: 'en-US'`, `link: '/en/'`) and `ru` (`label: 'Русский'`, `lang: 'ru-RU'`,
  `link: '/ru/'`) locales;
- localized nav, sidebar, `outline`, `docFooter` and footer labels covering `tutorials`, `how-to`, `reference` and
  `explanation`;
- local search with `provider: 'local'` and English/Russian translations, with no remote search service;
- base path precedence `VITEPRESS_BASE` (GitHub Pages `actions/configure-pages`), then `DOCS_BASE`, defaulting to
  `/devbase/`, normalized with leading and trailing slashes;
- footer copyright strings use double-quoted TypeScript string literals in all three footer locations so copyright
  holders containing apostrophes render safely;
- no `ignoreDeadLinks` bypass, so broken links fail the build.

## Bilingual content and index migration

`docs/index.md` is the language chooser. Each locale has `index.md` plus Diátaxis pages under `tutorials/`, `how-to/`,
`reference/` and `explanation/`: `tutorials/getting-started.md`, `how-to/publish-docs.md`,
`reference/site-config.md` and `explanation/architecture.md`. Every page has a matching counterpart in the other
locale and an explicit relative language-switch link in its header.

VitePress maps `index.md` to the directory route (`/en/`, `/ru/`). Existing trees that use `README.md` as a locale
index must rename it to `index.md` and update links, or link to the rewritten route; links to `README.md` are not
rewritten automatically. Common skeleton `README.md` files remain ordinary project documentation.

## Commands and project skeleton

Project-owned `package.json` exposes `docs:dev`, `docs:build`, `docs:preview` and optional `docs:llms`. After
`npm ci`, `npm run docs:build` writes static output to `docs/.vitepress/dist/` without network access or a server
runtime; optional `docs:llms` likewise runs offline:

```bash
npm ci
npm run docs:build
npm run docs:llms
```

`.devbase/config.toml` selects `profiles = ["core", "docs", "ci"]`, omits `source` for remote adoption, records license
`copyright_holder`/`copyright_year` without any extra license identifier requirement, `[license.policy]` allow/deny
lists and `[overrides]`. `taskfile.yml` includes
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`, and `lefthook.yml` uses the
remote `remotes` config `remote/lefthook.yml`; the taskfile defines `hooks`, `test` (`npm run docs:build`),
`devbase-check`, `lefthook-validate`, `fast`, `pre-push` and `full`. `.devbase/gates.toml` maps every selected core, docs
and ci component check under `[profile_checks]` to a task in `full`; `fast` excludes the static `test` build and
`core.license-policy`, while `pre-push` and `full` include both. `full` remains the mandatory merge gate. The template
`README.md` documents fresh-render setup with `task dev:setup` and no local checkout, and describes `task fast` as the
DevBase drift check (`task dev:check`), not as sync.

## GitHub Pages workflow contract

- Project-owned caller `.github/workflows/docs.yml` triggers on push to `main` and `workflow_dispatch`, serializes
  concurrency without cancellation and calls `./.github/workflows/devbase-docs-site.yml` from job `docs-site` with
  the local `zizmor` ignore comment for `./` references. It has no direct third-party `uses:` action and no tag-only
  pin.
- The managed reusable workflow `.github/workflows/devbase-docs-site.yml` and
  `.github/actions/devbase-setup/action.yml` are owned by the `ci` profile (`ci.github` component) and materialized
  locally by `task dev:sync`; never copy or hand-edit them. Hook jobs run offline against local config and do not
  fetch workflow content.
- Caller job permissions are least privilege:

```yaml
permissions:
  contents: read
  pages: write
  id-token: write
```

- The managed workflow top level keeps `contents: read`.
- Its build job uses `contents: read` and `pages: read`.
- Its deploy job runs in the `github-pages` environment with `pages: write` and `id-token: write`.
- The build job runs `actions/configure-pages` (exporting `VITEPRESS_BASE`), `npm ci --no-audit --no-fund` and
  `npm run docs:build`. It uploads `docs/.vitepress/dist`.
- The deploy job exposes the `page_url` output.
- Set the repository Pages source to GitHub Actions. Pin third-party actions in managed workflows to immutable full
  commit SHAs (local `./` workflow and action references remain local path references); consumers may pin DevBase
  reusable workflows and the composite action by full commit SHA. Do not weaken required checks or replace managed
  pins by hand.

## Optional llms output

`npm run docs:llms` invokes `scripts/generate-llms.mjs`, a Node ESM helper using only `node:fs`, `node:path` and
`node:url`. It deterministically walks sorted `docs/en` and `docs/ru` Markdown (skipping dot entries), derives titles
from H1 headings and descriptions from local prose, computes routes (`/en/`, `/en/<path>.html`) and joins `DOCS_ORIGIN`
(default `https://example.invalid`) with the normalized base (`VITEPRESS_BASE`, then `DOCS_BASE`, default `/devbase/`).
It writes `docs/.vitepress/dist/llms.txt` and `llms-full.txt` with locale headings, source/URL comments and no network
requests. The helper is optional, opt-in and non-blocking: it is not called by `fast`, `pre-push`, `full` or CI
deployment and does not replace any check.

## License and offline boundaries

VitePress `1.6.4` and the committed `package-lock.json` remain permissively licensed and are checked by
`core.license-policy`, the authoritative offline dependency license gate. It runs in `pre-push` and `full` only, never
`fast`, with no `pre-commit` hook; no duplicate license inventory helper is shipped. Hooks run offline against local
config; engine commands operate on a supplied checkout without fetching `base_source` themselves, while remote setup
tasks obtain the selected ref explicitly with tool-managed caches. `npm ci` installs from the npm registry; after it,
`npm run docs:build`, `npm run docs:preview` and `npm run docs:llms` work offline. Keep `docs:dev` and `docs:preview`
local due to the Vite/esbuild development-server advisories and never write secrets into docs, fixtures, config or logs.
`full` remains the mandatory merge gate.
