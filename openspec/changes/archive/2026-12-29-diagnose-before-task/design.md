# Design

## Context

See `proposal.md` and `specs/diagnostics/spec.md`. The plan requires a standard-library entry before Task and runtime
loading. Existing readers in `scripts/devbase.py` define the 0.2.0 manifest v3, config TOML and gates TOML formats and
the `dev:measure` JSON v1 shape, but `devbase.py` must not be imported or executed by this entry. Hook compatibility
from #4 checks effective hooks paths with origin/scope, effective Lefthook groups, personal configuration, wrappers and
launchers using Git and Lefthook. The diagnostic cannot execute those tools and therefore proves only a direct static
shared-installation conflict; differences in the four shared file bytes alone are not proof and remain unknown.

## Frozen JSON v1 contract

### Invocation and exit codes

- Command: `python3 -I -B scripts/diagnose.py --project PATH --request-id ID [--verbose]`.
- `--project PATH` is required and must resolve to an existing directory. `--request-id ID` is required, non-empty
  UTF-8 of 1..128 characters with no C0 control characters or DEL, and is echoed verbatim. `--verbose` is a boolean
  flag. Unknown options, missing/duplicate arguments and invalid values are handled request errors.
- Exit `0` ONLY for `status == "ok"` and `complete == true`. Exit `1` for `status == "issues"` or `status == "unknown"`
  when a diagnostic document was produced. Exit `2` for `status == "invalid_request"` or `status == "internal_error"`.
- `ok` means no diagnostics and all checks determined; `issues` means at least one proven non-unknown diagnostic (even
  if another check is unknown, then `complete` is false), including damaged/malformed TOML or JSON, unsupported
  manifest schema and unsafe paths; `unknown` means no proven diagnostics but at least one unknown/unchecked fact;
  `invalid_request` and `internal_error` are controlled failures (malformed arguments including invalid UTF-8 argv,
  missing project or unexpected exception) with safe fields and no raw bytes/traceback. `complete` is true only when
  every known check has a determined pass/fail result (no unknown, unsafe, unreadable or skipped check).

### Envelope

```json
{
  "schema_version": 1,
  "operation": "diagnose",
  "producer": "devbase-diagnose",
  "capabilities": ["diagnose.known-files", "diagnose.neighbor-compatibility"],
  "request_id": "<echoed id or null on invalid id>",
  "scope": {"project": "<resolved abs path or raw/null>", "format": "0.2.0", "verbose": false},
  "status": "ok|issues|unknown|invalid_request|internal_error",
  "complete": true,
  "data": {
    "required": {"files": [], "components": [], "tools": [], "checks": []},
    "requested": {"project": "<input path>", "verbose": false},
    "available": {"files": [], "tools": []},
    "checked": []
  },
  "diagnostics": []
}
```

- `required` arrays are sorted strings: required known files (`taskfile.yml`, `lefthook.yml`, `.devbase/config.toml`,
  `.devbase/manifest.json`, `.devbase/gates.toml`), selected components, required tool names and profile check keys
  when derivable from readable inputs; empty arrays mean not derivable, not absence of requirements.
- `requested` echoes the requested project path and verbose flag. `available.files` contains
  `{"path": relative, "state": "regular|missing|unreadable|unsafe|invalid|unknown"}` for each required file;
  `available.tools` contains `{"name": tool, "state": "found|missing|unknown"}` only from PATH/metadata lookup, never
  execution.
- `checked` is ordered `taskfile`, `config`, `manifest`, `gates`, `tools`, `neighbor`, each
  `{"name": name, "state": "passed|failed|unknown|skipped"}`. No other check names are added in v1.
- Capabilities are fixed for v1. Readers accept additive unknown object fields in v1 but reject unknown major versions,
  missing required fields, wrong types, extra stdout text or a second document.

### Diagnostics

Each diagnostic is an object with required fields `code`, `phase`, `class`, `fact`, `action`, `retryable`,
`safe_to_continue`, `requires_user`, and optional `detail` only with `--verbose`.

- `class` is `project|environment|tool|evidence|unknown`. `phase` is
  `request|project|files|config|manifest|gates|tools|neighbor|internal`.
- `fact` is a stable sanitized fact reference (path/field/tool/check), never raw file content, environment value,
  secret or parser excerpt. `action` is a safe textual recommendation code/sentence; no action is executed.
- `safe_to_continue` is `{"allowed": bool, "scope": "none|diagnose"}` and never authorizes Task or tool execution.
  Diagnostics are sorted by phase order, then `code`, then `fact`.
- Stable primary codes: `TASKFILE_MISSING`, `MANIFEST_INVALID`, `MANIFEST_UNSUPPORTED`, `TOOL_MISSING`,
  `NEIGHBOR_INCOMPATIBLE`. Supporting codes: `CONFIG_INVALID`, `MANIFEST_MISSING`, `GATES_INVALID`, `LEFTHOOK_MISSING`,
  `CONFIG_MISSING`, `GATES_MISSING`, `UNSAFE_PATH`, `FILE_UNREADABLE`, `FILE_TOO_LARGE`, `NEIGHBOR_UNKNOWN`,
  `UNKNOWN_FACT`, `INVALID_REQUEST`, `INTERNAL_ERROR`.
- Consistent response rules: `invalid_request` has one `INVALID_REQUEST` diagnostic and all checks skipped/unknown;
  `internal_error` has one `INTERNAL_ERROR` diagnostic, no partial secret-bearing detail; `issues` with a proven cause
  keeps all other proven causes and adds `NEIGHBOR_UNKNOWN`/`UNKNOWN_FACT` when some check is unverifiable, with
  `complete = false`.

## Decisions

- Implement one standalone script using only stdlib (`argparse`-free or controlled parser, `json`, `tomllib`, `os`,
  `stat`, `pathlib`, `hashlib` not required). Embed frozen 0.2.0 component-to-executable/check tables so required
  checks come from the exact selected component catalog (not arbitrary gates keys), and required executables follow
  actual check commands rather than tool labels (for example `go.fmt` -> `gofmt`, `python.pytest` -> `uv`,
  `rust.rustfmt`/`rust.clippy` -> `cargo`, `rust.nextest`/`rust.deny` -> `cargo` plus subcommand, `docs.markdownlint`
  -> `markdownlint-cli2`). Accept explicit and compact `[tier_end]` gates shapes without requiring `[profile_checks]`,
  while never emitting arbitrary keys or data from those files. Never import the engine or read runtime files or copy
  secrets/raw content into diagnostics.
- Read only plain regular files inside the resolved project using no-follow checks for every path component,
  `O_NOFOLLOW`/`O_NONBLOCK`, regular-file `fstat`, bounded byte reads and a fixed maximum (1 MiB). Reject symlinks,
  FIFOs, devices, sockets, directories, path escapes and oversized files as unsafe/unknown. Do not invoke Git or touch
  the index.
- Safe Git metadata reads validate the allowed role, exact name and location before opening any pointer or control file
  (`.git` gitfile, `commondir`, `config`, `config.worktree`, `worktrees/<id>/gitdir`, peer worktree `.git`). They
  reject path escapes, symlink components, non-regular files, multiple hard links, reserved index/split-index names and
  index/split-index inode identities before opening; unsafe targets are never opened or followed.
- Neighbor static evidence: the resolved project root is the trusted boundary. Any `.git` gitdir/commondir/worktree
  registration/config path that resolves outside it, crosses a symlink, is not a plain regular file/directory, or uses
  unsupported metadata/config constructs is opaque: emit `NEIGHBOR_UNKNOWN` without reading outside the root. A
  positive neighbor proof must use a real registered linked worktree nested inside that root and verify the reciprocal
  link (the worktree `.git` file names the registered gitdir and the registered `gitdir` file names that same worktree
  `.git`). With a trusted tree set, `NEIGHBOR_INCOMPATIBLE` is emitted only when simple direct Git config files (no
  `include`, `includeIf`, unsupported syntax or unsupported value) prove an effective top-level `core.hooksPath`
  (`[core]`, not a `[core "subsection"]` key such as `core.other.hooksPath`) for at least one registered worktree that
  differs from the expected shared `<common>/hooks` path, including a relative path resolving differently per worktree.
  Complex or ambiguous config syntax yields `NEIGHBOR_UNKNOWN`, never a false incompatibility. Differing bytes of the
  four shared files, personal-config presence, unexecuted Lefthook effective groups, extra wrappers, index sharing or
  any unreadable/opaque config are not proof and yield `NEIGHBOR_UNKNOWN`. A valid single-worktree metadata set with no
  sibling and no proved hooks-path conflict may pass the neighbor check; a registered sibling without a proved conflict
  remains unknown.
- Preserve all existing outputs by adding no code to `scripts/devbase.py`, `scripts/devbase_hooks.py`,
  `remote/taskfile.yml`, hooks, tasks or runtime. The CLI is the only new production path.
- Negative-control design: tests call the diagnostic under a Python audit hook that raises on write/open-for-write,
  `os` mutation, socket/DNS and subprocess/exec events, and run the CLI subprocess with PATH containing only trap
  executables plus a private temporary HOME/XDG/TMP. Tests snapshot contents, modes, inodes, link counts and mtimes
  (including synthetic split-index base) before and after; no mtime restoration is allowed.
- Rejected alternatives: importing `devbase.py`/runtime helpers (forbidden by pre-Task independence and would drag in
  execution); running `git status`/`git worktree list`/`mise`/`lefthook`/project `--version` (write, execution and
  network risk); guessing from mtimes, stderr or exit 201 (unknown boundaries); adding a new Task or changing existing
  JSON channels (out of scope and would make the diagnostic depend on Task).

## Risks / Trade-offs

- The frozen 0.2.0 capability table can drift from future catalogs; versioned `scope.format = "0.2.0"` and explicit
  `UNKNOWN_FACT` boundaries keep this bounded and require review when catalog changes.
- Static sibling analysis proves only a direct trusted-root `core.hooksPath` conflict. Byte differences in shared
  files, personal config compatibility, effective Lefthook groups, extra wrappers, launchers, Git hooks path included
  from opaque config and index sharing remain unknown without executing Git/Lefthook.
- A diagnostic run may miss concurrent changes between reads; it reports only bounded observed facts and never claims
  task readiness or repair authorization.

## Migration Plan

No migration is required for existing projects. Callers can invoke the script directly before Task with an explicit
project and request ID, validate the strict envelope/producer/request ID/version/status/exit combination, and treat any
interruption, unknown or malformed response as failure. Parallel documentation/protocol tests and integration
sync/gates follow the frozen contract in this design.
