# Design

## Context

DevBase ships shared governance and planning rules as meta-specifications, copyable `templates/planning-rules/`
fragments, `AGENTS.md` rules and bilingual explanation pages. Sync does not manage `AGENTS.md`, docs or
`openspec/config.yaml`, so consuming projects inherit shared rules by reference and by copying fragments or composed
agent instructions. The operator added one shared rule: every future commit in DevBase and in projects generated or run
via DevBase must follow Conventional Commits 1.0.0.

## Decisions

### D1. Documented Conventional Commits 1.0.0 convention, not a new required gate

The rule is implemented as authoritative documentation and tests rather than a new hook, commit-msg script, lint
dependency, task or CI check. Commit headers use `<type>[optional scope]: <description>` with type `feat`, `fix`,
`docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`. Descriptions are concise English
imperative mood; body and footer are optional; breaking changes use `!` and/or a `BREAKING CHANGE:` footer; commit
messages never contain secrets. Commits remain operator-only actions and existing required gates stay unchanged.

**Why:** the operator requested a shared governance/planning rule, and the existing planning contract explicitly avoids
adding new required tools or gates without a separate decision. Documenting and testing the rule gives one canonical
definition without expanding the toolchain or blocking existing flows. It also preserves the existing ownership
boundary where sync does not manage agent or documentation files.

### D2. One copyable fragment is the canonical inherited-project rule

`templates/planning-rules/commits.md` contains the complete rule, format and examples for consuming and generated
projects. `templates/planning-rules/README.md` lists it, governance explanation pages link it, and planning-rules
explanation pages reference the fragment and the governance section. The separately updated bootstrap change inherits
the same rule through `templates/agents/**` generated-project agent composition; this change does not edit those paths.
DevBase's own `AGENTS.md` records the explicit rule for repository work and `openspec/config.yaml` carries the concise
authoring context.

**Why:** `templates/planning-rules/` is the established copyable channel for shared rules, and bootstrap composes
project `AGENTS.md` from agent templates later. One canonical fragment avoids divergent wording between DevBase and
consuming projects.

### D3. Applies to subsequent commits only; no history rewrite

The rule takes effect from adoption for commits created afterward. Existing nonconforming history stays untouched; this
change never rebases, amends, rewrites or filters history. Commit creation still requires an explicit operator command.

**Why:** rewriting shared history is destructive and outside a governance rule; the operator specified that the rule
applies to future commits.

### D4. Bilingual parity and test evidence

English and Russian governance pages add equivalent sections ("Commit conventions" / "Соглашение о коммитах") and
planning-rules pages cross-reference them and the copyable fragment. Language-switch links and identical fenced blocks
remain intact. `tests/test_planning_rules.py` asserts the rule, type list, breaking-change syntax, inheritance/fragment
references, operator-only commit rule, concrete no-new-gate/tool configuration evidence and negation-aware stale or
gate claims; shared docs-test integration in `tests/test_docs_examples.py` owns its matching docs assertions.

**Why:** localization parity is a repository requirement and executable doc tests keep the convention from drifting.

## Rejected alternatives

- **Gitmoji or free-form commit messages**: Gitmoji is an external emoji convention not requested by the operator,
  adds an interpretation burden and has no shared validation story; free-form messages cannot classify changes
  consistently across DevBase and consuming projects. Conventional Commits 1.0.0 is the operator's explicit rule.
- **Rewriting existing history to make old commits conform**: destructive, unnecessary for future compliance, and
  explicitly excluded by the operator; the rule applies to subsequent commits only.
- **Adding commitlint, a commit-msg hook, a task or a CI check**: adds a tool, license review, installation dependency
  and a new required gate/hook without an operator request; the existing gate contract must not be expanded by this
  documented convention.
- **Editing implementation scripts, stack templates, bootstrap templates/agents, baselines or other active changes**:
  outside this change's owned paths. Generated-project agent composition is updated separately by the bootstrap plan
  to inherit the same rule through the copyable fragment.
- **Duplicating full rule text in every page without a canonical fragment**: creates wording drift; the short
  governance/planning sections reference the canonical copyable fragment instead.

## Risks and mitigations

- **Drift between AGENTS.md, config, fragment and docs**: tests assert required tokens across all channels and compare
  EN/RU fenced blocks; the copyable fragment is the canonical rule text.
- **Accidental new gate or tool**: design, proposal, AGENTS.md and tests state the rule is a documented convention, not
  a new required hook/check/tool; no hook/task/CI/script files are edited.
- **History rewrite temptation**: proposal, design, AGENTS.md, fragment and docs state the rule applies to subsequent
  commits only and commits require explicit operator command.
- **Broken localization links**: planning-rules and governance links use relative paths validated by existing docs
  tests; language-switch links stay untouched.
