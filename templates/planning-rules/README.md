# DevBase planning rules

These fragments are the copyable OpenSpec authoring rules shipped by DevBase. They make an OpenSpec change
decomposable into small, independently mergeable tasks that can be implemented in parallel without write conflicts.

Use them with `openspec/changes/<change>/proposal.md`, `design.md`, `tasks.md` and `specs/<capability>/spec.md`.
Every task record MUST declare:

- **Owned paths** — the concrete files or globs the task may write.
- **Dependencies** — task IDs that must land first, or `none`.
- **Contract** — interface/contract changes, or the contract the task relies on.
- **Acceptance tests** — the tests that prove the task's behavior.
- **Serialization points** — shared or generated files that require a single owner or ordered writes.
- **Verification** — the commands run to check the task.

Tasks MUST be **vertical, independently mergeable slices**, not horizontal layers. Parallel implementation is allowed
only when the tasks have disjoint write sets.

Rules are proportionate to the change size: small local fixes may use a minimal record that names changed paths and
verification, while changes to shared behavior still require full delta specs and design review. See
[ceremony.md](ceremony.md).

## Fragments

- [owned-paths.md](owned-paths.md) — path ownership per task and write-set disjointness.
- [dependencies.md](dependencies.md) — task dependencies and ordering.
- [contracts.md](contracts.md) — contract and interface changes.
- [acceptance-tests.md](acceptance-tests.md) — acceptance tests and verification.
- [serialization-points.md](serialization-points.md) — serialization points for shared and generated files.
- [vertical-slices.md](vertical-slices.md) — vertical, independently mergeable slices.
- [ceremony.md](ceremony.md) — full planning versus minimal change records.
- [commits.md](commits.md) — copyable Conventional Commits 1.0.0 rule for DevBase and inherited projects.
- [changelog.md](changelog.md) — copyable multilingual changelog rule for DevBase and inherited projects.
- [task-record.fragment.md](task-record.fragment.md) — copy-pasteable task record.
- [change-record.fragment.md](change-record.fragment.md) — copy-pasteable change planning record.

## Commit convention

Every subsequent commit in DevBase and in consuming or generated projects follows Conventional Commits 1.0.0. Copy
[commits.md](commits.md) into the project's guidance or OpenSpec workflow. The rule is a documented convention, not a
new required hook, task, CI check or tool, and existing history is not rewritten.

## Changelog convention

Every project maintains a multilingual changelog: per-locale `changelog/en.md` and `changelog/ru.md` plus a root
`CHANGELOG.md` language chooser linking both, with new locales added as `changelog/<locale>.md` with language-switch
links. Use Keep a Changelog-style sections (`Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`,
`Removed`, `Security`) and human-written user-visible entries on changes; commit messages follow Conventional Commits
1.0.0, but no automatic generator, tool or new required gate is added. Copy [changelog.md](changelog.md) into the
project's guidance or OpenSpec workflow; generated projects receive initial files from the bootstrap common skeleton
and inherit the rule through composed agent instructions.

## Advisory pre-archive verification

These copyable fragments are the inherited-project channel for the advisory OpenSpec verify closeout: consuming projects
copy the fragments (and the agent/governance guidance) into their own `AGENTS.md` and OpenSpec workflow because sync does
not manage `AGENTS.md`, docs or `openspec/config.yaml`.

Before archiving or declaring a change ready, run `openspec-verify-change` (`opsx verify`) as an advisory
implementation-vs-artifacts check, fix CRITICAL findings and record the result in the change or closeout record. Verify
is explicitly advisory, not a required task gate or CI step: `task full` and `openspec validate --all` remain mandatory,
and verify never authorizes commit or archive without explicit operator confirmation. If the skill is missing, enable it
with `openspec config profile` and `openspec update`.

A complete example change using all fields lives in
[`templates/examples/example-change/`](../examples/example-change/).
