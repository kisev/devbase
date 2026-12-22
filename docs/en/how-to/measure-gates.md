# Measure gates

**Language:** English | [Русский](../../ru/how-to/measure-gates.md)

`task dev:measure` runs the tier mapping in `.devbase/gates.toml` and prints machine-readable JSON with each tier's
total duration and each task's duration, without changing source files. Use it before and after adoption or after
moving a check to a heavier tier.

## Run

```bash
task dev:measure
```

The CLI behind the task is:

```text
python3 -I -B "$DEVBASE_RUNTIME/scripts/devbase.py" measure --project .
```

Each tier entry reports `tier`, `duration_ms` and `tasks` with `task`, `duration_ms` and `exit_code`. Use the same
measurement command before and after a change for before/after comparison. `fast` is the inner loop, `pre-push` adds
scoped unit verification, fast static checks and the license policy check, and `full` is the complete mandatory merge
gate. Moving a check to a heavier tier is allowed; dropping a required check is not. Measuring `pre-push`/`full` runs
the license pack check, so its offline Python `.venv` (`uv sync`) and Rust cargo cache (`cargo fetch --locked`)
prerequisites must be available; missing metadata fails closed rather than passing silently. The license policy check
runs only in `pre-push`/`full` and has no commit hook.

See [Gates reference](../reference/gates.md) and [CLI reference](../reference/cli.md).
