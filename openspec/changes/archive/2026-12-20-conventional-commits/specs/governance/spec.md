# Governance Specification (delta)

## Purpose

Adds the shared Conventional Commits 1.0.0 requirement for DevBase and consuming/generated projects while preserving
the existing governance, documentation, gate and operator-approval contracts.

## ADDED Requirements

### Requirement: Commits follow Conventional Commits 1.0.0

DevBase commits and commits in projects generated or run via DevBase MUST follow Conventional Commits 1.0.0 using
`<type>[optional scope]: <description>`. Descriptions MUST use concise English imperative mood; body and footer are
optional; breaking changes MUST use `!` and/or a `BREAKING CHANGE:` footer, and messages MUST NOT contain secrets. The
rule applies to subsequent commits without history rewriting, and commits require an explicit operator command.

#### Scenario: Commit header follows the conventional format

- **WHEN** a contributor or agent creates a subsequent commit in DevBase or in a project generated or run via DevBase
- **THEN** the commit header has `<type>[optional scope]: <description>` with an allowed type (`feat`, `fix`, `docs`,
  `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`) and an imperative English description, and a
  free-form message without a valid type and colon is corrected before committing

#### Scenario: Breaking changes are explicit

- **WHEN** a commit introduces a breaking change
- **THEN** its header uses the `!` marker before the colon and/or its footer includes `BREAKING CHANGE:` describing the
  break

#### Scenario: Commit content stays safe and operator-gated

- **WHEN** a commit message includes a body or footer or a commit is requested
- **THEN** the message contains no secrets and the commit is created only on an explicit operator command

#### Scenario: Existing history is not rewritten

- **WHEN** the rule is adopted in a repository with older nonconforming commits
- **THEN** existing commits remain unchanged and the rule applies only to commits created after adoption

### Requirement: Commit convention is documented and inherited without a new gate

DevBase MUST document the commit convention in `AGENTS.md`, `openspec/config.yaml`, `templates/planning-rules/commits.md`,
the governance and planning-rules explanations in English and Russian, and tests. Consuming projects MUST inherit the
rule by copying that copyable fragment or through generated-project agent instructions; sync MUST NOT need to manage
`AGENTS.md`, docs or `openspec/config.yaml`. The rule MUST stay a documented convention without a new required task,
hook, check or tool.

#### Scenario: DevBase documentation and tests state the rule

- **WHEN** the repository guidance, configuration, copyable fragments and bilingual explanations are inspected
- **THEN** each states the Conventional Commits 1.0.0 format, allowed types, breaking-change syntax, English
  imperative descriptions, secret prohibition and scope for DevBase and consuming/generated projects, and tests assert
  the rule and reject stale free-form or new-gate claims

#### Scenario: Consuming and generated projects inherit the rule

- **WHEN** a consuming project copies `templates/planning-rules/commits.md` into its own documentation or a generated
  project composes its `AGENTS.md` from bootstrap agent instructions
- **THEN** the inherited project receives the same Conventional Commits 1.0.0 rule without sync managing its
  `AGENTS.md`, docs or `openspec/config.yaml`

#### Scenario: No new required gate or tool is introduced

- **WHEN** hooks, tasks, CI configuration and tool pins are inspected after this change
- **THEN** existing gates remain unchanged, no Conventional Commits hook, task, CI check or commitlint-style tool is
  added, and the rule remains a documented convention with commits still requiring explicit operator approval
