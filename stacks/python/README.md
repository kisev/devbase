# python profile

`python` is a profile preset over two components: `python.ruff` and `python.ty`. Selecting the profile is equivalent to
selecting both components; a project can add either component individually with `components = ["python.ty"]` or remove
one with `exclude_components = ["python.ty"]`. Unselected components materialize no configuration, generated check tasks
or hook jobs. The mandatory runtime components `core.sync` and `core.taskfile` cannot be excluded.

| Component | Managed artifacts | Checks | Hook snippet |
| --- | --- | --- | --- |
| `python.ruff` | `ruff.toml` | `ruff-check`, `ruff-format` | `templates/hooks/python.ruff.yml` |
| `python.ty` | `ty.toml` | `ty` | none (type checking stays in task tiers) |

Profile and component metadata is centralized in the DevBase catalog. The executable check contract lives in
`stacks/python/checks.toml` (base input, not materialized). Each entry names its `component`.

## Executable checks

| Check id | Component | Tool | Command | Tiers |
| --- | --- | --- | --- | --- |
| `ruff-check` | `python.ruff` | `ruff` | `ruff check .` | `fast`, `full` |
| `ruff-format` | `python.ruff` | `ruff` | `ruff format --check .` | `fast`, `full` |
| `ty` | `python.ty` | `ty` | `ty check .` | `fast`, `full` |

Each selected component's checks are rendered as `dev:check-python-<id>` in `.devbase/taskfile.yml`, for example
`dev:check-python-ruff-check`, `dev:check-python-ruff-format` and `dev:check-python-ty`. Only selected components
generate tasks. Every required check maps to at least one tier and to `full`; projects map `<profile>.<id>` check keys
to generated tasks under `[profile_checks]` in `.devbase/gates.toml`, and those mapped tasks must appear in `full`. The
`full` tier remains the mandatory merge gate.

## Knobs and defaults

- `ruff.toml` (component `python.ruff`): `target-version = "py312"`, `line-length = 100`, `indent-width = 4`.
  `extend-exclude` is rendered from `overrides.paths.ruff` as TOML-quoted patterns. Lint selects `E`, `F`, `W`, `I`,
  `UP`, `B`, `SIM`, `RUF` and ignores `E501` because the formatter owns line length. Formatting uses double quotes,
  spaces and LF line endings.
- `ty.toml` (component `python.ty`): `[environment] python-version = "3.12"`; `[src] exclude` always lists `build`,
  `dist`, `.venv`, `vendor` and `.devbase`, with `overrides.paths.ty` (plus the global `overrides.exclude`) appended as
  TOML-quoted patterns. `.devbase` is excluded so the synced `.devbase/devbase.py` copy is not type-checked.

## Hook jobs

Per-component snippets in `templates/hooks/`, expanded only for selected components:

- `python.ruff.yml`: `ruff check --force-exclude {staged_files}` and
  `ruff format --check --force-exclude {staged_files}` on `*.py` and `*.pyi`.
- `python.ty` has no hook snippet; type checking stays in the task tiers, not in `pre-commit`.

All hook jobs are file-scoped, deterministic and local; no generative LLM/OCR or network command is part of any
snippet.
