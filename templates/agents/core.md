# DevBase core agent rules

Project: `@@PROJECT_NAME@@`. DevBase is attached through a remote GitHub Taskfile include
(`https://github.com/kisev/devbase.git`, default ref `main`); no local DevBase checkout is required.

- Use OpenSpec for every behavior change: keep proposal, delta specs, design (for shared behavior), tasks and
  validation in `openspec/`; run `openspec validate --all` before marking work done. Before archive, run the advisory
  `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts check, fix CRITICAL findings and record the
  result; verify complements tests, `task fast`, `task pre-push`, `task full` and `openspec validate --all`, and never
  authorizes commit or archive without an explicit operator command.
- Follow the planning rules: declare owned paths, dependencies, contract or interface changes, acceptance tests and
  serialization points for every task. Keep tasks vertical and independently mergeable; parallel tasks must have
  disjoint write sets.
- Write OpenSpec artifacts, code, comments and commit messages in English. Never write secrets, tokens, credentials or
  private keys into files, fixtures, examples, logs or commits; secrets belong only in environment variables and must
  never be printed into chat.
- Keep `fast`, `pre-push` and `full` verification tiers intact. `full` is the mandatory merge gate; never weaken, drop
  or bypass a required check. Map every selected component check under `[profile_checks]` to a task in `full`, and run
  `task full` before merge-ready work is declared complete.
- Keep hooks deterministic, file-scoped and offline. Do not add generative LLM/OCR review or network fetches to commit
  hooks; review belongs to a separate stage.
- The optional MIT template uses the holder and year in `[license]`. Verify the actual project license
  independently. Run the offline advisory report `core.license-policy` in `pre-push`/`full` only, never
  `fast` or commit hooks. Report findings and missing coverage without blocking merge or release.
  Keep required checks intact. Do not duplicate the audit.
- Review the Task include and its checksum. Reconcile existing Git hooks first. Installing prek over another
  hook can chain it and run checks twice. Never force installation.
  Run `task dev:setup -- --target-commit <full-sha>` for fresh adoption. On a clone, `task dev:setup` restores the
  locked revision. Only setup installs hooks with prek. Sync creates `.pre-commit-config.yaml` when missing.
  Track this file in Git. Reconcile selected hooks manually on upgrades and preserve project checks.
  Preview updates with `task dev:sync -- --target-commit <full-sha> --dry-run`. Omit `--dry-run` after review.
  Verify drift, content fingerprint and gates with `task dev:check`. Do not hand-edit managed files
  (`.devbase/manifest.json`, `LICENSE`, stack-managed config files, managed `.github/workflows/devbase-*.yml` and
  `.github/actions/devbase-setup/action.yml`); update DevBase or project configuration and sync.
- Keep project-owned files under project ownership: `.devbase/config.toml`, `.devbase/gates.toml`,
  root `taskfile.yml`, `.pre-commit-config.yaml`, `mise.toml`, tests, docs,
  `CHANGELOG.md`, `changelog/`, `AGENTS.md`, `README.md` and the CI caller `.github/workflows/ci.yml`. Sync preserves
  existing project files. Managed templates, checks and workflows come from the remote Task include or a
  temporary setup fetch.
- Follow Conventional Commits 1.0.0 for every commit in DevBase and in projects generated or launched via DevBase:
  - Header: `<type>[optional scope]: <description>`.
  - Type: one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
  - Optional scope: write it in parentheses, for example `feat(sync): ...`.
  - Description: concise, imperative English (for example `add`, not `added`), with no trailing period.
  - Optional body and footer(s): separate them from the description with a blank line.
  - Breaking changes: mark them with `!` after the type or scope before the colon and/or a `BREAKING CHANGE:` footer.
  - Secrets and history: commit messages must not contain secrets, tokens or credentials; never rewrite existing
    history (no history rewriting).
  - This is a documented convention only, not a new required gate, hook, tool or commit automation: do not add
    commitlint, and create commits only on an explicit operator command.
- Maintain the multilingual changelog: keep `changelog/en.md` and `changelog/ru.md` with language-switch links and the
  root `CHANGELOG.md` language chooser linking both. Add new locales as `changelog/<locale>.md` with language-switch
  links and update the chooser. Use Keep a Changelog-style sections (`Unreleased`, version/date when released,
  `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and write concise human-written entries for user-visible changes.
  Commit messages follow Conventional Commits 1.0.0, but changelog updates are human-written: no automatic
  generator, tool, hook, check or new required gate is added.
