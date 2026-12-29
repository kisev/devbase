# Design

## Context

`check` reads the gate file directly. `gates`, `measure` and the tier runner share a second
call site. Both already have the selected checks from the verified source.

## Goals / Non-Goals

Normalize compact input at both call sites before existing validation. Leave explicit arrays, task
dispatch, bootstrap, component selection and provenance unchanged.

## Decisions

- Pass the selected checks to the file loader. Activate expansion only for `tier_end`. Accept only
  `required`, `tier_end` and optional `profile_checks` in compact mode. Require exactly `fast`
  and `pre-push` endpoints in nondecreasing order. Equal boundaries describe equal tiers.
  Names survive insertions better than numeric indices.
- Require unique task names. Reject empty, whitespace, assignment, flag and recursive tier names
  before dispatch. Resolve each endpoint against the same ordered list. No implicit appending.
- Infer only missing entries by exact selected `task_name`. Preserve explicit project wrappers,
  even when the generated name also appears. Reject malformed mappings and enforce license placement
  on the effective task. Reuse existing validation for coverage in `full`.
- Keep independent offline Task invocations. Batching may suppress `run: once` dependencies or
  reuse stale dynamic variables. Network discovery and automatic gate repair would undermine
  reproducibility.

## Risks / Trade-offs

- Non-prefix ordering or repeated commands require explicit arrays. Test both representations.
- Moving an endpoint changes scope. Compare all expanded sequences during migration.
- No list can recover a deleted project-only requirement. Review the diff against the prior gate.

## Migration Plan

Opt in after syncing a supporting base. Compare ordered tiers and mappings before replacing arrays.
Restore the explicit file before rolling back the base.
