# Python agent rules

- Keep @@PROJECT_NAME@@ a standard-library CLI with `argparse`. Before adding a runtime dependency,
  review the need, license and intended use.
- Keep source in `src/app/` and tests in `tests/`. Run `uv sync --locked` to install pytest and pytest-xdist
  from the `devbase-tests` group. Keep `pyproject.toml` and `uv.lock` consistent with `uv lock --check`.
- Use `ruff check .` and `ruff format --check .` for lint and formatting, and `ty check .` for type checking.
  Avoid duplicate linters, formatters and type checkers.
- Keep `python.pytest` mapped to `test`. Use `task test` for parallel execution with two workers and
  `uv run --locked --offline pytest -n 0` for serial debugging. Tests must work in isolation on any worker.
  Keep tests out of `fast` and hooks. Neither tests nor hooks may rely on network access or generated review.
- Prefer small typed modules with clear entry points. Keep the CLI in `app.cli:main` and avoid `typer` or `pydantic`
  in the starter unless the project explicitly records that dependency choice.
- Never write secrets into source, tests, fixtures, docs or logs; secrets belong only in environment variables.
- Preserve `fast`, `pre-push` and `full` gate semantics. `full` remains the merge gate, and every selected Python
  component check must stay mapped under `[profile_checks]` to a task in `full`. Keep `dev:check-core-license-policy`
  in `pre-push`/`full` only, never `fast`. Review the advisory `core.license-policy` report for missing evidence.
- Follow the Conventional Commits 1.0.0 rule from the core rules for Python changes, for example
  `feat(python): add greeting option`; never weaken the commit rule or add commit automation.
