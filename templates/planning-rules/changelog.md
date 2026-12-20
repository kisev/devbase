# Multilingual changelog convention

This is the copyable changelog convention for DevBase and for consuming or generated projects. Copy it into the
project's `AGENTS.md` or OpenSpec workflow and keep the changelog files in the project. Sync does not manage
`CHANGELOG.md`, `changelog/`, `AGENTS.md`, docs or `openspec/config.yaml`, so the project owns these files once adopted.
Generated projects receive initial files from the DevBase bootstrap `_common` skeleton and inherit this rule through
composed `AGENTS.md`.

## Rule

Every project MUST maintain a multilingual changelog:

- **Layout** — keep per-locale files under the top-level `changelog/` directory: `changelog/en.md` and
  `changelog/ru.md`. Keep a root `CHANGELOG.md` language chooser that links both localized files (mirroring the
  `docs/README.md` chooser pattern).
- **Language switches** — every localized changelog file MUST include explicit language-switch links to the other
  locale files at the top.
- **New locales** — add `changelog/<locale>.md` with language-switch links to the existing locale files and add a link
  to it in the root `CHANGELOG.md` chooser. Keep all locale files equivalent in meaning and sections.
- **Sections** — use Keep a Changelog-style headings: `## [Unreleased]` for pending changes and
  `## [<version>] - YYYY-MM-DD` when a release is made, with `### Added`, `### Changed`, `### Fixed`, `### Removed` and
  `### Security` subsections as applicable. Keep section headings consistent across locales and localize the entries.
- **Human-written entries** — for each change with user-visible impact, add concise human-written entries under
  `## [Unreleased]`. Do not auto-generate changelog entries from commits.
- **Commit link** — commit messages follow [Conventional Commits 1.0.0](commits.md), but commit logs do not replace a
  curated changelog.
- **No new required gate** — this is a documented convention only. Do not add a changelog generator, release tool,
  hook, task, CI check, tool pin or new required gate; existing gates and history remain unchanged.
- **Secrets** — changelog entries and files MUST NOT contain secrets, tokens, credentials or private keys.

## Example entry

```markdown
## [Unreleased]

### Added

- Add the requested user-visible capability with a concise description.
```

When a release is made, keep the existing entries under a dated version heading instead of rewriting past releases:

```markdown
## [1.2.0] - 2026-12-20

### Fixed

- Describe the user-visible fix.
```

## Applying the rule in a consuming project

1. Copy this rule into the project's `AGENTS.md` and reference it from the project's OpenSpec workflow.
2. Ensure root `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` exist with language-switch links; a generated
   project already receives the initial files from the DevBase common skeleton.
3. Record adoption in the project's own OpenSpec change; intentional deviations use the existing deviation process.
4. Update the locale changelog files with human-written entries on each user-visible change and keep localized
   content in sync. Do not invent release tags or versions before a release exists.
