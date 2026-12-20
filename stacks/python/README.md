# python profile

`python` is a profile preset over four components: `python.ruff`, `python.ty`, `python.uv` and `python.pytest`.
Selecting the profile is equivalent to selecting all four components. A project can add individual components with
`components = ["python.uv"]` or remove one with `exclude_components = ["python.pytest"]`. Unselected components
materialize no configuration, generated check tasks or hook jobs. The mandatory runtime components `core.sync` and
`core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `python.ruff` | `ruff.toml` | `ruff-check`, `ruff-format` | `templates/hooks/python.ruff.yml` |
| `python.ty` | `ty.toml` | `ty` | none (type checking stays in task tiers) |
| `python.uv` | none (project owns `pyproject.toml` and `uv.lock`) | `uv-lock` | `templates/hooks/python.uv.yml` |
| `python.pytest` | none (project owns any pytest configuration) | `pytest` | none (tests stay out of hooks) |

Profile and component metadata is centralized in the DevBase catalog. The executable check contract lives in
`stacks/python/checks.toml` (base input, not materialized). Each entry names its `component`.

## Preferred stack guidance

Use `uv` for Python environments, lockfiles and command execution (`uv sync`, `uv lock --check`, `uv run`), `ruff` for
linting and formatting, `ty` for type checking, and `pytest` for tests when the project adopts it. Keep starter projects
standard-library only (`argparse`/`unittest`) with no third-party runtime dependency; opt into the `python.pytest`
component when a project adds pytest. The canonical pins are `uv = "0.14.0"` and `"pipx:pytest" = "9.2.0"`; they are
mirrored in `mise.toml` and read from `core/tools.toml`.

Rejected higher-sprawl alternatives: avoid duplicate environment/lockfile managers (`Poetry`, Conda, `pip-tools`)
alongside `uv`, a second lint/format stack (`Black`, `isort`, `Flake8`, `Pylint`) alongside `ruff`, another type checker
(`mypy`, `pyright`) alongside `ty`, and a second test runner or test stack alongside `pytest`. Keep one tool per role:
prefer `uv`/`ruff`/`ty`/`pytest` where selected, and avoid third-party runtime dependencies for standard-library starters
(`argparse`/`unittest`).

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `ruff-check` | `python.ruff` | `ruff` | `ruff check .` | `fast`, `full` |
| `ruff-format` | `python.ruff` | `ruff` | `ruff format --check .` | `fast`, `full` |
| `ty` | `python.ty` | `ty` | `ty check .` | `fast`, `full` |
| `uv-lock` | `python.uv` | `uv` | `uv lock --check` | `fast`, `full` |
| `pytest` | `python.pytest` | `pytest` | `uv run pytest` | `pre-push`, `full` |

Each selected component's checks are rendered as `dev:check-python-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-python-ruff-check`, `dev:check-python-ruff-format`, `dev:check-python-ty`,
`dev:check-python-uv-lock` and `dev:check-python-pytest`. Only selected components generate tasks. `pytest` stays out
of `fast` and commit hooks: `dev:check-python-pytest` runs only in `pre-push` and `full`, and `python.pytest` has no
hook snippet. Every required check maps to at least one tier and to `full`; projects map `<profile>.<id>` check keys
(such as `python.uv-lock` and `python.pytest`) to generated tasks under `[profile_checks]` in
`.devbase/gates.toml`, and those mapped tasks must appear in `full`. The `full` tier remains the mandatory merge gate.

## Knobs and defaults

- `ruff.toml` (component `python.ruff`): `target-version = "py312"`, `line-length = 100`, `indent-width = 4`.
  `extend-exclude` is rendered from `overrides.paths.ruff` as TOML-quoted patterns. Lint selects `E`, `F`, `W`, `I`,
  `UP`, `B`, `SIM`, `RUF` and ignores `E501` because the formatter owns line length. Formatting uses double quotes,
  spaces and LF line endings.
- `ty.toml` (component `python.ty`): `[environment] python-version = "3.12"`; `[src] exclude` always lists `build`,
  `dist`, `.venv`, `vendor` and `.devbase`, with `overrides.paths.ty` (plus the global `overrides.exclude`) appended as
  TOML-quoted patterns. `.devbase` is excluded so the synced `.devbase/devbase.py` copy is not type-checked.
- `python.uv` (component `python.uv`): manages no configuration template; the project owns `pyproject.toml` and
  `uv.lock`. The `uv-lock` check runs `uv lock --check` in `fast`/`full`, and the hook runs the same command when
  `pyproject.toml` or `uv.lock` is staged. The canonical pin is `uv = "0.14.0"`.
- `python.pytest` (component `python.pytest`): manages no pytest configuration; project-specific pytest settings stay
  project-owned. The `pytest` check runs `uv run pytest` in `pre-push`/`full`, stays out of `fast` and has no hook. The
  canonical pin is `"pipx:pytest" = "9.2.0"`.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `python.ruff.yml`: `ruff check --force-exclude {staged_files}` and
  `ruff format --check --force-exclude {staged_files}` on `*.py` and `*.pyi`.
- `python.uv.yml`: `uv lock --check` when `pyproject.toml` or `uv.lock` is staged (glob `{pyproject.toml,uv.lock}`).
- `python.ty` and `python.pytest` have no hook snippets; type checking and tests stay in the task tiers, not in
  `pre-commit`, and pytest stays out of `fast`.

All hook jobs are file-scoped, deterministic and local; no generative LLM/OCR or network command is part of any
snippet.
