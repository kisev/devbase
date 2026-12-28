# @@PROJECT_NAME@@ documentation (English)

**Language:** English | [Русский](../ru/README.md)

This project is bootstrapped with DevBase.

DevBase is attached through remote GitHub includes from `https://github.com/kisev/devbase.git` on the `main` ref by
default. Match the release tag or full commit SHA in both entrypoints. For a SHA use
`https://raw.githubusercontent.com/kisev/devbase/<SHA>/remote/taskfile.yml` in Task.

Replace the starter notes below as the project documentation grows.

## Getting started

- Project-owned files such as `taskfile.yml`, `lefthook.yml`, `mise.toml`, tests, docs and
  `.github/workflows/ci.yml` stay under project ownership.
- Run `task dev:setup -- --target-commit <full-sha>` inside a Git repository for fresh adoption. This
  installs the offline hooks and prepares the external runtime. On a clone, it restores the commit
  recorded in `.devbase/manifest.json`. No local DevBase checkout is required.
- Use `task dev:sync` for updates, `task dev:check` to verify drift and `task full` as the mandatory merge gate.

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
