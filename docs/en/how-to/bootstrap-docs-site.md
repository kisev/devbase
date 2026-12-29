# Bootstrap a docs site

**Language:** English | [Русский](../../ru/how-to/bootstrap-docs-site.md)

The `docs-site` template selects `core`, `docs` and `ci` in its root Taskfile and creates a
bilingual VitePress 1.6.4 site. Use a clean, reviewed DevBase checkout at a public commit.
Rendering is offline. The project keeps the commit and native include checksum in Git.

```bash
python3 scripts/bootstrap.py render docs-site \
  --project example-docs \
  --holder "Example Organization" \
  --year 2026 \
  --output ../example-docs
```

Review the project, hooks, license holder and year. Activate mise and prepare the pinned
Node LTS 26.15.1 and npm dependencies using the supplied `package-lock.json`.
The initial setup fills missing settings and installs prek without a persistent DevBase checkout.

```bash
cd ../example-docs
git init
mise install
task dev:setup
npm ci
task --offline dev:check
task --offline fast
task --offline full
```

The `fast` tier verifies project settings, hooks, documentation and CI files.
`pre-push` and `full` add the static site build and advisory license audit.
Before [refreshing templates](update-base.md), preview `task dev:sync -- --dry-run` and review the
resulting changes in Git.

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
(`ci.github` component). Review changes to the local workflows and action in Git.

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
