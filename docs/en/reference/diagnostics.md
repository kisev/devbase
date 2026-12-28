# Diagnostics reference

**Language:** English | [Русский](../../ru/reference/diagnostics.md)

`scripts/diagnose.py` implements the frozen `diagnostics` JSON v1 contract for DevBase format `0.2.0`. It is a
standalone `python3 -I -B` entry using only the standard library. It reads only known project files and static
capabilities, without Task, mise, Lefthook, Git, runtime imports, project binaries, network or writes.

## Invocation and exit contract

```text
python3 -I -B scripts/diagnose.py --project PATH --request-id ID [--verbose]
```

`--project PATH` must resolve to an existing directory. `--request-id ID` is required, non-empty UTF-8 of 1..128
characters with no C0 controls or DEL, and is echoed verbatim; invalid IDs produce `null`. `--verbose` adds only
sanitized detail. Unknown, missing, duplicate or non-UTF-8 arguments produce `invalid_request` with exit `2`. Malformed,
missing or unreadable project files are proven project diagnostics and produce `issues` with exit `1`; unverifiable
evidence produces `unknown` with exit `1`. Unexpected internal failures produce `internal_error` with exit `2`.

| Exit | Status | Meaning |
| --- | --- | --- |
| `0` | `ok` | No diagnostics, all checks determined; `complete` must be `true`. |
| `1` | `issues` | At least one proven non-unknown diagnostic; `complete` is `false` when any check is unknown. |
| `1` | `unknown` | No proven cause, but an unknown/unchecked fact exists; `complete` is `false`. |
| `2` | `invalid_request` | One `INVALID_REQUEST` diagnostic; all checks skipped or unknown. |
| `2` | `internal_error` | One `INTERNAL_ERROR` diagnostic; no secret-bearing partial detail. |

`complete` is `true` only when every known check has a determined pass/fail result, with no unknown, unsafe, unreadable
or skipped check. Exit `0` is valid only for `status = "ok"` with `complete = true`.

## Envelope fields

- `schema_version`: integer `1`; readers reject unknown major versions, missing fields and wrong types.
- `operation`: string `diagnose`.
- `producer`: string `devbase-diagnose`.
- `capabilities`: fixed array `["diagnose.known-files", "diagnose.neighbor-compatibility"]`.
- `request_id`: echoed request ID string, or `null` on an invalid ID.
- `scope`: object with `project` (resolved absolute path, raw value or `null`), `format` (`0.2.0`) and `verbose`.
- `status`: one of `ok`, `issues`, `unknown`, `invalid_request`, `internal_error`.
- `complete`: boolean; see the exit contract.
- `data.required`: sorted arrays `files`, `components`, `tools`, `checks`; `tools` names the binaries selected
  components actually invoke (`go.fmt` requires `gofmt`, not merely `go`; a present `go` without `gofmt` remains
  `TOOL_MISSING`). `checks` may be empty when the selected components declare no profile checks; do not reject an empty
  array by itself.
- `data.requested`: input `project` and `verbose` flag echoed from the invocation.
- `data.available.files`: `{"path": relative_path, "state": "regular|missing|unreadable|unsafe|invalid|unknown"}`.
- `data.available.tools`: `{"name": tool, "state": "found|missing|unknown"}` from PATH/metadata lookup only.
- `data.checked`: ordered checks `taskfile`, `config`, `manifest`, `gates`, `tools`, `neighbor`, each with state
  `passed|failed|unknown|skipped`; no other check names exist in v1.
- `diagnostics`: array sorted by phase order, then `code`, then `fact`. Each object has `code`, `phase`, `class`, `fact`,
  `action`, `retryable`, `safe_to_continue` (`allowed`, `scope: none|diagnose`), `requires_user` and optional sanitized
  `detail` only with `--verbose`. Phases: `request`, `project`, `files`, `config`, `manifest`, `gates`, `tools`,
  `neighbor`, `internal`. Classes: `project`, `environment`, `tool`, `evidence`, `unknown`.
- Readers accept additive unknown object fields in v1, but reject missing required fields, wrong types, extra stdout
  text, a second document or a different producer/request ID/version. Stable codes include the primary
  `TASKFILE_MISSING`, `MANIFEST_INVALID`, `MANIFEST_UNSUPPORTED`, `TOOL_MISSING`, `NEIGHBOR_INCOMPATIBLE` and supporting
  codes such as `CONFIG_INVALID`, `MANIFEST_MISSING`, `GATES_INVALID`, `LEFTHOOK_MISSING`, `CONFIG_MISSING`,
  `GATES_MISSING`, `UNSAFE_PATH`, `FILE_UNREADABLE`, `FILE_TOO_LARGE`, `NEIGHBOR_UNKNOWN`, `UNKNOWN_FACT`,
  `INVALID_REQUEST` and `INTERNAL_ERROR`.

## Accepted JSON examples

The following `ok` response is accepted with exit `0` and no diagnostics:

```json
{
  "schema_version": 1,
  "operation": "diagnose",
  "producer": "devbase-diagnose",
  "capabilities": ["diagnose.known-files", "diagnose.neighbor-compatibility"],
  "request_id": "req-accept-001",
  "scope": {"project": "/workspace/example-project", "format": "0.2.0", "verbose": false},
  "status": "ok",
  "complete": true,
  "data": {
    "required": {
      "files": [".devbase/config.toml", ".devbase/gates.toml", ".devbase/manifest.json", "lefthook.yml", "taskfile.yml"],
      "components": ["core.editorconfig", "core.license", "core.sync", "core.taskfile", "go.fmt"],
      "tools": ["gofmt", "task"],
      "checks": ["core.sync-check", "go.gofmt"]
    },
    "requested": {"project": "/workspace/example-project", "verbose": false},
    "available": {
      "files": [
        {"path": ".devbase/config.toml", "state": "regular"},
        {"path": ".devbase/gates.toml", "state": "regular"},
        {"path": ".devbase/manifest.json", "state": "regular"},
        {"path": "lefthook.yml", "state": "regular"},
        {"path": "taskfile.yml", "state": "regular"}
      ],
      "tools": [
        {"name": "gofmt", "state": "found"},
        {"name": "task", "state": "found"}
      ]
    },
    "checked": [
      {"name": "taskfile", "state": "passed"},
      {"name": "config", "state": "passed"},
      {"name": "manifest", "state": "passed"},
      {"name": "gates", "state": "passed"},
      {"name": "tools", "state": "passed"},
      {"name": "neighbor", "state": "passed"}
    ]
  },
  "diagnostics": []
}
```

The following verbose `issues` response is accepted with exit `1`; it has one proven missing `gofmt` while `go`
is present and all checks are determined:

```json
{
  "schema_version": 1,
  "operation": "diagnose",
  "producer": "devbase-diagnose",
  "capabilities": ["diagnose.known-files", "diagnose.neighbor-compatibility"],
  "request_id": "req-accept-002",
  "scope": {"project": "/workspace/example-project", "format": "0.2.0", "verbose": true},
  "status": "issues",
  "complete": true,
  "data": {
    "required": {
      "files": [".devbase/config.toml", ".devbase/gates.toml", ".devbase/manifest.json", "lefthook.yml", "taskfile.yml"],
      "components": ["core.editorconfig", "core.license", "core.sync", "core.taskfile", "go.fmt"],
      "tools": ["gofmt", "task"],
      "checks": ["core.sync-check", "go.gofmt"]
    },
    "requested": {"project": "/workspace/example-project", "verbose": true},
    "available": {
      "files": [
        {"path": ".devbase/config.toml", "state": "regular"},
        {"path": ".devbase/gates.toml", "state": "regular"},
        {"path": ".devbase/manifest.json", "state": "regular"},
        {"path": "lefthook.yml", "state": "regular"},
        {"path": "taskfile.yml", "state": "regular"}
      ],
      "tools": [
        {"name": "gofmt", "state": "missing"},
        {"name": "task", "state": "found"}
      ]
    },
    "checked": [
      {"name": "taskfile", "state": "passed"},
      {"name": "config", "state": "passed"},
      {"name": "manifest", "state": "passed"},
      {"name": "gates", "state": "passed"},
      {"name": "tools", "state": "failed"},
      {"name": "neighbor", "state": "passed"}
    ]
  },
  "diagnostics": [
    {
      "code": "TOOL_MISSING",
      "phase": "tools",
      "class": "tool",
      "fact": "tool:gofmt:missing",
      "action": "make gofmt available on PATH without executing it during diagnosis",
      "retryable": false,
      "safe_to_continue": {"allowed": true, "scope": "diagnose"},
      "requires_user": true,
      "detail": "sanitized fact tool:gofmt:missing; no execution or write attempted"
    }
  ]
}
```

## Unknown boundaries and neighbor compatibility

`NEIGHBOR_INCOMPATIBLE` requires a real registered linked worktree nested inside the trusted project root, verified
reciprocal `.git`/gitdir linkage, and simple direct Git config (no include, includeIf or unsupported syntax/value) proving
an effective `core.hooksPath` for at least one registered worktree that differs from the expected shared
`<common>/hooks` path, including a relative path resolving differently per worktree. Differing bytes in `taskfile.yml`,
`lefthook.yml`, `.devbase/manifest.json` and `.devbase/config.toml`, personal-config presence, unexecuted Lefthook
groups, extra wrappers, index sharing, external paths, symlinks, unsupported config or opaque metadata are not proof and
yield `NEIGHBOR_UNKNOWN` or `UNKNOWN_FACT`. A valid single-worktree metadata set without a sibling and proved conflict
may pass the neighbor check; a registered sibling without a proved conflict remains unknown. Safe metadata is read only
inside the resolved project root; any `.git` path resolving outside it or using unsupported constructs is opaque and
never read outside the root. Raw file contents, environment values, parser excerpts, secrets and exception reprs never
appear in JSON, verbose details or stderr. `action` and `safe_to_continue` are advisory only and never authorize Task
or tool execution.
