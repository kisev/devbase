# Design

## Context

See `proposal.md`. Generated profile checks are rendered by `render_profile_check_tasks` as native Task commands and
dispatched either by `devbase.py run-check` or by a consumer task mapped into a tier. Task executes the command string
without an added error-handling layer, so shell semantics decide whether the command succeeds. In
`test -z "$(gofmt -l .)"`, `test` inspects only captured stdout; `gofmt`'s non-zero status is lost. The staged hook in
`templates/hooks/go.fmt.yml` already uses an assignment form that avoids this problem.

## Goals / Non-Goals

**Goals:** preserve `gofmt`'s exit status and stderr while still rejecting listed unformatted files; use one portable
POSIX shell command that native Task accepts and renders as valid YAML; prove the four outcomes directly through Task
and through synthetic `fast`/`full` tiers without real Go tools or network access; update only owned stack files and
tests.

**Non-Goals:** changing hook behavior, adding engine-level shell handling or a wrapper script, changing other Go checks
or tiers, editing shared docs/templates/skill/changelog/manifest, running DevBase aggregate gates, changing consumers,
publication or archive.

## Decisions

- Use `files=$(gofmt -l .) && test -z "$files"`. An assignment-only command's status is the exit status of its command
  substitution, so a `gofmt` exit of 2 or a missing-binary failure stops the `&&` chain and propagates the failure. With
  exit zero, `test -z` checks the captured file list separately. Stderr is never redirected or captured, so Task leaves
  it visible.
- Keep the existing hook `templates/hooks/go.fmt.yml` untouched. It already uses
  `files=$(gofmt -l {staged_files}) && test -z "$files"` and therefore needs no behavior change; only its description in
  `stacks/go/README.md` is corrected.
- Update exact command expectations in `tests/test_stack_go.py` and `tests/test_templates_hooks.py`. Changes in
  `tests/test_devbase_core.py` belong to another author and are deferred to the integrator.
- Test the command through real native Task, not by evaluating the shell string with `subprocess.run(..., shell=True)`
  from the test process. Generate task YAML with the production `render_profile_check_tasks`, place a temporary
  Python-backed fake `gofmt` first on an isolated `PATH`, and run native `task --offline`. The fake tool selects the
  four stdout/stderr/exit behaviors without invoking real `go` or `gofmt`.
- For `fast`/`full`, build a disposable synced consumer fixture whose root Taskfile contains the generated
  `dev:check-go-gofmt` task plus minimal `fast` and `full` tasks that invoke it, with gates mapping only the paths
  needed by the isolated fixture. Run these tiers with private `HOME`, `XDG_CACHE_HOME`, `XDG_CONFIG_HOME`,
  `XDG_DATA_HOME`, temporary caches and no network tools; avoid DevBase's own gates and any shared cache.
- Rejected alternatives: redirecting stderr with `2>&1` (mixes diagnostics into the file list and loses stream
  separation); temporary output files or a new helper script (unnecessary state and artifact); invoking
  `bash -o pipefail` or shell-specific flags (reduces portability and adds shell selection not present in the contract);
  fixing the engine to inspect command substitutions (overbroad and changes shared behavior for all checks); adding a
  separate `gofmt` existence precheck (replaces the tool's own status/diagnostic with a second convention).

## Risks / Trade-offs

- Unformatted file names remain captured in `files` and are not echoed on failure, matching the previous check's absence
  of a list on stdout. This change intentionally preserves concise failure output and stderr rather than introducing new
  output shape.
- Task 3.55.0 wraps a failed task as its own non-zero process status (`201`) and prints the underlying command status in
  stderr, such as `exit status 2` or `exit status 127`. Tests therefore assert a non-zero task result plus the preserved
  diagnostic and underlying status text in stderr, never a raw outer status of 2 or 127.
- The synthetic `fast`/`full` fixture covers tier mapping and Task execution without implementing unrelated core checks;
  its gates and Taskfile are disposable test data, not a new consumer template.

## Migration Plan

Consumers update DevBase to a revision containing this change and run their normal reviewed sync; the generated
`dev:check-go-gofmt` task body changes automatically and no project configuration changes. The hook remains as-is.
Projects that relied on the false success must fix reported Go syntax errors or install the pinned Go toolchain before
`fast`/`full` can pass.
