# Measure verification tiers

**Language:** English | [Русский](../../ru/how-to/measure-gates.md)

Use this command only for a timing investigation in a project with `core.gates`.
It runs checks again. Prepare the tools and caches first.

```bash
task --offline --silent dev:measure
```

The JSON report lists the actual Task sequence, `duration_ms` and `exit_code` for each task.
Inspect `first_failure` before comparing durations. `reused_from` identifies an identical sequence
whose measurements came from another tier. Repeated tasks within a sequence still run in order.
Compare the same commands, inputs, environment and cache conditions.

For acceptance run the required public commands, including `task full`.
For license coverage inspect `task --offline dev:check-core-license-policy` separately when selected.
See [verification rules](../reference/gates.md).
