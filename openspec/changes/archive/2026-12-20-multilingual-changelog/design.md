# Design

## Context

DevBase ships shared governance and planning conventions as meta-specification changes, copyable
`templates/planning-rules/` fragments, DevBase guidance and bilingual docs, the English skill package and bootstrap
templates that render new projects with composed `AGENTS.md`. The operator added a shared requirement that every
project has changelog files, and they must be multilingual, with a concrete layout and maintenance convention. Sync
does not manage root docs, `AGENTS.md` or changelog files, so inheritance relies on copyable fragments, composed
agent rules and the bootstrap common skeleton.

## Decisions

### D1. Per-locale changelog directory plus root chooser

Each project keeps `changelog/en.md` and `changelog/ru.md` under a top-level `changelog/` directory and a root
`CHANGELOG.md` language chooser that links both, mirroring the `docs/README.md` chooser pattern. Every localized
changelog file contains an explicit language-switch line linking the other locale files. Adding a locale means
creating `changelog/<locale>.md` with language-switch links and adding a link in the root `CHANGELOG.md` chooser.

**Why:** the chooser gives one discoverable top-level entry point while localization stays symmetric and extensible;
localized files can carry their own language switches without duplicating content into a single monolithic file.

### D2. Keep a Changelog-style sections with human-written entries

Changelog files use `## [Unreleased]` and, when released, `## [<version>] - YYYY-MM-DD` headings with Keep a
Changelog-style subsections `Added`, `Changed`, `Fixed`, `Removed` and `Security`. Section headings stay canonical in
English across locales so sections stay aligned; prose and entries are localized. For changes with user-visible
impact, authors add concise human-written entries under `Unreleased`. Commit messages follow Conventional Commits
1.0.0, and the changelog convention links to that rule, but changelog entries are human-written and are never
auto-generated.

**Why:** Keep a Changelog is familiar, explicit about released versus unreleased content and makes multilingual
maintenance straightforward. Human-written, user-visible entries are readable and honest; commit logs are not a
substitute for a curated changelog.

### D3. No generator, tool or new required gate

The rule is implemented as documentation, copyable fragments, agent/bootstrap guidance and offline tests. No changelog
generator, version tool, hook, task, CI check or required gate is added; commits and releases remain
operator-command actions, existing gates stay unchanged and existing history is not rewritten.

**Why:** the operator requested a documented convention, and the planning contract avoids expanding the toolchain or
required gates without a separate decision. Human-written entries do not need automation.

### D4. Inheritance through planning fragment, bootstrap common skeleton and core agent rules

`templates/planning-rules/changelog.md` is the canonical copyable rule for consuming projects.
`templates/bootstrap/_common/` ships initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` plus maintenance
notes in the initial bilingual docs, while `templates/agents/core.md` requires generated projects to maintain the
files and inherit the rule through composed `AGENTS.md`. The DevBase skill package documents the same convention.
DevBase's own `AGENTS.md`, `openspec/config.yaml`, governance/planning pages and reference page carry the rule.

**Why:** these are the established inheritance channels: copyable fragments for consuming projects, the common
bootstrap skeleton and composed agent instructions for generated projects, and skill guidance for agents reviewing
those projects. One canonical rule avoids wording drift.

### D5. DevBase initial changelog is truthful and unreleased

DevBase adds `changelog/en.md`, `changelog/ru.md` and root `CHANGELOG.md` with accurate entries summarizing the
foundation and current optional packs under `[Unreleased]`. No release version, release date or tag is invented.

**Why:** the repository has no settled release tags yet; recording current capabilities under `Unreleased` follows
Keep a Changelog and avoids false history.

### D6. Bilingual parity and executable doc tests

English and Russian governance and planning-rules pages add equivalent changelog sections and links; a new bilingual
`docs/en/reference/changelog.md` and `docs/ru/reference/changelog.md` reference documents the layout and maintenance
rule; indexes, root `README.md`, bootstrap/skill reference pages and language-switch links stay in sync. Offline tests
assert the root changelog files, chooser links, language switches, copyable fragment, agent/skill/bootstrap
inheritance, section names, no generated tags and the absence of new changelog gates or tools.

**Why:** localization parity is a repository requirement and doc tests keep conventions from drifting.

## Rejected alternatives

- **A single root `CHANGELOG.md` with all languages inline**: fails the per-locale file convention, grows unwieldy and
  makes language switching harder; the chooser plus per-locale files matches the docs pattern.
- **Localized section headings**: would make cross-locale structure harder to compare and test; canonical English
  Keep a Changelog headings keep sections aligned while prose is translated.
- **Automatic changelog generator or release automation**: adds a tool pin, license review, installation dependency
  and possible new gate without an operator request; human-written entries are required.
- **Adding a required changelog check, hook or task**: expands gates without a separate decision; the rule stays a
  documented convention.
- **Inventing a `1.0.0` DevBase release**: inaccurate because no release tag exists; current capabilities belong under
  `Unreleased`.
- **Editing spec files, baselines, scripts or stacks**: outside this change's ownership; baseline evidence belongs to
  the final baseline worker and behavior scripts/stacks stay untouched.

## Risks and mitigations

- **Drift between fragment, DevBase guidance, docs, skill and templates**: tests assert required tokens across all
  channels and compare EN/RU fenced blocks and links; the fragment is canonical.
- **Accidental new generator or gate**: proposal, design, fragment, AGENTS.md, docs and tests explicitly forbid a new
  generator/tool/gate; config/hook/task/tool files are inspected by tests.
- **Broken language switches or chooser links**: tests check language-switch links and local links; new docs page is
  added to both indexes and `LOCALIZED_PAGES`.
- **Bootstrap destination-list/snapshot tests break**: every bootstrap test destination set is updated for the three
  new common files and rendered-files equality asserts include them.
- **False release history**: DevBase changelog uses only `[Unreleased]` and no invented tags/versions.
