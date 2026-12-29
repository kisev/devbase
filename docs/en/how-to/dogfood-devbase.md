# Verify DevBase in its own checkout

**Language:** English | [Русский](../../ru/how-to/dogfood-devbase.md)

DevBase includes `remote/taskfile.yml` from the working tree. This lets you verify changes before
the commit exists. See [the remote tutorial](../tutorials/getting-started.md) for consumers.
Activate mise in the DevBase checkout and prepare the environment.

```bash
mise install
uv sync --locked
task --offline dev:check
```

`taskfile.yml` selects `core` and `ci` plus `docs.ryl`, `docs.tombi`, `docs.markdownlint`,
`docs.mdformat`, `python.ruff` and `python.ty`. `DEVBASE_PUBLISH_CI: 'true'` selects the
published setup reference. `DEVBASE_REQUIRED_TASKS` keeps tests and OpenSpec validation mandatory.

## Review a runtime change

When runtime inputs change, recompute the fingerprint for `remote/taskfile.yml`.
Review the inputs and update the `fingerprint` literal in the loader.
Preview changes to root settings before an explicit refresh.

```bash
python3 -c 'from scripts.devbase import runtime_fingerprint, Path; print(runtime_fingerprint(Path.cwd()))'
task dev:sync -- --dry-run
```

Run `task dev:sync` only for a reviewed refresh. Inspect new files and the diff, preserving local
settings. Never change a consumer as part of this verification. To test hooks, use a disposable
clone and follow [the hook checklist](update-base.md).

## Verify final inputs

Use `task test` for the parallel suite, or `uv run --locked --offline pytest -n 0` for serial debugging.
Repeat `uv sync --locked` after lock changes. `fast` ends at ty. The longer tiers add the advisory
license report, tests and OpenSpec validation, in order.

```bash
task full
openspec validate --all --strict
```

Record results, durations and skips. Count a local tier as covered by `full` only for an identical
ordered prefix on unchanged inputs, including arguments, working directory, environment and failure
behavior. Exercise changed wrappers separately. See [verification rules](../reference/gates.md).
