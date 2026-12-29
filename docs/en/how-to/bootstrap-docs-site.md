# Bootstrap a docs site

**Language:** English | [Русский](../../ru/how-to/bootstrap-docs-site.md)

The `docs-site` bootstrap template renders a static bilingual VitePress documentation site with the shared DevBase
common skeleton.

It selects `core`, `docs` and `ci` profiles and composes `AGENTS.md` rules. Rendering is offline. The generated
project uses remote GitHub includes, and `task dev:setup` obtains the selected ref temporarily with no local DevBase
checkout.

The site uses Node LTS `26.15.1` with `npm` and VitePress `1.6.4`.

## Render the template

From a local DevBase checkout, render the template into a new project directory. The renderer substitutes supported
placeholders (`@@PROJECT_NAME@@`, `@@COPYRIGHT_HOLDER@@`, `@@COPYRIGHT_YEAR@@` and the legacy `@@DEVBASE_SOURCE@@`
input). It strips `.tmpl` suffixes and never overwrites existing files without `--force`:

```bash
python3 scripts/bootstrap.py render docs-site \
  --project example-docs \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-docs
```

The rendered project contains:

- project-owned skeleton files;
- VitePress configuration;
- bilingual docs under `docs/en/` and `docs/ru/`;
- a composed `AGENTS.md` with core and docs-site rules.

The rendered `taskfile.yml` includes
`https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true`. The `lefthook.yml` uses
`configs: [remote/lefthook.yml]`. Run `task dev:setup` with no local DevBase checkout.

`package.json` pins `vitepress` exactly `1.6.4` and commits `package-lock.json` for `npm`.

Bun is not the default. It remains optional and user-installed only. Its metadata is `NOASSERTION` with statically
linked LGPL components. The license audit reports `bun.lock` and `bun.lockb` as unsupported without blocking a build.

## Install and verify

Run `task dev:setup` to obtain the selected DevBase ref temporarily and sync managed files. It needs no local DevBase
checkout, symlink or `source` path.

Preview and apply later syncs, install pinned dependencies with `npm ci`, and run local checks. Engine commands and
hooks run offline against local config. `npm ci` installs from the npm registry, and `npm run docs:build` then works
offline:

```bash
cd ../example-docs
task dev:setup -- --target-commit <full-sha>
task dev:sync -- --dry-run
task dev:sync
npm ci
task dev:check
task fast
```

`task dev:sync` materializes managed docs checks, the license pack and `ci` GitHub Actions workflows from the selected
DevBase ref obtained temporarily.

`task dev:check` validates managed files, content fingerprint and gates.

`task fast` runs the DevBase drift check (`task dev:check`), hook validation, docs lint/format and CI workflow checks.

Run `task pre-push` and `task full` before merge. `full` includes every selected check plus the static `test` build and
`core.license-policy`.

Rebuild static output into `docs/.vitepress/dist/` with `npm run docs:build`.

## Edit bilingual pages

Keep the Diátaxis layout in both locales. Use `tutorials/`, `how-to/`, `reference/` and `explanation/` under `docs/en/`
and `docs/ru/`.

Every page needs its counterpart in the other locale plus a relative language-switch link. Update `docs/index.md`
(language chooser), `docs/en/index.md` and `docs/ru/index.md` when adding pages.

VitePress routes use `index.md`. Existing `README.md` index trees must be renamed to `index.md` with updated links,
because links to `README.md` are not rewritten automatically.

Keep locale nav, sidebars, outline/footer labels and local search translations (`provider: 'local'`) in
`docs/.vitepress/config.ts`. Do not add an `ignoreDeadLinks` bypass or a remote search provider.

The base path comes from `VITEPRESS_BASE`, then `DOCS_BASE`, defaulting to `/devbase/`. Leading and trailing slashes
are normalized.

## Build and preview

```bash
npm run docs:build
npm run docs:preview
npm run docs:llms
```

`docs:build` writes static HTML, assets and local search indexes to `docs/.vitepress/dist/` with no server runtime
requirement.

`docs:preview` and `docs:dev` are local development servers only. VitePress `1.6.4` resolves development advisories in
Vite 5 and esbuild 0.21. Do not expose them to untrusted networks.

`npm run docs:llms` is optional, offline and non-blocking. `scripts/generate-llms.mjs` writes `llms.txt` and
`llms-full.txt` into `docs/.vitepress/dist/` without network access. It is not part of `fast`, `pre-push`, `full` or CI
deployment.

## Configure GitHub Pages

In repository settings, set Pages source to GitHub Actions.

Keep the project-owned caller `.github/workflows/docs.yml`. It triggers on push to `main` and `workflow_dispatch`. It
calls the managed reusable workflow `.github/workflows/devbase-docs-site.yml` from the selected `ci` profile
(`ci.github` component). Do not edit managed workflows or actions by hand.

Grant least privilege:

- caller job: `contents: read`, `pages: write`, `id-token: write`;
- managed build job: `contents: read`, `pages: read`;
- deploy job: `pages: write`, `id-token: write` in the `github-pages` environment.

Pin third-party actions and any DevBase workflow/action references to immutable full commit SHAs. Keep required checks
intact.

For a custom domain or user site, set the base path explicitly:

```bash
DOCS_BASE=/ npm run docs:build
```

The managed workflow sets `VITEPRESS_BASE` from `actions/configure-pages`. It runs `npm ci` and `npm run docs:build`,
uploads `docs/.vitepress/dist` and reports `page_url`.

The advisory `core.license-policy` task runs in `pre-push` and `full` only, outside `fast`. Missing npm metadata
or license findings do not block publication. Keep the build checks mandatory. Never write secrets into docs,
fixtures, config or logs.
