# docs-site specification delta

## RENAMED Requirements

- FROM: `### Requirement: Docs-site pins VitePress 1.6.4 on Node LTS 22.24.0 and npm without Bun`
- TO: `### Requirement: Docs-site pins VitePress 1.6.4 on Node LTS and npm without Bun`

## MODIFIED Requirements

### Requirement: Docs-site pins VitePress 1.6.4 on Node LTS and npm without Bun

The template MUST pin `vitepress` exactly `1.6.4` in `package.json` and matching `package-lock.json`, and MUST pin
Node LTS `26.15.1` plus `"npm:vitepress" = "1.6.4"` in project-owned `mise.toml`. It MUST NOT ship Bun pins or
lockfiles, Electron, Fumadocs or Docusaurus. DevBase core pins and license policy MUST remain unchanged and Bun
manifests stay fail-closed.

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
- **THEN** no VitePress or Bun pin is added to core tools, the license policy contract is unchanged, and Bun lockfiles
  remain unsupported and fail closed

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
