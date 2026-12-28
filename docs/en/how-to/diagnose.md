# Diagnose before Task

**Language:** English | [Русский](../../ru/how-to/diagnose.md)

Use `scripts/diagnose.py` before Task, Lefthook, mise or the DevBase runtime when a cold or broken checkout must be
inspected without executing project code. The diagnostic is a standalone standard-library Python entry. It reads only
known 0.2.0 project files and a fixed capability catalogue; it does not start tools, read the Git index, use the
network or write files. It never repairs a project and does not replace `dev:check` once Task is available.

## Run the diagnostic

Run the script from a reviewed DevBase checkout with an explicit project and a fresh request ID:

```sh
python3 -I -B scripts/diagnose.py --project /path/to/project --request-id req-2026-12-28-1
python3 -I -B scripts/diagnose.py --project /path/to/project --request-id req-2026-12-28-2 --verbose
```

`--project` must be an existing directory, `--request-id` must be 1..128 UTF-8 characters with no C0 controls or DEL,
and `--verbose` adds only sanitized diagnostic detail. Keep each invocation's output separate; never reuse an earlier
document when a new process is interrupted or produces no output.

Exit codes and status:

- `0` only when `status` is `ok` and `complete` is `true`.
- `1` when a document reports `status` `issues` or `unknown`; malformed or unreadable project files are `issues`, and
  unverifiable evidence is `unknown`. Read all diagnostics, including unknown boundaries.
- `2` for controlled `invalid_request` (bad, missing, duplicate or non-UTF-8 arguments) or `internal_error` documents.

## Accept the response fail-closed

Capture stdout, stderr and the process exit code from the same invocation. Parse stdout as one UTF-8 JSON object with no
extra text or second document. Reject the attempt when the process is interrupted, stdout is empty or truncated, a
required field is missing, a type or enum is wrong, `schema_version` is not `1`, `operation` is not `diagnose`,
`producer` is not `devbase-diagnose`, the fixed `capabilities` differ, the echoed `request_id` is foreign, the verbose
flags disagree, diagnostics are unsorted, or the exit code disagrees with `status`/`complete`. Treat a nonzero exit with
an apparent success document as failure, and never infer success from stderr or an exit code alone.

[Accepted example documents](../reference/diagnostics.md#accepted-json-examples) show both a clean `ok` response and a
verbose `issues` response. A caller may add its own `unavailable`, `interrupted` or `incomplete` record when no producer
or document exists; it must not synthesize an `ok` result or execute any diagnostic `action`. `safe_to_continue` never
authorizes Task or tool execution.

## Read the facts and boundaries

The document separates `required`, `requested`, `available` and `checked` facts. `required.tools` names the binaries
selected components actually invoke: `go.fmt` needs `gofmt`, and `go` alone does not satisfy it. `required.checks` may
be empty when no profile checks are selected. A missing requirement, invalid manifest, missing tool and statically
provable incompatible sibling are reported together when each is proven;
unverifiable facts are `unknown`, not guessed. Bytes differing in the four shared files alone do not prove
`NEIGHBOR_INCOMPATIBLE`, and neither do external paths or opaque metadata. Report it only for a real registered nested
worktree inside the trusted project root with verified reciprocal linkage and simple direct Git config proving an
effective `core.hooksPath` conflict with the expected shared hooks path; otherwise use `NEIGHBOR_UNKNOWN` or
`UNKNOWN_FACT`.

The resolved project root is the trusted boundary. Any `.git` metadata path resolving outside it, crossing a symlink,
not being a plain regular file/directory, or using unsupported config constructs is opaque and yields `unknown` without
reading outside the root. Raw file contents, environment values, parser excerpts and secrets never belong in stdout
diagnostics, stderr or verbose details.

See the [diagnostics reference](../reference/diagnostics.md) for every field, state and acceptance rule.
