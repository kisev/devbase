# Python agent rules

- Keep @@PROJECT_NAME@@ standard-library first: prefer `argparse` for CLI parsing and `unittest` for tests. Add a
  third-party runtime dependency only when the standard library and the documented preferred tools cannot meet the
  requirement, and review its license and intended use.
- Use the uv project layout: project metadata lives in `pyproject.toml`, the lockfile is `uv.lock`, source is in
  `src/app/` and tests are in `tests/`. Use `uv sync` and `uv run` for environments and commands, and keep
  `pyproject.toml` and `uv.lock` consistent with `uv lock --check`.
- Use `ruff check .` and `ruff format --check .` for lint and formatting, and `ty check .` for type checking. Do not
  add duplicate linters, formatters or type checkers; `ruff` and `ty` own those roles.
- Keep tests deterministic and offline with standard-library `unittest` by default; `task test` runs
  `python3 -m unittest discover -s tests -v`. The starter excludes the optional `python.pytest` component through
  `exclude_components = ["python.pytest"]`; re-enable it and map `python.pytest` under `[profile_checks]` only when
  the project adopts pytest. Tests and hooks must not require network access or hidden generated review.
- Prefer small typed modules with clear entry points. Keep the CLI in `app.cli:main` and avoid `typer` or `pydantic`
  in the starter unless the project explicitly records that dependency choice.
- Never write secrets into source, tests, fixtures, docs or logs; secrets belong only in environment variables.
- Preserve `fast`, `pre-push` and `full` gate semantics. `full` remains the merge gate, and every selected Python
  component check must stay mapped under `[profile_checks]` to a task in `full`. Keep `dev:check-core-license-policy`
  in `pre-push`/`full` only, never `fast`. Review the advisory `core.license-policy` report for missing evidence.
- Follow the Conventional Commits 1.0.0 rule from the core rules for Python changes, for example
  `feat(python): add greeting option`; never weaken the commit rule or add commit automation.
