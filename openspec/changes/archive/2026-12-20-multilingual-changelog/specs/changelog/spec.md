# Changelog Specification (delta)

## Purpose

Defines the multilingual changelog convention for DevBase and for projects generated or run via DevBase: per-locale
changelog files under `changelog/`, a root `CHANGELOG.md` language chooser, Keep a Changelog-style sections,
human-written user-visible entries linked to Conventional Commits 1.0.0, inheritance without a new required gate, and
truthful unreleased DevBase history.

## ADDED Requirements

### Requirement: Every project maintains a multilingual changelog

DevBase and every consuming or generated project MUST keep top-level `changelog/` per-locale files: `changelog/en.md`
and `changelog/ru.md`. A root `CHANGELOG.md` MUST act as a language chooser linking both localized files (mirroring the
`docs/README.md` chooser pattern). Each localized changelog file MUST contain language-switch links to the other locale
files. A new locale MUST be added as `changelog/<locale>.md` with language-switch links and a link in the root
`CHANGELOG.md` chooser.

#### Scenario: English and Russian changelog files exist with chooser and switches

- **WHEN** DevBase or a generated project is inspected at its root
- **THEN** `CHANGELOG.md` exists and links `changelog/en.md` and `changelog/ru.md`, and each localized file links its
  counterpart through an explicit language-switch link

#### Scenario: A new locale extends the changelog without breaking existing links

- **WHEN** a project adds another locale
- **THEN** it creates `changelog/<locale>.md` with language-switch links to the existing localized files and adds the
  new file to the root `CHANGELOG.md` chooser while keeping `changelog/en.md` and `changelog/ru.md` intact

### Requirement: Changelog entries follow Keep a Changelog-style sections and are human-written

Changelog files MUST use Keep a Changelog-style headings (`[Unreleased]` or `[<version>] - YYYY-MM-DD`) with applicable
`Added`, `Changed`, `Fixed`, `Removed` and `Security` subsections. Section headings MUST stay consistent across locales
while entries are localized. Authors MUST add concise human-written entries under `Unreleased` for user-visible changes,
never auto-generated from commit messages, with commit messages linked to Conventional Commits 1.0.0.

#### Scenario: User-visible change adds human-written unreleased entries

- **WHEN** a change introduces user-visible behavior in DevBase or an inherited project
- **THEN** the author adds concise human-written entries under `## [Unreleased]` in each maintained locale changelog
  using the applicable Keep a Changelog-style subsection, and commit messages separately follow Conventional Commits
  1.0.0

#### Scenario: Release records version and date instead of inventing history

- **WHEN** a project has not released a version
- **THEN** its changelog keeps entries under `[Unreleased]` with no invented version or date; when a release is made,
  the released entries use a version/date heading and remain human-written

### Requirement: Changelog rule is inherited without a new required gate or history rewrite

DevBase MUST ship the canonical rule as `templates/planning-rules/changelog.md`, referenced by its README, and surface
it in agent, config, skill and bilingual docs guidance. Consuming projects MUST inherit it by copying the fragment or
following guidance; generated projects MUST get initial changelog files from the bootstrap `_common` skeleton and inherit
the rule through composed `AGENTS.md` from `templates/agents/core.md`. The rule MUST NOT add a generator, pin, hook,
task, check or gate.

#### Scenario: Consuming projects copy the canonical changelog rule

- **WHEN** a consuming project adopts the changelog convention
- **THEN** it copies the rule from `templates/planning-rules/changelog.md` into its guidance or OpenSpec workflow,
  creates or keeps the localized changelog files and root chooser, and records any deviation in its own OpenSpec
  change without weakening required gates

#### Scenario: Generated projects contain initial changelog files and inherited rules

- **WHEN** a project is rendered from any bootstrap template
- **THEN** the rendered tree contains root `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` with language links,
  and composed `AGENTS.md` includes the core rule requiring human-written multilingual changelog maintenance

#### Scenario: Changelog guidance locations and ownership boundaries stay intact

- **WHEN** `AGENTS.md`, `openspec/config.yaml`, skill guidance, EN/RU governance/planning-rules pages and the bilingual
  changelog reference page are inspected
- **THEN** each surfaces the changelog rule, sync does not manage `CHANGELOG.md` or `changelog/`, and existing history
  is not rewritten

#### Scenario: No new changelog generator, tool or gate is introduced

- **WHEN** gates, hooks, taskfiles, CI configuration and tool pins are inspected after this change
- **THEN** existing gates remain unchanged, no changelog generator, hook, task, CI check or tool pin is added, and
  changelog maintenance remains a documented convention with human-written entries

### Requirement: DevBase records an accurate initial unreleased changelog

DevBase itself MUST maintain `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` reflecting its implemented
foundation and current optional packs under `[Unreleased]`. It MUST NOT invent release tags, versions or dates, and
localized entries MUST stay equivalent in meaning and links.

#### Scenario: DevBase initial changelog reflects current capabilities without invented releases

- **WHEN** DevBase root changelog files are inspected
- **THEN** they link each other as chooser/switches, list the implemented foundation and optional packs under
  `[Unreleased]` with Keep a Changelog-style sections, and contain no invented release version or tag
