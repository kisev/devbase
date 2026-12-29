# How projects adopt DevBase

**Language:** English | [Русский](../../ru/explanation/governance.md)

DevBase maintains shared behavior as meta-specifications in `openspec/specs/`. A consuming project
references the applicable capabilities from its own OpenSpec change. Record the reviewed public
repository, exact commit and include checksum in the project Taskfile. Document the selected checks,
the existing merge requirements and only the project-specific decisions in the change.

## Review deviations

For each deviation name the shared requirement, reason, replacement behavior and evidence.
Include exclusions, project-owned tasks, CI bindings and intended license inventory coverage.
Keep all pre-adoption checks visible. In a project using `core.gates`, `task full` must cover
every selected required check. A selected license report runs in `pre-push` and `full` only.
Warn on missing inventory or potential conflicts. Required security scans and tests remain blocking.

Review the license and intended use of each proposed tool separately. Verify a permissive license,
exact mise backend and version, clean installation and binary startup. Record commands, exit codes,
timings, skipped checks and reasons in the [baseline](../reference/baseline.md).
A successful audit does not establish that a tool qualifies for inclusion.

## Approve a change

Follow [planning rules](planning-rules.md) and obtain explicit agreement before changing scope.
Review [the update](../how-to/update-base.md) in an independent clone, including the actual Git diff
and new paths. Validate the required gates against the final inputs. DevBase requires `task full` and
`openspec validate --all`. Before archiving, run advisory `openspec-verify-change` (`opsx verify`),
fix CRITICAL findings and record the result. If missing, use `openspec config profile` and
`openspec update`. Verification grants no permission to sync specifications, archive or commit.
Each operation needs explicit approval.

The optional English [DevBase skill](../reference/skill.md) lives in `skills/devbase/`.
Installing it through `npx skills` requires a separate operator request. Projects maintain their
own agent instructions, documentation and `openspec/config.yaml`.

## Commit conventions

Every subsequent commit in DevBase and in projects generated or run via DevBase follows Conventional Commits 1.0.0.

- Format: `<type>[optional scope]: <description>`.
- Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`.
- Use a concise imperative English description, with optional body and footer.
- Use `!` and/or a `BREAKING CHANGE:` footer for breaking changes.
- Include no secrets.

The rule applies from adoption to subsequent commits only. Existing history is never rewritten, and commits still
require an explicit operator command.

It is a documented convention, not a new required task, hook, CI check or tool. Existing gates remain unchanged.

Consuming projects copy the canonical rule from
[commits.md](../../../templates/planning-rules/commits.md) into their own `AGENTS.md` or OpenSpec workflow; generated
projects receive the same rule through composed agent instructions. Sync does not manage `AGENTS.md`, docs or
`openspec/config.yaml`, so this copyable fragment is the inheritance channel, just as with the advisory verify guidance.

## Multilingual changelogs

Every project in DevBase, consuming repositories and projects generated or run via DevBase keeps a multilingual
changelog:

- per-locale `changelog/en.md` and `changelog/ru.md` with language-switch links.
- a root `CHANGELOG.md` language chooser linking both (like `docs/README.md`).
- for each new locale, `changelog/<locale>.md` with language-switch links and a chooser entry.

Changelog files use Keep a Changelog-style sections: `Unreleased`, version/date when released, `Added`, `Changed`,
`Fixed`, `Removed` and `Security`.

Entries for user-visible changes are concise and human-written. Commit messages follow Conventional Commits 1.0.0, but
changelog entries are never auto-generated.

The changelog rule adds no automatic generator, tool, hook, task, CI check or new required gate. Existing history is
not rewritten.

Consuming projects copy the canonical rule from
[changelog.md](../../../templates/planning-rules/changelog.md) into their own `AGENTS.md` or OpenSpec workflow. Generated
projects receive initial `CHANGELOG.md`, `changelog/en.md` and `changelog/ru.md` from the bootstrap `_common` skeleton
and inherit the rule through composed agent instructions.

Sync does not manage `CHANGELOG.md` or `changelog/`.

DevBase released the foundation and optional packs in `0.1.0`. Keep future changes under `Unreleased` without
invented release tags or versions. See [Changelog](../reference/changelog.md).

## Local OpenSpec skills

From the DevBase root, review local edits before using `--force` to regenerate the project skills.
Git ignores `.agents/` and the eight generated Claude aliases. The command leaves global configuration intact.

```bash
mise exec npm:@fission-ai/openspec@2.4.2 -- openspec init --force --scope project --tools opencode,codex,claude
```

## Readiness gate for separate `vibe` adoption

Keep `vibe`, `gitlaw`, `skills` and other consumers unchanged during DevBase work.
Before separate adoption in `vibe`, require a green DevBase baseline with clean tool starts, offline
checks, source verification, native hook tests and read-only CI. Its own OpenSpec change must reference
the exact version and record selection, preserved checks and deviations. Compare before and after
`task dev:measure` results for adopted tiers. Require independent regression results and authorization
before changing live pins. Historical archive order remains `devbase-foundation`, `license-policy`,
`base-source`.
