# Spec Delta

## MODIFIED Requirements

### Requirement: Skill is verified offline and evidenced in both baselines

DevBase MUST maintain offline pytest tests for the skill and docs tooling. Both baseline pages MUST record
commands, exit codes and durations for actual runs and advisory verify results. Tests, task fast,
task pre-push, task full and openspec validate --all remain required subject to self-hosted local
coverage in gates after 0.3.0. Commit and archive require explicit approval.

#### Scenario: Offline skill tests prove the contract

- **WHEN** `uv run --locked --offline pytest tests/test_devbase_skill.py` runs
- **THEN** it passes without network/`npx` and validates discovery, frontmatter, English skill/references, content
  needles, permission/safety phrases, stale-claim absence, secret/placeholder absence and docs tooling exclusion

#### Scenario: Baselines record executed evidence

- **WHEN** the change is ready for archive review
- **THEN** both `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` have equivalent evidence for the
  skill tests, docs lint/format, `task dev:sync -- --dry-run`, `task dev:check`, gates, `task fast`, `task pre-push`,
  `task full`, full unit suite and `openspec validate --all`, with no failed command hidden
- **AND** covered tiers are labelled with the covering run and have no invented exit code or duration
- **AND** diagnostic measurement is reported when explicitly run or separately required

#### Scenario: Measurement is not a routine second run

- **WHEN** a contributor needs evidence for the DevBase skill on an unchanged verified candidate
- **THEN** the contributor uses the existing command results without invoking dev:measure solely to time them
- **AND** a separately required measurement, consumer verification or CI job remains required
