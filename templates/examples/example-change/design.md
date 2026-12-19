# Design

## Context

This example change demonstrates every DevBase planning field on a small feature: a greeting formatter with a CLI and
locale lookup. It is copied into a temporary OpenSpec project in the test suite, so it must stay schema-valid and free
of project-specific paths.

## Decisions

### D1. Contract first, then parallel consumers

Task `1.1` introduces the public contract
`greeting.render.format_greeting(name: str, locale: str = "en") -> str` together with the CLI entrypoint and its
tests. Task `1.2` adds locale lookup behind that contract, and task `1.3` documents the shipped behavior. Consumers
depend on the contract task rather than redefining the interface.

### D2. Single owner for the shared manifest

`pyproject.toml` is a shared/generated manifest and therefore a serialization point. Task `1.1` is its single owner
for the change because the console entrypoint belongs to the contract slice. Other tasks must not edit it.

### D3. Vertical slices

Each task delivers a testable behavior slice: rendering plus CLI, locale behavior, and user-facing documentation. No
task is a horizontal "all tests" or "all docs" layer.

### D4. Advisory verify closeout

Before archiving or declaring the change ready, run the advisory `openspec-verify-change` (`opsx verify`)
implementation-vs-artifacts check, fix CRITICAL findings and record the result. Verify is not a required task gate or CI
step; `task fast`, `task full` and `openspec validate --all` remain mandatory. If the skill is missing, enable it with
`openspec config profile` and `openspec update`.

### D5. Rejected alternatives

- Horizontal split into model, CLI, tests and docs tasks was rejected because no slice would be independently mergeable
  and the shared manifest would have multiple writers.
- A single large task was rejected because it hides the contract dependency and prevents parallel work on locales and
  docs.
- Adding network translation downloads was rejected; greeting rendering stays deterministic and offline.

## Risks and mitigations

- Contract drift between rendering and locale lookup: task `1.2` declares the unchanged contract and adds its own
  acceptance test; `task fast` runs both test files.
- Example validation could regress: the DevBase test copies this change into a temporary OpenSpec project and runs
  `openspec validate --all`.
