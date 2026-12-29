# DevBase skill

**Language:** English | [Русский](../../ru/reference/skill.md)

DevBase ships an English, discoverable skill package at `skills/devbase/SKILL.md`. It guides agents that adopt, sync,
check or review DevBase projects and the settled optional packs. The package is guidance only: it is not a profile,
component, sync destination, tool pin or required gate, and `task dev:sync` never copies skill files into consuming
projects.

## Package layout and discovery

```text
skills/devbase/SKILL.md
skills/devbase/references/foundation.md
skills/devbase/references/optional-packs.md
```

- `skills/devbase/SKILL.md` starts with valid YAML frontmatter containing `name: devbase` and one non-empty
  `description` matching the package directory. Its English body covers when to use the skill, the workflow, the
  current foundation, settled optional packs, Conventional Commits 1.0.0, the multilingual changelog rule and safety
  boundaries.
- Optional English references `skills/devbase/references/foundation.md` and
  `skills/devbase/references/optional-packs.md` expand the current foundation contract and settled optional packs.
  Both are linked from `SKILL.md` and follow the same secret and placeholder rules.
- `npx skills` discovers or installs the package from the DevBase repository only as an explicit operator action with
  explicit operator permission. No test, hook or agent step runs `npx skills`, no consuming repository (`vibe`,
  `gitlaw`, `skills` or others) is modified directly, and sync never copies skill files into projects. Offline tests
  validate the path, frontmatter, references and content without invoking `npx` or the network.

## Using the skill

Use the skill to review the [Taskfile selection](config.md), native settings and [optional tiers](gates.md).
Record project-specific requirements and deviations in OpenSpec. Existing pins may still use the
[legacy manifest](manifest.md). Work in an independent clone when updating them. Transfer only
reviewed changes and check writable ignored paths. Review existing Git hooks before replacing anything
and verify each migrated check runs once.

With authorization, run `task dev:setup` for missing defaults or preview an explicit refresh with
`task dev:sync -- --dry-run`. Review new paths and the Git diff after sync. Commit customizations
only with permission. Another explicit sync may offer the same defaults. Require independent results
before promoting Taskfile or CI pins. See [Update the base](../how-to/update-base.md).

## Conventional Commits 1.0.0

Every future commit in DevBase and in projects generated or launched via DevBase MUST follow Conventional Commits
1.0.0. Use a type (`feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`),
an optional scope and a concise English imperative summary; mark breaking changes with `!` and/or a `BREAKING CHANGE:`
footer. Commit messages, files, fixtures, examples and history must contain no secrets, and there is no history rewrite
(amend, rebase or force-push) without explicit operator permission. The rule is documented in
`templates/planning-rules/commits.md` as a convention with no commit-msg hook, validator or CI gate, and commits remain
explicit-operator-command only.

```text
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

```text
feat(skill): document DevBase package discovery
fix: reject unresolved placeholders before render
docs(skill): explain skill package discovery

feat(api)!: remove legacy flag

BREAKING CHANGE: configuration key renamed
```

## Multilingual changelog

Every project generated or run via DevBase maintains `changelog/en.md` and `changelog/ru.md` with language-switch links
and a root `CHANGELOG.md` language chooser linking both; new locales add `changelog/<locale>.md` with language-switch
links and a chooser entry. Changelog entries use Keep a Changelog-style sections (`Unreleased`, version/date when
released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and are concise, human-written entries for user-visible
changes. Commit messages follow Conventional Commits 1.0.0, but changelog entries are never auto-generated. The
canonical rule is `templates/planning-rules/changelog.md`; generated projects receive initial `CHANGELOG.md`,
`changelog/en.md` and `changelog/ru.md` files from the bootstrap `_common` skeleton and inherit the rule through
composed `AGENTS.md` core rules. The convention adds no automatic changelog generator, release tool, hook, task, CI
gate, tool pin or new required gate, does not rewrite history, and leaves sync not managing `CHANGELOG.md` or
`changelog/`.

## Operator permissions and safety boundaries

The skill guides agents and contains no instruction to mutate anything autonomously. Ask the operator for explicit
permission before running any mutating command, including `task dev:setup`, `task dev:sync`,
`scripts/bootstrap.py render` or `--force`, `npx skills` installation, git commit, push or tag, or OpenSpec archive.

- Do not modify consuming repositories such as `vibe`, `gitlaw`, `skills` or others from DevBase.
- Do not write secrets, credentials or private keys into files, fixtures, examples, logs or commits; keep secrets only
  in environment variables and never print them.
- Do not weaken, drop or bypass gates, required checks or the mandatory `full` merge gate, and do not add hook-time
  base fetches or generative LLM/OCR review to hooks or offline tests; hooks run offline against local config and
  tests stay network-free.
- Keep tests, fixtures and verification offline, deterministic and free of secrets; inspect the current repository
  state instead of assuming planned optional artifacts exist.

## Offline verification

Run targeted tests during iteration. Run required gates once on final inputs and reuse the
baseline in Verify and review while the tree, synced revision and environment match.
Rerun affected checks after changes, failures or gaps in evidence. Use `dev:measure` for
diagnostics only. Keep the actual `full` result as merge evidence.

For DevBase itself, apply the [local coverage rule](gates.md#local-verification-in-devbase).
The list below shows the available commands. Run a shorter tier separately when its wrapper changes
or equivalent execution is uncertain. Consumer and hosted checks keep their own requirements.

`tests/test_devbase_skill.py` validates the skill package offline with the standard library: path, frontmatter,
English content, references, content needles, operator boundaries, Conventional Commits 1.0.0 and multilingual
changelog needles, stale-claim absence and docs tooling exclusion. `tests/test_docs_examples.py` checks the localized
docs, links, language switches and identical fenced blocks. The docs `mdformat` full check and staged hook exclude
`skills/**` so mdformat 1.0.0 on Python 3.12 preserves YAML frontmatter, while markdownlint still validates the Markdown
and all gates stay intact. No test invokes `npx` or the network.

Prepare the development dependencies with `uv sync --locked` before going offline.

```bash
uv run --locked --offline pytest tests/test_devbase_skill.py
uv run --locked --offline pytest tests/test_docs_examples.py
task fast
task pre-push
task full
openspec validate --all
```
