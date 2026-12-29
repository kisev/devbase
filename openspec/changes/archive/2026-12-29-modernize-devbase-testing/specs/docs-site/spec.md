# Spec Delta

## MODIFIED Requirements

### Requirement: Offline tests and baseline evidence prove the docs-site template

`tests/test_bootstrap_docs_site.py` MUST use pytest to check offline standard-library rendering and assert
contracts without `npm install`/`npm ci`, network requests, Pages deployment or secrets. Tests MUST enforce the
120-character non-JSON template line limit, double-quoted copyright rendering with an apostrophe holder, the fresh-render
quick-start source-sync/check/gates flow, and no hard-coded exact `npm audit` counts. Both baselines MUST record executed
evidence.

#### Scenario: Offline test suite covers every template contract

- **WHEN** `uv run --locked --offline pytest tests/test_bootstrap_docs_site.py` runs with network blocked
- **THEN** all tests pass without `npm install`, third-party downloads or secrets, covering pins, bilingual pages,
  config including `O'Reilly` double-quoted copyright, 120-character non-JSON template lines, caller/guidance and
  softened advisory wording, README fresh-render quick-start source-sync/check/gates flow, optional `llms` fixture
  output and rendered skeleton sync/check/gates after prerequisites land

#### Scenario: Baselines record executed docs-site evidence

- **WHEN** the change is verified before archive
- **THEN** both baseline pages record exact commands, exit codes and durations for clean Node/npm/VitePress `1.6.4`
  install and static build evidence, `llms` output, template render, offline contract tests, rendered fixture
  sync/check/gates, docs checks, `task fast`, `task pre-push`, `task full`, `task dev:measure`, full unit suite and
  `openspec validate --all`, with equivalent EN/RU content and no hidden failure

#### Scenario: Advisory verify closeout is recorded

- **WHEN** the change is ready for archive
- **THEN** the advisory `openspec-verify-change` (`opsx verify`) result is recorded with CRITICAL findings fixed,
  `task full` and `openspec validate --all` remain required, and no commit or archive happens without explicit operator
  approval
