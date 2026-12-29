# diagnostics Specification

## Purpose

Diagnose a cold or broken DevBase setup before loading Task or the runtime. Report verified facts and unknowns
in a single JSON document without writing files, executing project tools or using the network.

## Requirements

### Requirement: Diagnostic entry runs read-only before Task

DevBase MUST provide a standalone standard-library entry `scripts/diagnose.py` runnable with `python3 -I -B` that reads
only known 0.2.0 project files and a fixed capability catalogue. It MUST NOT import the engine or runtime, start tools,
access the Git index, use the network, or write files.

#### Scenario: Autonomous invocation without tools or runtime

- **WHEN** the diagnostic runs in a synthetic project with a PATH containing only trap executables for Task, mise,
  Lefthook, Git and project tools
- **THEN** it emits its JSON result without invoking any trap executable, importing runtime code, contacting the
  network or changing project, Git, cache, HOME, XDG or temporary files

#### Scenario: Index metadata and mtime stay untouched

- **WHEN** a project contains a split-index base and the diagnostic inspects known files
- **THEN** it never invokes Git or opens the index, and the index base's bytes and mtime remain unchanged without being
  restored

### Requirement: Safe bounded reads refuse unsafe inputs

The diagnostic MUST read only plain regular files inside the resolved project root with bounded size and MUST refuse
symlinks, symlink parents, special files, path escapes and oversized inputs without following or reading them.

#### Scenario: Unsafe and special paths fail closed

- **WHEN** a known file is a symlink, has a symlink parent, is a directory, FIFO, socket or device, escapes the project
  root or exceeds the bounded read size
- **THEN** the diagnostic reports a safe path/evidence failure or unknown, does not follow or read the target, and does
  not include raw contents or parser excerpts

#### Scenario: Git pointers are opened only for their allowed role

- **WHEN** a Git pointer or control file has an unexpected name/location, is a symlink, special file, escapes the
  trusted root, has multiple links, or resolves to an index/split-index identity
- **THEN** the diagnostic refuses before opening it, does not read or redirect through that path and reports
  unknown/unsafe without touching the index

### Requirement: One fail-closed JSON v1 document per handled invocation

Every handled invocation MUST write exactly one valid UTF-8 JSON v1 object to stdout containing producer, capabilities,
request ID, scope, status, complete, data and diagnostics. Handled errors and verbose mode MUST still emit one
document, and stderr MUST stay sanitized.

#### Scenario: Damaged files produce issues with exit one

- **WHEN** a handled run finds malformed TOML or JSON, an unsupported manifest version, a truncated manifest, an
  invalid config or gates shape or an unsafe path
- **THEN** stdout contains exactly one JSON v1 object reporting every provable cause as `issues` (or `unknown` when no
  cause is proven), `complete` is false when any check remains unknown, and the exit code is 1 without trailing text

#### Scenario: Request and internal failures produce exit two

- **WHEN** the entry receives invalid arguments, a missing project, an invalid UTF-8 argument, an invalid request ID or
  an unexpected internal exception
- **THEN** stdout contains exactly one safe UTF-8 JSON v1 object with status `invalid_request` or `internal_error`,
  `complete = false`, safe null/echo fields and exit code 2, with no raw invalid bytes, raw input or traceback

#### Scenario: External caller rejects malformed or mismatched responses

- **WHEN** an external caller observes an interrupted producer, missing output, two JSON documents, trailing
  non-whitespace, wrong `schema_version`, wrong `operation`, foreign `request_id`, invalid status/type/complete
  combination or nonzero exit with an apparent success document
- **THEN** the caller MUST treat the attempt as failed and MUST NOT reuse a previous document or infer success from
  stderr, exit code alone or a partial result

#### Scenario: Existing channels stay unchanged

- **WHEN** this change is inspected against existing `dev:measure`, `dev:hook-check`, hooks and engine output
- **THEN** those commands, their JSON shapes and their stdout/stderr behavior are unchanged

### Requirement: Facts and unknown boundaries are separated

The diagnostic MUST separately report `required`, `requested`, `available` and `checked` facts, return every provable
simultaneous cause in one run, and mark unverifiable facts `unknown` rather than guessing from indirect evidence.

#### Scenario: Four simultaneous causes are all reported

- **WHEN** a synthetic project has no root Taskfile, a truncated manifest, a selected component whose required tool is
  absent from PATH and a real registered nested sibling worktree whose direct config proves a conflicting shared
  `core.hooksPath`
- **THEN** the result contains all four proven cause diagnostics, status `issues`, complete true and non-zero exit 1,
  and does not hide a later cause behind an earlier one

#### Scenario: Shared-file byte differences alone are not incompatibility proof

- **WHEN** a trusted registered sibling differs only in bytes of `taskfile.yml`, `lefthook.yml`, manifest or config and
  no direct config proves a conflicting hooks path
- **THEN** the result does not emit `NEIGHBOR_INCOMPATIBLE`, reports the neighbor evidence as unknown and does not
  claim `ok`

#### Scenario: Only top-level core.hooksPath can prove conflict

- **WHEN** Git config contains a subsection key such as `[core "other"] hooksPath`, an unsupported include, or
  complex/ambiguous syntax instead of a direct top-level `core.hooksPath`
- **THEN** the diagnostic does not treat it as `core.hooksPath` or emit false `NEIGHBOR_INCOMPATIBLE`; it reports
  unknown neighbor evidence where compatibility cannot be statically proved

#### Scenario: Required checks and executable names come from the 0.2.0 catalog

- **WHEN** valid config selects components and gates use compact `[tier_end]` without `[profile_checks]` or explicit
  arrays
- **THEN** `required.checks` comes from the exact selected 0.2.0 check catalog, `required.tools` lists actual required
  executables (for example `go.fmt` requires `gofmt`, `python.pytest` requires `uv`, `rust.rustfmt` requires `cargo`),
  arbitrary gates keys are not emitted and gates still pass shape validation

#### Scenario: Untrusted or external Git paths stay unknown

- **WHEN** Git metadata or a worktree registration points outside the resolved project root, crosses a symlink, is
  special/opaque or fails the reciprocal registration check
- **THEN** the diagnostic does not follow or read that path and reports `NEIGHBOR_UNKNOWN`

#### Scenario: Unknown evidence never becomes success

- **WHEN** a required known file is unreadable, a sibling worktree cannot be proved compatible without unavailable
  index/opaque metadata, or a capability cannot be determined
- **THEN** the result includes an `unknown` diagnostic, sets `complete = false` with status `unknown` or `issues` when
  proven causes also exist, and never reports `ok`

#### Scenario: Secrets and raw contents stay out of output

- **WHEN** known files contain token-like values, malformed parser excerpts or personal data
- **THEN** neither stdout JSON diagnostics nor stderr contain those values, raw file contents, environment dumps or
  exception reprs; verbose mode adds only sanitized detail

### Requirement: Real negative controls prove no write, network or execution

Tests MUST intercept file mutation, socket/DNS activity and subprocess/exec calls with a real audit hook or equivalent,
use trap executables, and snapshot affected metadata and state for success and handled-error cases.

#### Scenario: No hidden mutation passes tests

- **WHEN** a diagnostic run succeeds or returns a handled failure
- **THEN** no write/network/exec audit event or trap marker exists and all snapshotted bytes, mtimes, inodes, link
  counts and directory listings are unchanged, without restoring mtime afterward
