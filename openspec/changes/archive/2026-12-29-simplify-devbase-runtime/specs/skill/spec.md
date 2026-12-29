# Spec Delta

## MODIFIED Requirements

### Requirement: Skill integrates with docs tooling, bilingual docs, README and AGENTS

Implementation MUST add equivalent EN/RU skill docs with language-switch links and identical fenced examples, link
them from docs indexes, keep `README.md` a short entrypoint mentioning `skills/devbase/SKILL.md` and `npx skills`, and
update `AGENTS.md`. The `docs.mdformat` full check and staged hook MUST exclude `skills/**` so mdformat 1.0.0/Python
3.12 preserves frontmatter, while markdownlint and all gates stay intact with no new tool pins.

#### Scenario: Bilingual docs and links resolve

- **WHEN** `tests/test_docs_examples.py` checks docs and indexes
- **THEN** `docs/en/reference/skill.md` and `docs/ru/reference/skill.md` exist with language-switch links, equivalent
  fenced blocks, required skill/`npx skills`/operator-boundary/Conventional Commits 1.0.0 needles (types, optional
  scope, English imperative, `!`/`BREAKING CHANGE:`, no secrets/no history rewrite), resolving local links and matching
  index links

#### Scenario: Docs formatter preserves skill frontmatter

- **WHEN** docs tooling and generated DevBase dogfooding outputs are inspected
- **THEN** `stacks/docs/checks.toml` full mdformat command and the delivered pre-commit job both exclude
  `skills/**`, `stacks/docs/README.md` documents it, markdownlint still validates Markdown, and the change
  preserves required gates

### Requirement: Independent evidence precedes pin promotion

The skill MUST require independent regression results and authorization before
advancing the live manifest or CI pins. It MUST explain safe WIP transfer and writable ignored paths. It MUST
cover identifying existing hooks, reviewing their removal and testing that each migrated check runs once.

#### Scenario: Pending regression

- **WHEN** any owner has an unresolved result despite a successful dry run
- **THEN** the update stays in an independent clone and live pins remain frozen
