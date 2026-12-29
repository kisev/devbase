# Spec Delta

## MODIFIED Requirements

### Requirement: Python bootstrap template is standard-library-first with uv metadata

The Python starter MUST ship a standard-library argparse CLI and native pytest tests.
Its pyproject and uv lock MUST provide pytest and pytest-xdist as development
dependencies only. It MUST select core, ci and python including python.pytest,
use parallel tests by default, keep tests and advisory licensing out of fast, and
document Conventional Commits 1.0.0.

#### Scenario: Python template renders and runs stdlib smoke offline

- **WHEN** a fresh render runs the CLI with `PYTHONPATH=src` and no third-party packages
- **THEN** it prints the expected greeting offline
- **AND** after locked development setup, `task test` runs the default and named greeting
  tests with multiple workers offline, and both also pass in serial mode

#### Scenario: Python project syncs, checks and maps gates offline

- **WHEN** a rendered project runs explicit local `dev:sync`, `dev:check` and gate
  validation against the reviewed DevBase checkout
- **THEN** all selected core, CI and Python checks map in full, the project-owned
  files keep their bytes and repeating an unchanged sync reports `No changes`
- **AND** pre-push and full each run the pytest suite once and fail on a broken assertion

#### Scenario: Python template declares selected checks pins and exclusions

- **WHEN** the rendered selection, gates, Taskfile, mise, uv files, README and agent rules are inspected
- **THEN** core, ci and python include Ruff check and format, ty, uv lock and pytest,
  with Ruff 0.17.8, ty 1.5.0, uv 0.14.0, pytest 9.2.0 and a compatible locked pytest-xdist
- **AND** `dev:check-python-pytest` and `task test` use the same project environment
  and test options, with no second test invocation or test hook
- **AND** guidance covers locked preparation, serial debugging and Conventional Commits 1.0.0

### Requirement: Offline bootstrap smoke tests cover contract and all four templates

DevBase MUST add offline tests `tests/test_bootstrap_contract.py`, `tests/test_bootstrap_python.py`,
`tests/test_bootstrap_typescript.py`, `tests/test_bootstrap_rust.py` and `tests/test_bootstrap_go.py`. Tests MUST render
each template, reject unresolved placeholders or secrets with the path named, and verify skeleton/agent composition,
commit-rule inheritance, sync/check/gates fixtures and the standard-library CLI plus the starter's pytest suite.

#### Scenario: Smoke tests fail on unresolved placeholder or secret fixture

- **WHEN** a template contains an unresolved placeholder token or a secret-like string
- **THEN** the relevant test fails and names the template path rather than allowing it into a rendered project

#### Scenario: Python smoke runs offline without third-party installs

- **WHEN** `uv run --locked --offline pytest tests/test_bootstrap_python.py` runs with network proxies unreachable
- **THEN** the prepared pytest suite and the standard-library CLI pass without downloads, and the
  sync/check/gates fixture passes offline

#### Scenario: Contract tests cover skeleton composition and inheritance offline

- **WHEN** `uv run --locked --offline pytest tests/test_bootstrap_contract.py` runs offline with prepared dependencies,
  temporary directories, unreachable proxies and local git fixtures with no network installs
- **THEN** it renders every template with standard-library YAML structural assertions without environment-dependent
  skips for required contract checks, verifies the common skeleton and agent composition including ATX and Setext H1
  demotion with fenced-code preservation, verifies Conventional Commits 1.0.0 inheritance in `AGENTS.md`, `README.md`,
  `docs/en/README.md` and `docs/ru/README.md`, and exercises sync/check/gates fixtures

### Requirement: Documentation and baseline evidence are planned with bilingual parity

The change MUST plan bilingual docs `docs/en|ru/reference/bootstrap.md` and `docs/en|ru/how-to/bootstrap-project.md`,
index and `tests/test_docs_examples.py` updates with language-switch links and equivalent blocks. Documentation MUST
cover the current bootstrap renderer, skeleton, templates, agent composition, caveats, license and govulncheck
boundaries, and separate docs-site/Tauri/skill ownership. Baselines MUST record executed evidence in both locales.

#### Scenario: Both locales document bootstrap equivalently

- **WHEN** a reader opens the bootstrap reference and how-to pages in English and Russian
- **THEN** both pages have language-switch links, equivalent fenced runnable examples and the same renderer CLI,
  placeholders, validation, overwrite/`--force`, discovery, skeleton, CI caller, agent composition with ATX/Setext H1
  demotion, template, pin, Node/npm, Bun caveat, license, Conventional Commits inheritance, govulncheck and separate
  docs-site/Tauri/skill ownership guidance

#### Scenario: Docs tests reject stale expansion claims and prove examples

- **WHEN** `uv run --locked --offline pytest tests/test_docs_examples.py` runs after the docs task
- **THEN** bootstrap pages exist and pass local-link/language-switch/block-equality/needle checks including Conventional
  Commits inheritance, stale WIP claims fail the tests, and the documented bootstrap render example runs offline

#### Scenario: Baseline evidence records executed results

- **WHEN** the baseline task runs after implementation and docs are complete
- **THEN** both baseline pages record exact commands, exit codes and durations for the bootstrap tests, fixtures,
  required gates and `openspec validate --all`, with no failed command hidden and no secrets

#### Scenario: Bootstrap ownership boundaries and verify closeout stay intact

- **WHEN** bootstrap planning paths, docs tests and closeout are inspected
- **THEN** bootstrap owns only base docs pages/tests; docs-site and Tauri add additive sections later, `devbase-skill`
  owns skill docs, and root shared `AGENTS.md`, docs and `templates/planning-rules/**` stay owned by
  `conventional-commits`; docs tests remove bootstrap pages from removed-expansion expectations, add localized pages,
  check commit-inheritance needles and reject stale WIP claims (`core.secrets`/`core.vulnerabilities`, required `spdx`,
  Bun default/pin/lockfile support, or claims bootstrap alone ships docs-site/Tauri/skill artifacts); baseline records
  exact commands, exit codes, durations and advisory verify results in both locales while `task fast`, `task pre-push`,
  `task full` and `openspec validate --all` remain mandatory and verify never authorizes commit or archive without
  explicit operator approval
