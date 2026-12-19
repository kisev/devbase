# Planning rules

**Language:** English | [Русский](../../ru/explanation/planning-rules.md)

DevBase ships OpenSpec authoring rules as copyable fragments under
[`templates/planning-rules/`](../../../templates/planning-rules/). They make a change decomposable into small,
independently mergeable tasks and safe for parallel implementation.

Every task in `openspec/changes/<change>/tasks.md` MUST declare:

- **Owned paths** — concrete files or narrow globs the task may write; parallel tasks need disjoint write sets and a
  path has one owner.
- **Dependencies** — task IDs that must land first, or `none`; dependencies are acyclic.
- **Contract** — interface/contract changes (or the existing contract relied on), with producer and consumer tasks.
- **Acceptance tests** — concrete test targets and the verification commands for the slice.
- **Serialization points** — shared or generated files (CLI registries, manifests, schemas, generated artifacts) with a
  single owning task or explicit ordering.
- **Verification** — the commands that must pass for the task to be complete.

Tasks are **vertical, independently mergeable slices**, not horizontal layers. Ceremony is proportionate: a small local
fix may use a minimal record stating changed paths and verification (plus `skip_specs: true` with a reason when no
observable spec behavior changed), while a shared behavior change requires full proposal, delta specs, design review
and all planning fields. Overrides and deviations from shared behavior are recorded in the project's OpenSpec change.

Closeout includes the advisory `openspec-verify-change` (`opsx verify`) implementation-vs-artifacts review alongside
`openspec validate --all` and operator review. Before archiving, run the verify skill, fix CRITICAL findings and record
the result in the change or closeout record. Verify is advisory only, not a required task gate or CI step: `task full`
and `openspec validate --all` remain mandatory, and verify never authorizes commit or archive without the operator. If
the skill is missing, enable it with `openspec config profile` and `openspec update`. The copyable fragments in
`templates/planning-rules/`, together with `AGENTS.md` and the governance docs, are the inherited-project channel for
this guidance because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`.

Copy the fragments directly:

- [task-record.fragment.md](../../../templates/planning-rules/task-record.fragment.md) — one task record.
- [change-record.fragment.md](../../../templates/planning-rules/change-record.fragment.md) — change-level planning
  summary.

A complete valid example lives in
[`templates/examples/example-change/`](../../../templates/examples/example-change/); `tests/test_planning_rules.py` checks
that all fields are present and that copying it into a temporary OpenSpec project passes `openspec validate --all`.
