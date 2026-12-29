# Gates

**Language:** English | [Русский](../../ru/reference/gates.md)

The `core` preset includes `core.gates`. Define `fast`, `pre-push` and `full` as native
Task tasks. Projects using their own verification can set `DEVBASE_EXCLUDE_COMPONENTS: [core.gates]`.
Their selected checks remain directly callable and keep their exit behavior. Existing verification,
CI and Git hooks still apply. A project pre-push hook is independent of the tier. Workflows invoking
tier names need real tasks even without `core.gates`.

## Native tiers

For the [minimal Ruff project](../tutorials/getting-started.md), set
`DEVBASE_COMPONENTS: [python.ruff, core.gates]` with `DEVBASE_PRESETS: []`. Call `dev:check`,
`dev:check-python-ruff-check` and `dev:check-python-ruff-format` in `fast`, then call `fast` in
`pre-push` and `pre-push` in `full`. Keep existing checks. Without `core.gates`, review explicit
Task calls in project tiers when deselecting a check. Validation follows named bindings only.

A project with the default core checks and a `test` task can use this fragment. Merge it with the
[reviewed include](config.md), license settings and any existing requirements.

```yaml
vars:
  DEVBASE_REQUIRED_TASKS: [test]
tasks:
  fast:
    cmds:
      - task: dev:check
      - task: dev:check-core-prek-validate
  pre-push:
    cmds:
      - task: fast
      - task: dev:check-core-license-policy
      - task: test
  full:
    cmds:
      - task: pre-push
```

Start with `dev:check` to verify bindings before running tools. Use named calls such as
`task: fast` or `task --offline fast`. Keep commands inside named project tasks. For selected
checks a wrapper must explicitly call the correct task. The validation follows these bindings,
rejects cycles and missing or ignored checks, and cannot prove arbitrary scripts. Exercise real
success and failure paths. Keep each declared project task visible in the expanded `full` sequence.

Keep tier bodies as unconditional, ordered calls to public tasks. Put dependencies, environment
and working-directory settings inside the named task that needs them so measurement executes
the same work. Avoid internal or platform-filtered tasks in required paths.

- Keep format, lint and type checks in `fast`. DevBase and starters include both CI linters.
- Run tests and the selected advisory license report in `pre-push` and `full`. Keep both out
  of `fast` and commit hooks. License findings or missing scanner data never mask test failures.
- `full` is mandatory before merge for adopters and DevBase. Include every selected check and
  existing project obligation. [Security scans](security.md) and `go.govulncheck` belong only
  here. See [stack placements](stacks.md).

## DevBase itself

`fast` runs 13 tasks through ty. `pre-push` adds the license report, `test` and `openspec-validate`.
`full` calls `pre-push`. `dev:measure` records individual offline calls in order, durations, exits
and the first failure. Equal sequences can share results marked `reused_from`. Timing evidence
does not satisfy the merge gate.

### Local verification in DevBase

Run focused tests while editing. For acceptance, run `task full` on the final candidate and inspect the
test and OpenSpec results. Only in DevBase itself, this successful run can cover a local tier if its
commands are an identical ordered prefix. Today `fast` uses the first 13 calls and `pre-push` uses all 16.
Check the current mappings and actual wrappers every time. The recording tests exercise both public
and mapped paths with offline arguments, the project working directory and failure controls.

Compare arguments, environment, overrides and stop-on-error behavior. Exercise a changed wrapper or
uncertain tier separately. A wrapper can fail after all its checks pass. That failure blocks acceptance.
Require the same synced base, working tree including uncommitted inputs, relevant index, tool versions
and environment. A failed, interrupted or stale full run, or a skipped required check, requires a fresh run.

Record the candidate, commands, exits, durations, test counts and reasons for skips. For example, write
`pre-push: covered by task full` without claiming a separate exit code or duration. Keep the actual evidence
for review. Do not run `dev:measure` just to reproduce timings. Git hooks, separately required measurements,
CI jobs and consumer checks still run as prescribed.

## Commit hooks and review

Commit hooks are deterministic and file-scoped. There is no license policy hook in `pre-commit`; the policy check stays
in `pre-push`/`full`. Generative LLM/OCR review is a separate review stage and MUST NOT run in `pre-commit` or
`pre-push` as a blocking hook. `task fast` is the inner-loop gate, `task pre-push` adds unit tests, OpenSpec validation
and the license policy check, and `task full` is the complete merge gate. Use `task dev:measure` for tier timings; see
[Measure gates](../how-to/measure-gates.md) and [CLI](cli.md).

Native hook tests make real commits and pushes in disposable repositories. They check which files reached the
selected tools, count project checks, exercise failures and verify restoration of pending edits. Only the test
fixtures record invocations. No consumer jobs or additional Git hooks are needed.
