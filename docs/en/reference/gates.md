# Gates

**Language:** English | [Русский](../../ru/reference/gates.md)

`.devbase/gates.toml` maps project tasks into `fast`, `pre-push` and `full` tiers, with `[profile_checks]` mapping every
required check from the selected components to a task that must appear in `full`.

## Tiers

- `fast` — inner-loop format, lint and type checks on changed surfaces; no heavy build, E2E, cross-platform or network
  work.
- `pre-push` — scoped unit verification and fast static checks; heavy checks excluded by default. The offline license
  policy check runs here.
- `full` — the complete gate required before merge in CI or the merge queue; it includes every previously required check,
  including the license policy check.

Moving a check to a heavier tier is allowed; dropping a required check is not. `full` remains mandatory before merge.

Expanded stack checks keep their declared tiers: `python.ruff`, `python.ty`, `python.uv` (`uv lock --check`),
`typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `rust.rustfmt`, `go.gofmt`, `go.vet` and `go.staticcheck`
run in `fast`/`full`; `python.pytest` (`uv run pytest`), `typescript.vitest` (`vitest run`), `rust.clippy`,
`rust.nextest` (`cargo nextest run`) and `rust.deny` (`cargo deny --offline check bans sources`) run in `pre-push`/`full`
without commit hooks; `go.govulncheck` (`govulncheck ./...`) runs in `full` only with no `pre-push` entry and no hook.
Selected CI checks
`ci.actionlint` (`actionlint -no-color -shellcheck= -pyflakes=`) and `ci.zizmor`
(`zizmor --offline --format plain --no-progress --color never .github/workflows`) are mandatory in `fast` and `full`
with no bypass; `ghalint` is optional guidance only and never a pin, task, hook, workflow job or replacement gate.
Selected optional security checks `security.secrets` (redacted gitleaks) and `security.vulnerabilities` (offline Trivy
`--scanners vuln`) run in `full` only with no `pre-push` entry and no hook; they are absent from `fast`, use the exact
commands in [Security profile and checks](security.md), require a separately provisioned offline Trivy cache and fail
closed when it is missing.
`fast` never runs the license policy check, tests, `vitest`, `pytest`, `nextest`, `cargo-deny`, `govulncheck` or
security checks.

## Compact tiers

When `fast` and `pre-push` are prefixes of `full`, list the tasks once in `.devbase/gates.toml`.
For example, a core project with its own `test` and `build` tasks can use:

```toml
required = [
  "dev:check-core-sync-check",
  "dev:check-core-lefthook-validate",
  "dev:check-core-license-policy",
  "test",
  "build",
]

[tier_end]
fast = "dev:check-core-lefthook-validate"
pre-push = "test"
```

Both endpoints are inclusive. This runs 2, 4 and 5 tasks respectively. `full` always runs the entire list.
The endpoints may coincide. `fast` cannot end after `pre-push`. Keep checks limited to `pre-push` and
`full` between the endpoints, and `full`-only checks after both. Use unique task names, without flags,
assignments or recursive gate calls. Never mix `[tier_end]` with tier arrays.

Only this form infers mappings for selected checks whose generated tasks appear in `required`.
For a project wrapper, add `[profile_checks]` after the endpoints and map the check to its task in
`required`. Explicit mappings take priority. A different generated `dev:check-*` task cannot
stand in for a selected check. Missing checks fail validation.
Keep explicit arrays and mappings for independent tiers, repeated tasks or a different order.

Explicit declarations are validated as a whole before any task starts: every entry in `required`, `fast`,
`pre-push` and `full`, and every selected `[profile_checks]` mapping value, must be a non-empty task name without
embedded NUL bytes (including TOML escapes), flags, variable assignments or direct recursive gate calls (`fast`,
`pre-push`, `full`, their `dev:` forms and `dev:measure`). `gates`, `check`, `measure` and every tier apply this
validation even to tiers that are not requested. Diagnostics name the gates file, key and one-based position, or the
mapping key, without echoing the rejected name. Namespaced project names, repeated entries, order and independent
tiers stay valid. Compact declarations keep the rules above.

## `[profile_checks]`

Keys keep the form `<profile>.<check_id>` and map to a task that runs in `full`. Validation checks only selected
components' checks and fails naming the missing check when a required check or required selected component check is
unmapped or absent from `full`. A selected check must not map to another check's generated `dev:check-*` task in
compact or explicit form; project wrappers and the selected check's own generated task are valid. Wrapper contents are
not analyzed statically; verify a wrapper by running it. A check marked `strict_tiers = true` in
`stacks/<profile>/checks.toml` must place its mapped task and any separately scheduled own generated task in every
declared tier and outside undeclared tiers; other explicit arrays keep independent tiers, order and repetition. For the
tutorial selection (`core` plus docs and python components, no shell; `core` includes `core.license` and
`core.license-policy`):

- `"core.sync-check" = "devbase-check"`
- `"core.lefthook-validate" = "lefthook-validate"`
- `"core.license-policy" = "dev:check-core-license-policy"`
- `"docs.ryl-check" = "dev:check-docs-ryl-check"`
- `"docs.ryl-format" = "dev:check-docs-ryl-format"`
- `"docs.tombi-lint" = "dev:check-docs-tombi-lint"`
- `"docs.tombi-format" = "dev:check-docs-tombi-format"`
- `"docs.markdownlint" = "dev:check-docs-markdownlint"`
- `"docs.mdformat" = "dev:check-docs-mdformat"`
- `"python.ruff-check" = "dev:check-python-ruff-check"`
- `"python.ruff-format" = "dev:check-python-ruff-format"`
- `"python.ty" = "dev:check-python-ty"`

Additional component checks are mapped only when their components are selected, using keys such as
`"python.uv-lock" = "dev:check-python-uv-lock"`, `"python.pytest" = "dev:check-python-pytest"`,
`"typescript.tsc" = "dev:check-typescript-tsc"`, `"typescript.vitest" = "dev:check-typescript-vitest"`,
`"rust.nextest" = "dev:check-rust-nextest"`, `"rust.deny" = "dev:check-rust-deny"`,
`"go.gofmt" = "dev:check-go-gofmt"` and `"go.govulncheck" = "dev:check-go-govulncheck"`. Selected CI components map
`"ci.actionlint" = "dev:check-ci-actionlint"` and `"ci.zizmor" = "dev:check-ci-zizmor"` and both runtime tasks must
appear in `fast` and `full`; omitting either mapping or removing either task from `full` fails gate validation naming
the check. Their tools are required while selected and cannot be excluded through `overrides.excluded_tools`. Selected
optional security components map `"security.secrets" = "dev:check-security-secrets"` and
`"security.vulnerabilities" = "dev:check-security-vulnerabilities"` in `full` only; omitting either mapping or removing
either task from `full` fails gate validation naming the `security.*` key, and excluding a security component with
`exclude_components` removes only its own task and gate requirement. Their checks reuse existing `gitleaks`/`trivy`
pins, add no hooks or artifacts and require a provisioned offline Trivy cache. Summary
table rows and per-component IDs live in [Stack profiles and preferred dependencies](stacks.md), the
[CI reference](ci.md) and the [Security profile and checks](security.md).

## License policy gate

Because `core` always applies, `core.license-policy` is selected by default unless excluded. The license domain lives in
the separate `packs/licenses/` pack, and its check key `core.license-policy` maps to runtime task
`dev:check-core-license-policy` (command
`python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .`).
The check runs **only in `pre-push` and
`full`** (not `fast`) and contributes no `pre-commit` hook. `stacks/core/checks.toml` marks it `strict_tiers`, so
validation requires the effective `[profile_checks]` target and any separately scheduled
`dev:check-core-license-policy` task to appear in both `pre-push` and `full` and outside `fast`. A project wrapper is
accepted for the mapping and is verified by executing it. Validation fails naming `core.license-policy` when it is
unmapped, its mapped task violates the tiers, or its generated task is separately scheduled outside them. Validation
never rewrites gates. `task --offline dev:gates` validates gates with the project's installed runtime (`dev:check` also
reports gates for that runtime). For pre-transition diagnostics against a verified target DevBase revision, invoke
the target engine directly from its temporary or existing path; no permanent checkout or network download is
required:

```bash
python3 -I -B "$target_devbase/scripts/devbase.py" gates \
  --project "$project" --devbase "$target_devbase"
```

This reads the target `stacks/*/checks.toml` and the project's `.devbase/gates.toml`, lists violations without
rewriting gates, and does not execute mapped wrappers or tasks. A project wrapper is trusted by validation; verify it
by executing it and confirm it still fails when the underlying policy fails. DevBase dogfooding places
`dev:check-core-license-policy` in `required`, `pre-push` and `full`, and maps
both mandatory CI checks `"ci.actionlint" = "dev:check-ci-actionlint"` and `"ci.zizmor" = "dev:check-ci-zizmor"` with
their tasks in `required`, `fast`, `pre-push` and `full`.

`core.license-policy` and `core.license` are non-mandatory components: excluding `core.license-policy` with
`exclude_components` removes the runtime task, the pack requirement and the gate requirement; excluding `core.license`
removes the `LICENSE` artifact (and `[license]` holder/year requirement) without affecting the policy check.
`rust.deny` (`cargo deny --offline check bans sources`) is limited to bans and sources and never replaces, relaxes or
duplicates `core.license-policy`; when `core.license-policy` is selected, `dev:check-core-license-policy` stays required
in `full`. Excluding `rust.deny` removes only the bans/sources check and `deny.toml` artifact. Optional security
components likewise never replace, weaken or duplicate `core.license-policy`: their commands do not run license scans
(`--scanners license` is forbidden) or invoke the license pack, and selecting, excluding or failing a security component
never removes or bypasses the selected license-policy task or its `pre-push`/`full` mapping. Missing
Python `.venv` or Rust cargo cache metadata does not affect commit or `fast`; it fails `pre-push`/`full` with an
explicit `uv sync`/`cargo fetch --locked` prerequisite and never reports a false green. Policy overrides in
`[license.policy]` read by the pack can only tighten rules or explicitly exception individual packages with a reason and
never remove the check from `full`. See [License policy](license-policy.md) and
[Choose license policy](../how-to/choose-license-policy.md).

## DevBase itself

The root `taskfile.yml` delegates each public tier to its matching offline `dev:` task.
Edit `.devbase/gates.toml` to change the order. The two local wrappers need explicit mappings.
Generated check names are inferred. `dev:fast` now runs `devbase-check` and `lefthook-validate`
before the CI linters. All 13 fast checks end with ty. `dev:pre-push` and `dev:full` now start
with that prefix and append license policy, tests and OpenSpec validation, in that order.
Invalid configuration can stop dispatch before the first task. Run `task --offline dev:check`
directly for diagnostics.

`dev:measure` runs 16 tasks instead of 45. The last two tiers share a measurement.
Each standalone gate still runs independently and stops at the first failure.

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

Hook lifecycle expectations are test-only: disposable-repository regressions use real `git hook run` dispatch and
observe required IDs and exact commands out-of-band. They distinguish permitted skips from missing starts/finishes,
duplicate or unknown executions, exec failures and nonzero command results without changing hook stdout or adding
consumer jobs. These fixtures do not use the current checkout's Git index.
