# Changelog convention

**Language:** English | [Русский](../../ru/reference/changelog.md)

Every DevBase project and every project generated or run via DevBase keeps a multilingual changelog. The convention is
documented guidance, not a new required gate, and adds no automatic changelog generator or tool.

## Required layout

- `changelog/en.md` and `changelog/ru.md` are the per-locale changelog files under the top-level `changelog/` directory.
- Root [`CHANGELOG.md`](../../../CHANGELOG.md) is a language chooser linking both localized files, like
  `docs/README.md`.
- Each localized file has language-switch links to the other locale files at the top.
- A new locale adds `changelog/<locale>.md` with language-switch links and adds a link to it in the root
  `CHANGELOG.md` chooser. All locales stay equivalent in meaning and Keep a Changelog-style headings.

## Content and maintenance

Changelog files use Keep a Changelog-style sections: `## [Unreleased]` for pending changes and
`## [<version>] - YYYY-MM-DD` when a release is made, with `### Added`, `### Changed`, `### Fixed`, `### Removed` and
`### Security` subsections as applicable. Headings stay consistent across locales; entries are localized and
human-written. For every change with user-visible impact, add concise entries under `Unreleased`. Commit messages
follow Conventional Commits 1.0.0, but commit logs do not replace curated changelog entries and entries are never
auto-generated. Do not invent release tags or versions before a release exists.

## Inheritance and ownership

- Consuming projects copy the canonical rule from
  [`templates/planning-rules/changelog.md`](../../../templates/planning-rules/changelog.md) into their own `AGENTS.md`
  or OpenSpec workflow and record any deviation in their own OpenSpec change.
- Generated projects receive initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` files from the bootstrap
  `_common` skeleton and inherit the maintenance rule through composed `AGENTS.md` core rules.
- Sync does not manage `CHANGELOG.md` or `changelog/`; they remain project-owned files.

DevBase's own changelog lives at [`changelog/en.md`](../../../changelog/en.md) and
[`changelog/ru.md`](../../../changelog/ru.md), with [`CHANGELOG.md`](../../../CHANGELOG.md) as the chooser. Its initial
entries describe the foundation and current optional packs under `Unreleased` without invented release tags or
versions. See [Multilingual changelogs](../explanation/governance.md#multilingual-changelogs).

## No new gate

The changelog rule adds no automatic generator, release tool, hook, task, CI check, tool pin or new required gate, and
existing history is not rewritten. Commit, release, archive and push actions still require an explicit operator command.
