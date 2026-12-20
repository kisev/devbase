# Change: Require a multilingual changelog in DevBase and generated projects

## Why

DevBase and the projects it generates or runs do not currently require changelog files. Users and maintainers cannot
see user-visible changes in a stable, localized place, and change history depends on commit messages alone. The
operator requires every project to have multilingual changelog files with a concrete discoverable layout: per-locale
files under `changelog/` plus a root language chooser, using Keep a Changelog-style sections and human-written entries
for user-visible changes.

## What Changes

- **Required changelog layout**: every DevBase and consuming/generated project keeps per-locale changelog files
  `changelog/en.md` and `changelog/ru.md` and a root `CHANGELOG.md` language chooser linking both, like
  `docs/README.md`. Each localized file carries explicit language-switch links. New locales add
  `changelog/<locale>.md` with language-switch links and a chooser entry.
- **Content convention**: changelog files use Keep a Changelog-style sections (`Unreleased`, version/date headings when
  released, and `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and require concise human-written entries for
  user-visible changes. Commit messages follow Conventional Commits 1.0.0, but changelog entries MUST NOT be
  auto-generated; no generator, tool, hook, CI check or new required gate is added.
- **DevBase initial changelog**: add accurate `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` describing the
  current foundation and settled optional packs under `[Unreleased]`, without inventing release tags or versions.
- **Inheritance**: add the copyable `templates/planning-rules/changelog.md` fragment and list it in the planning-rules
  README; extend `templates/agents/core.md`; add the initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md`
  to the bootstrap `_common` skeleton; mention maintenance in the common initial docs; document the rule in DevBase
  `AGENTS.md`, `openspec/config.yaml`, EN/RU governance and planning-rules pages, a bilingual changelog reference page,
  the root documentation indexes and `README.md`; align the DevBase skill package and references.
- **Tests**: cover the fragment, repository changelog files and language links, docs parity, skill guidance, bootstrap
  rendered common files and agent inheritance, and the absence of any new changelog generator, task, hook, CI check or
  tool pin.

## Out of Scope

- No automatic changelog generator, release automation, version bumping, new tool pin, hook, task, CI check or required
  gate; the rule stays a documented convention with human-written entries.
- No invented DevBase release tags or versions, and no release history rewrite.
- No edits to `openspec/specs/**`, other active changes, baseline pages (`docs/en/reference/baseline.md` and
  `docs/ru/reference/baseline.md`), `scripts/devbase.py`, `stacks/**`, `packs/**` or `core/**`; the final baseline
  worker records baseline evidence separately.
- No commit, archive, push or history operation is performed without an explicit operator command.

## Capabilities

### New Capabilities

- `changelog`: defines the multilingual changelog layout, Keep a Changelog-style maintenance convention, inheritance
  channel and no-new-gate boundary for DevBase and consuming/generated projects.

### Modified Capabilities

- None. Existing governance, planning-rules, profiles, gates, sync and toolchain requirements remain unchanged.

## Impact

- Owned by this change: `openspec/changes/multilingual-changelog/**`, root `CHANGELOG.md`, `changelog/en.md`,
  `changelog/ru.md`, `templates/planning-rules/changelog.md`, `templates/planning-rules/README.md`,
  `templates/agents/core.md`, `templates/bootstrap/_common/CHANGELOG.md`,
  `templates/bootstrap/_common/changelog/en.md`, `templates/bootstrap/_common/changelog/ru.md`,
  `templates/bootstrap/_common/docs/en/README.md`, `templates/bootstrap/_common/docs/ru/README.md`, `AGENTS.md`,
  `openspec/config.yaml`, `README.md`, `docs/README.md`, `docs/en/README.md`, `docs/ru/README.md`, EN/RU governance,
  planning-rules and bootstrap/skill reference pages, new `docs/en/reference/changelog.md` and
  `docs/ru/reference/changelog.md`, `skills/devbase/**` and the related offline test files.
- DevBase and consuming projects maintain user-visible changes in their localized changelog files; generated projects
  receive initial common skeleton changelog files and inherit the rule through composed `AGENTS.md`.
- Existing gates, hooks, tools, sync ownership, license policy and documentation language-switch requirements remain
  unchanged; sync does not manage `CHANGELOG.md` or `changelog/`.
