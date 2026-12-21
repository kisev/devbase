# Docs-site agent rules

- Keep @@PROJECT_NAME@@ on **Node LTS `26.15.1` with `npm` and `package-lock.json`**. Pin VitePress `1.6.4`
  (`vitepress` exactly `1.6.4`) in `package.json` and commit `package-lock.json`. Do not add Electron, Fumadocs,
  Docusaurus or another site framework without an explicit reviewable OpenSpec deviation. Do not introduce `bun.lock`,
  `bun.lockb`, Bun pins or Bun-only scripts: Bun is optional/user-installed only, is not the default, and its license
  metadata is `NOASSERTION` with statically linked LGPL components, which fails the permissive-only policy and stays
  fail-closed in license policy.
- Keep the bilingual Diátaxis tree intact: `docs/en/` and `docs/ru/` each contain `tutorials/`, `how-to/`, `reference/`
  and `explanation/`, with a matching page in the other locale and a relative language-switch link on every page pair.
  `docs/index.md` is the language chooser. VitePress locale routes use `index.md`; existing `README.md` index trees must
  be renamed to `index.md` and have links updated (or link to the rewritten route), since links to `README.md` are not
  rewritten automatically.
- Keep locale nav, sidebars, outline and page-footer labels, footer labels and local search translations in sync in
  `docs/.vitepress/config.ts`. Keep search local (`provider: 'local'`) and do not add `ignoreDeadLinks` bypasses. Read
  the GitHub Pages base path from `VITEPRESS_BASE` (configure-pages), then `DOCS_BASE`, defaulting to `/devbase/`.
  Build static output into `docs/.vitepress/dist/` with `npm run docs:build`; production needs no server runtime.
- Treat the site as a static artifact built offline after `npm ci`: `npm run docs:build`, `docs:preview` and the
  optional `npm run docs:llms` must not fetch network content or config. Keep hooks deterministic and offline. Prefer
  `docs:build` for verification; `docs:dev` and `docs:preview` are local development servers only. VitePress `1.6.4`
  resolves Vite 5 and esbuild 0.21 with known development/preview-server advisories reported by `npm audit`
  (severity counts depend on the advisory database snapshot); never expose the dev/preview server to untrusted
  networks and track an approved upgrade path.
- `scripts/generate-llms.mjs` is an optional, opt-in, non-blocking helper for deterministic `llms.txt` and
  `llms-full.txt` from local `docs/en` and `docs/ru` Markdown; it uses Node built-ins only and must not replace
  required checks or gates. Keep all installed dependencies permissively licensed and keep `core.license-policy`
  authoritative in `pre-push`/`full` only; do not add a duplicate license inventory helper.
- Deploy to GitHub Pages only through the project-owned caller `.github/workflows/docs.yml` invoking the locally
  synced managed reusable workflow `.github/workflows/devbase-docs-site.yml` from the selected `ci` profile
  (`ci.github` component). Keep least-privilege permissions: caller job `contents: read`, `pages: write`,
  `id-token: write`; managed build job `contents: read`/`pages: read`; deploy job `pages: write`/`id-token: write` in
  the `github-pages` environment. Do not hand-edit managed workflows or actions; keep third-party actions in managed
  workflows pinned to immutable full commit SHAs (local `./` references remain local path references) and never
  weaken required CI checks.
- Preserve `fast`, `pre-push` and `full` gate semantics. `full` remains the mandatory merge gate; every selected core,
  docs and ci component check must stay mapped under `[profile_checks]` in `.devbase/gates.toml` to a task in `full`.
  Never write secrets into docs, fixtures, config, logs or commits; secrets belong only in environment variables.
- Follow Conventional Commits 1.0.0 from the composed core rules for every commit; commit only on an explicit operator
  command.
