# Proposal

## Why

A consumer cannot currently diagnose a cold or broken DevBase setup before loading Task, Lefthook, mise or the DevBase
runtime. Those loaders can execute project commands or write state, while `git status` and even
`git --no-optional-locks` can update split-index metadata. Existing JSON output is limited to `dev:measure` and does
not provide one fail-closed read-only diagnostic document with required, requested, available and checked facts
separated.

## What Changes

- Add a standalone standard-library diagnostic entry `scripts/diagnose.py`, runnable as `python3 -I -B`, which reads
  only known DevBase 0.2.0 project files and a fixed capability catalogue without importing the runtime or engine,
  starting tools, reading Git's index, using the network or writing files.
- Define and enforce one UTF-8 JSON v1 document on stdout for every handled invocation, including bad arguments,
  malformed files, unsupported versions, unsafe paths and `--verbose`, with deterministic exit codes and an external
  fail-closed validation rule.
- Report all provable simultaneous causes among missing Taskfile, invalid manifest, missing required tool and
  statically provable incompatible sibling worktree, while representing unverifiable facts as `unknown` and separating
  `required`, `requested`, `available` and `checked`.
- Bound reads to plain regular files under the resolved project root with size limits and no symlink/special-file
  following; keep raw file contents, environment values, parser excerpts and secrets out of JSON and stderr
  diagnostics.
- Add isolated tests in `tests/test_diagnose.py` with disposable synthetic projects, private environment, real negative
  controls for writes, network and execution, and unchanged existing JSON/stdout channels.
- Defer the protocol test suite and EN/RU documentation to the parallel owner after the contract is frozen, and leave
  shared docs, skill, changelog, manifest/sync, aggregate gates, verify and commit to the integrator.

## Capabilities

### New Capabilities

- `diagnostics`: read-only pre-Task diagnostics with a fail-closed JSON v1 contract, declared unknown boundaries, safe
  known-file reads and negative-control guarantees.

### Modified Capabilities

None.

## Impact

Owned implementation paths: `scripts/diagnose.py`, `tests/test_diagnose.py`, and this change's artifacts. No existing
task, hook, engine, runtime, manifest schema or output channel is modified. The parallel documentation/protocol owner
uses the frozen contract in `design.md`; integration work is listed as deferred tasks. Out of scope: automatic repair,
recommendations execution, future hook expectation/self-test work, file-metadata comparison beyond the declared base,
consumer/Vibe changes, publication and archive.
