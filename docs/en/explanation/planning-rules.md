# Planning rules

**Language:** English | [Русский](../../ru/explanation/planning-rules.md)

DevBase ships OpenSpec authoring rules as copyable fragments under
[`templates/planning-rules/`](../../../templates/planning-rules/). They make a change decomposable into small,
independently mergeable tasks and safe for parallel implementation.

Every task in `openspec/changes/<change>/tasks.md` MUST declare:

- **Owned paths** — concrete files or narrow globs the task may write; parallel tasks need disjoint write sets and a
  path has one owner.
- **Dependencies** — task IDs that must land first, or `none`; dependencies are acyclic.
- **Contract** — interface/contract changes (or the existing contract relied on), with producer and consumer tasks.
- **Acceptance tests** — concrete test targets and the verification commands for the slice.
- **Serialization points** — shared or generated files (CLI registries, manifests, schemas, generated artifacts) with a
  single owning task or explicit ordering.
- **Verification** — the commands that must pass for the task to be complete.

Tasks are **vertical, independently mergeable slices**, not horizontal layers. Ceremony is proportionate: a small local
fix may use a minimal record stating changed paths and verification (plus `skip_specs: true` with a reason when no
observable spec behavior changed), while a shared behavior change requires full proposal, delta specs, design review
and all planning fields. Overrides and deviations from shared behavior are recorded in the project's OpenSpec change.

Closeout includes the advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts review alongside
`openspec validate --all` and operator review. Before archiving, run the verify skill, fix CRITICAL findings and record
the result in the change or closeout record. Verify is advisory only, not a required task gate or CI step: `task full`
and `openspec validate --all` remain mandatory, and verify never authorizes commit or archive without the operator. If
the skill is missing, enable it with `openspec config profile` and `openspec update`. The copyable fragments in
`templates/planning-rules/`, together with `AGENTS.md` and the governance docs, are the inherited-project channel for
this guidance because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`.

Commit messages in DevBase and in consuming, generated or run-via-DevBase projects follow Conventional Commits 1.0.0
using the header `<type>[optional scope]: <description>` with type `feat`, `fix`, `docs`, `style`, `refactor`, `perf`,
`test`, `build`, `ci`, `chore` or `revert`; descriptions use concise imperative English, body and footer are optional,
breaking changes use `!` and/or a `BREAKING CHANGE:` footer, and commit messages contain no secrets. See
[Commit conventions](governance.md#commit-conventions) and the copyable
[commits.md](../../../templates/planning-rules/commits.md) fragment. The rule applies to subsequent commits only
without rewriting history, keeps commits operator-command only, and adds no new required gate, hook or tool.

Every project also maintains a multilingual changelog with `changelog/en.md` and `changelog/ru.md`, a root
`CHANGELOG.md` language chooser linking both, language-switch links and new locales as `changelog/<locale>.md` with
language-switch links. Use Keep a Changelog-style sections (`Unreleased`, version/date when released, `Added`,
`Changed`, `Fixed`, `Removed`, `Security`) and concise human-written entries for user-visible changes; commit messages
follow Conventional Commits 1.0.0, but entries are never auto-generated. See
[Multilingual changelogs](governance.md#multilingual-changelogs) and the copyable
[changelog.md](../../../templates/planning-rules/changelog.md) fragment. The rule adds no automatic generator, tool,
hook, task, CI check or new required gate, and existing history is not rewritten. Sync does not manage `CHANGELOG.md`
or `changelog/`.

Copy the fragments directly:

- [task-record.fragment.md](../../../templates/planning-rules/task-record.fragment.md) — one task record.
- [change-record.fragment.md](../../../templates/planning-rules/change-record.fragment.md) — change-level planning
  summary.
- [commits.md](../../../templates/planning-rules/commits.md) — Conventional Commits 1.0.0 rule for DevBase and inherited
  projects.
- [changelog.md](../../../templates/planning-rules/changelog.md) — multilingual changelog rule for DevBase and
  inherited projects.

A complete valid example lives in
[`templates/examples/example-change/`](../../../templates/examples/example-change/); `tests/test_planning_rules.py` checks
that all fields are present and that copying it into a temporary OpenSpec project passes `openspec validate --all`.
