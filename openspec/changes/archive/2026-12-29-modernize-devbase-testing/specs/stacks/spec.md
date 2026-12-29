# Spec Delta

## MODIFIED Requirements

### Requirement: Python profile includes uv and pytest components

The `python` profile MUST include `python.uv` and `python.pytest` alongside `python.ruff` and `python.ty`.
`python.uv` MUST pin `uv = "0.14.0"` and declare `uv lock --check` in `fast`/`full` with a `python.uv` hook.
`python.pytest` MUST declare `uv run pytest` in pre-push/full without a hook.
DevBase and its Python starter MUST use pytest 9.2.0 and compatible pytest-xdist
from their uv locks. The standalone `"pipx:pytest" = "9.2.0"` pin remains available
for other projects.

#### Scenario: Python preset generates uv and pytest checks

- **WHEN** a project selects the `python` profile and runs `dev:sync`
- **THEN** generated tasks include `dev:check-python-uv-lock` (`uv lock --check`, `fast`/`full`) and
  `dev:check-python-pytest` (`uv run pytest`, `pre-push`/`full`), each selected check maps under `[profile_checks]` to a
  task in `full`, and the `python.uv` hook job is present
- **AND** the Python starter uses one test execution per longer tier even with both task names available

#### Scenario: Python pytest stays out of fast and commit hooks

- **WHEN** gates and pre-commit configuration are rendered for a project selecting `python.pytest`
- **THEN** `dev:check-python-pytest` is absent from `fast`, no `pytest` hook job exists, and the hook set stays
  deterministic and file-scoped

#### Scenario: Python components are individually selectable

- **WHEN** a project selects only `python.uv` or excludes `python.pytest` from the `python` preset
- **THEN** only selected component artifacts, generated tasks and hook jobs are materialized and unselected components
  produce none

#### Scenario: Locked project tools are sufficient

- **WHEN** DevBase or a fresh Python starter runs tests with no standalone pytest on PATH
- **THEN** the prepared uv environment provides both the runner and plugin
- **AND** selecting the generic Python component in another project neither forces
  xdist flags nor rewrites that project's dependencies
