# Proposal

## Why

The generated `go.fmt` check runs `test -z "$(gofmt -l .)"`. Command substitution passes only `gofmt`'s stdout to `test`
and discards its exit status, so a syntax error or missing `gofmt` binary produces empty stdout and a successful `test`
even though `gofmt` failed with a diagnostic on stderr. Consuming projects can pass `fast` and `full` with invalid Go
code or without `gofmt` installed.

## What Changes

- Change the `go.fmt` check command in `stacks/go/checks.toml` to `files=$(gofmt -l .) && test -z "$files"`, preserving
  the `gofmt` exit status and passing stderr through to Task while still failing when `gofmt -l` lists an unformatted
  file.
- Keep the check id, component, tool, description, `fast`/`full` tiers, generated task name and hook unchanged. The
  existing Go hook already assigns `gofmt` output in a way that preserves its status.
- Update the Go stack README command reference and the affected Go and template-hook test expectations.
- Add offline tests that execute the generated check through native Task for formatted, unformatted, syntax-error and
  missing-binary cases, separately and through synthetic consumer `fast` and `full` tiers with isolated environments and
  fake tools.
- Leave shared documentation, bootstrap templates, skill guidance, engine fixtures, the manifest, changelogs and
  aggregate verification to the integration owner.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `stacks`: define the exact failure-propagation contract for the generated `go.fmt` check so `gofmt` errors and missing
  tools cannot be reported as clean formatting.

## Impact

Affected code and owned paths: `stacks/go/checks.toml`, `stacks/go/README.md`, `tests/test_stack_go.py` and
`tests/test_templates_hooks.py`. Consuming projects selecting `go.fmt` receive the corrected generated check after
syncing a reviewed DevBase revision; no configuration or hook migration is required. Out of scope: changing the standard
hook, engine behavior, other stack checks, consumer repositories, network access, publication and archive.
