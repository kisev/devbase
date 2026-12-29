# Design

## Context

See `proposal.md`. `validate_gates_data` serves `gates`, `measure`, `check` and the tier runner. Compact gates already
reject a mapping to another generated `dev:check-*` task and enforce tier boundaries using declared check tiers. Explicit
gates only check mapping membership in any tier and `full`, so they accept a foreign generated task and do not enforce
the selected license policy boundary. The core engine must stay free of license-pack logic.

## Goals / Non-Goals

**Goals:** reject foreign generated mapping targets in both forms before dispatch; preserve project wrappers and the
check's own generated task; enforce the selected license check's declared tiers in explicit arrays through a narrow
declarative contract; keep other explicit checks independent and ordered/repeated as before; actionable diagnostics.

**Non-Goals:** generic equality of all profile tiers in explicit arrays, automatic rewriting of gates, resolving wrapper
contents statically, pack logic in the engine, consumer changes and publication.

## Decisions

- Keep identity validation generic: for each selected check, a mapping value beginning with `dev:check-` must equal
  `check.task_name`. Apply the same rule in compact expansion and explicit validation, including the gates path in the
  diagnostic. Any non-`dev:check-*` target is an allowed project wrapper; the check's own generated task is allowed.
- Add one optional boolean contract field `strict_tiers` to `checks.toml`/`ProfileCheck` (default false). When true for
  a selected check, explicit validation checks the effective mapping target and any separately scheduled own generated
  task against every declared tier: present in all declared tiers and absent from undeclared tiers. Mark only
  `core.license-policy` with `strict_tiers = true` in `stacks/core/checks.toml`; its tiers are `pre-push` and `full`, so
  the rule forbids `fast`. The engine never names the license check or pack.
- Compact gates keep their existing prefix-based validation for all non-fast checks; the new strict declaration applies
  to explicit validation without imposing tier equality on other profile checks in explicit arrays. Other explicit
  arrays keep independent tiers, repetition and order.
- Separately scheduled own generated task means `check.task_name` appears in `required`, `fast`, `pre-push` or `full`;
  absence is allowed when a project wrapper is mapped. A mapping to a foreign generated task is rejected by identity
  before tier checks so a misplaced foreign target cannot hide behind placement.
- Diagnostics include gates path, check key, task kind/name and declared tiers; compact placement reports mapped
  violations before generated violations and includes both when both fail. A foreign generated mapping outside
  `required` still names the gates path and key without echoing the rejected value. No gate file is rewritten.
- Default explicit gate generation applies legacy fast-to-`pre-push` expansion only to non-strict checks; a
  `strict_tiers` check is emitted only in its declared tiers so the generated file validates.
- The advisory migration path reads the project's installed runtime with `dev:gates`/`dev:check`, or runs a verified
  target DevBase engine directly with `gates --project ... --devbase ...` before transition. The target command is
  offline, writes no gates and executes no wrapper or task. Wrapper coverage is verified by execution, including a
  negative control where the real policy fails and the wrapper must not report success.
- Rejected alternatives: hardcoding `core.license-policy` in the engine; applying all checks' declared tiers to explicit
  arrays (would reject valid independent projects and contradict the CI generic-validation contract); resolving wrapper
  contents statically (not decidable; use an integration execution test).

## Risks / Trade-offs

- Existing test fixtures that place the selected license mapping only in `full` or in `fast` become invalid by design;
  update them to include the license task in `pre-push` and `full` and keep negatives strict.
- Project wrappers remain trusted at validation time; their actual coverage is checked by a separate disposable-project
  integration test that executes the wrapper and reaches the generated license task.

## Migration Plan

Run `gates` or `check` without writing files to list invalid mappings or placement. For a foreign generated target, map
the selected check to its own generated task or a project wrapper. For the selected license policy, place the mapped
task and any separately scheduled `dev:check-core-license-policy` in `pre-push` and `full`, outside `fast`. Excluding
`core.license-policy` removes the requirement.
