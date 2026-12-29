# @@PROJECT_NAME@@ documentation (English)

**Language:** English | [Русский](../ru/README.md)

This project is bootstrapped with DevBase.

The root Taskfile pins a full commit from `https://github.com/kisev/devbase.git` in `DEVBASE_COMMIT`.
Review the raw include URL and its checksum at that revision before adoption or updates.
Use `https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml`.

Replace the starter notes below as the project documentation grows.

## Getting started

- Review existing Git hooks before setup. Resolve conflicts first because prek can chain an existing hook
  and run a check twice. Run `mise install` and put the pinned tools on PATH.
- Run `task dev:setup` inside a Git repository for fresh adoption.
  On a clone, `task dev:setup` restores the revision in `taskfile.yml`.
  Only setup installs offline hooks with prek. No local DevBase checkout is required.
- The renderer provides `.pre-commit-config.yaml`. Commit it alongside `taskfile.yml`, `mise.toml`
  and `.github/workflows/ci.yml`. The project owns these files. Reconcile hook changes manually on upgrades.
- Preview defaults with `task dev:sync -- --dry-run`. Run `task dev:sync` to refresh committed settings.
  Reconcile customizations in `git diff`, then run `task dev:check`. Use
  `task full` as the mandatory merge gate.

## Commit convention

Every commit in this project follows Conventional Commits 1.0.0:

`<type>[optional scope]: <description>`

- Type: one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Optional scope: write it in parentheses, for example `feat(sync): ...`.
- Description: concise, imperative English (for example `add`, not `added`), with no trailing period.
- Optional body and footer(s): separate them from the description with a blank line.
- Breaking changes: mark them with `!` after the type or scope before the colon and/or a `BREAKING CHANGE:` footer.
- Secrets and history: commit messages must not contain secrets, tokens or credentials; never rewrite existing
  history (no history rewriting).
- The rule is a documented convention only, not a new required gate, hook or tool; create commits only on an explicit
  operator command.

## Changelog

Keep user-visible changes in the multilingual changelog: `changelog/en.md` and `changelog/ru.md`, with the root
`CHANGELOG.md` chooser linking both and language-switch links between locale files. Use Keep a Changelog-style
sections (`Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and add a
concise human-written entry on each user-visible change. New locales add `changelog/<locale>.md` with language-switch
links. Commit messages follow Conventional Commits 1.0.0, but changelog entries are human-written; no automatic
generator, tool or new required gate is used.

## Tutorials

- Add onboarding walkthroughs here.

## How-to guides

- Add task-focused guides here.

## Reference

- Add exact configuration, command and API references here.

## Explanation

- Add architecture and decision records here.
