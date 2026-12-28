# Design

## Context

`dev:check` already parses project `mise.toml` and canonical `core/tools.toml` with `tomllib` and emits warnings from
`_tool_drift_warnings`. Its current string-only check silently skips valid table-form pins and every other non-string
shape. The check is offline and read-only, and its warning output is separate from issue output so warnings do not
change the exit status.

## Goals / Non-Goals

**Goals:**

- Compare a project pin's exact string value and a table pin's single exact string `version` value through the same
  path against the canonical string only when the value has three dot-separated ASCII numeric components.
- Keep `TOOL_DRIFT` and all existing read-only, offline and non-fatal behavior.
- Make non-comparable or ambiguous pin forms visible through a distinct non-fatal warning that leaks no pin value.

**Non-Goals:**

- Resolving installed or requested versions through mise, which could write state or require network access.
- Supporting multiple simultaneous versions, version ranges or non-string version values as exact comparisons.
- Changing the effective canonical pins, selected-tool filtering, backend-qualified key matching or TOML parse-error
  handling.

## Decisions

- Extract an exact version only from a string value or a table whose `version` entry is a string matching
  `[0-9]+\.[0-9]+\.[0-9]+` as a full value. Additional table options do not select another version, so a table with one
  exact `version` string remains comparable, including calendar-like versions and backend-qualified keys.
- Treat any other present value for a canonical tool as ambiguous: a range, `latest`, incomplete version, empty or
  multiline string, non-ASCII digits, a table without a string `version`, a version list, a list of pins or another
  scalar. This includes single-element lists because only the two documented exact forms have comparable semantics.
  Report `TOOL_AMBIGUOUS <tool>` without rendering the value, table keys or exceptions.
- Keep the warning function returning only lines and let the existing `cmd_check` print warnings after issues and
  compute failure solely from issues. This preserves exit codes and the no-write guarantee without adding a separate
  error path.
- Rejected alternative: invoking mise to resolve versions. It breaks offline/read-only guarantees, adds state writes
  and does not determine which version a project intended. Rejected alternative: reporting ambiguous forms as
  `TOOL_DRIFT`. Without an exact project version that would fabricate a comparison and risk echoing untrusted values;
  silently ignoring them would keep ambiguity indistinguishable from a match.

## Risks / Trade-offs

- New `TOOL_AMBIGUOUS` lines may appear in projects that previously passed silently. This is an intentional non-fatal
  diagnostic; exit status and files remain unchanged.
- A table form could gain semantics in a future mise release. The recognizer remains bounded to a single exact string
  `version` with three ASCII numeric components; ranges, tags and other unsupported forms stay visibly ambiguous
  rather than being guessed or reported as drift with a misleading project value.
- Shared documentation must describe the warning contract. The integrator owns those shared edits after the vertical
  engine change lands.
