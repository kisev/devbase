# ci specification delta

## MODIFIED Requirements

### Requirement: Docs-site workflow builds and deploys a static site with Node LTS and npm

`devbase-docs-site.yml` MUST be a reusable static-site workflow using Node LTS `26.15.1` and npm: `npm ci`,
`npm run docs:build` with `VITEPRESS_BASE`, upload `docs/.vitepress/dist` and deploy with GitHub Pages permissions
split between build and deploy jobs. It MUST NOT contain any server runtime, Bun dependency, VitePress core pin or
managed project trigger caller. VitePress template and pin ownership stays with the separate docs-site change.

#### Scenario: Docs-site workflow structure and permissions

- **WHEN** the docs-site workflow template is inspected
- **THEN** build has `contents: read` and `pages: read`, deploy has `pages: write` and `id-token: write` in the
  `github-pages` environment, output `page_url` is exposed, Pages actions are SHA-pinned, concurrency is non-cancelling
  and build/deploy timeouts are declared

#### Scenario: Static build contract fails closed and avoids Bun/server runtime

- **WHEN** the project lacks `package.json`/`package-lock.json` or the `docs:build` script/output, or the workflow is
  inspected for runtime choices
- **THEN** the npm/build/upload steps fail closed, and the workflow uses no Bun, no VitePress pin in core tools and no
  server runtime

#### Scenario: Trigger caller stays project-owned

- **WHEN** a project adds its own push/workflow_dispatch docs-site caller
- **THEN** sync does not manage or overwrite the caller and grants Pages/id-token permissions only to its docs-site job
