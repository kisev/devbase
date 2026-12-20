# Change: Adopt Conventional Commits 1.0.0 as a shared commit convention

## Why

DevBase and the projects it generates or runs currently state only that commit messages are in English. There is no
shared commit message contract, so history quality and change classification depend on each contributor. The operator
added a shared rule that every future DevBase commit and every commit in projects generated or run via DevBase must
follow Conventional Commits 1.0.0, without rewriting existing history and without adding a new required gate.

## What Changes

- **Shared Conventional Commits 1.0.0 rule**: commit headers use `<type>[optional scope]: <description>` with type
  `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`; descriptions are
  concise English imperative mood; body and footer are optional; breaking changes use `!` and/or a
  `BREAKING CHANGE:` footer; commit messages contain no secrets.
- **Scope and timing**: the rule applies to DevBase and to consuming/generated projects from adoption onward for
  subsequent commits only; existing history is never rewritten, and commits are still made only on explicit operator
  command.
- **Copyable inheritance fragment**: add `templates/planning-rules/commits.md` with the full rule for consuming and
  generated projects, referenced by `templates/planning-rules/README.md`; the separately planned bootstrap change
  inherits the same rule through generated-project agent instructions.
- **DevBase repository documentation and configuration**: record the rule in `AGENTS.md` and `openspec/config.yaml`,
  and add equivalent "Commit conventions" / "Соглашение о коммитах" sections plus cross-references to the English and
  Russian governance and planning-rules explanation pages, preserving language-switch links and identical fenced blocks.
- **Tests**: extend `tests/test_planning_rules.py` and `tests/test_docs_examples.py` to assert the rule in `AGENTS.md`,
  config, the copyable fragment and both localized docs, plus the absence of stale free-form or gate claims.

## Out of Scope

- No new hooks, commit-msg checks, commitlint tooling, task, CI check or required gate; this remains a documented
  governance/planning convention.
- No git history rewrite of existing nonconforming commits; the rule applies to subsequent commits only.
- No edits to implementation scripts, `stacks/**`, packages, `templates/agents/**`, `templates/bootstrap/**`,
  baselines, other active changes or existing `openspec/specs/**`; bootstrap agent composition inherits this rule
  through its own separately updated plan.
- No commit, archive, push or repository history operation is performed by this change without an explicit operator
  command.

## Capabilities

### New Capabilities

- None. The rule extends the existing `governance` capability.

### Modified Capabilities

- `governance`: adds a requirement that DevBase and consuming/generated projects follow Conventional Commits 1.0.0 for
  subsequent commits and that DevBase documents and ships the rule as copyable guidance without adding a required gate.

## Impact

- Owned by this change: `openspec/changes/conventional-commits/**`, the canonical fragment
  `templates/planning-rules/commits.md` and `templates/planning-rules/README.md`, `AGENTS.md`,
  `openspec/config.yaml`, `docs/en/explanation/governance.md`, `docs/ru/explanation/governance.md`, the commit-rule
  sections and cross-references in `docs/en/explanation/planning-rules.md` and
  `docs/ru/explanation/planning-rules.md`, and `tests/test_planning_rules.py`.
- Docs indexes, README, skill reference pages, bootstrap pages and other documentation pages remain owned by their
  respective changes and only reference the rule; `tests/test_docs_examples.py` is shared docs-test integration owned
  outside this change, which records the needed assertions for it.
- DevBase contributors and agents follow the rule for all subsequent commits; consuming projects copy the fragment into
  their own `AGENTS.md`/OpenSpec workflow, and generated projects inherit it through their composed `AGENTS.md` when the
  bootstrap plan lands.
- Existing gates, hooks, tools and sync ownership remain unchanged; sync does not manage `AGENTS.md`, docs or
  `openspec/config.yaml`.
