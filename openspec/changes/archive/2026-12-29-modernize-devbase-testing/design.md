# Design

## Context

All seven deltas use the synced main specifications at `373ac18` as their base.
At `373ac18`, both discovery engines collected the same 484 case identifiers across
34 modules. This gives a migration baseline, not evidence that parallel execution works.
Two compact-gate tests launched Task 136 times. The remote include suite runs a whole
class twice for different upstream Git object formats.

## Goals / Non-Goals

Preserve each behavior, including failed commands and offline use, while reducing elapsed
time and test scaffolding. Keep the public Task entry points and ordered gate execution.
No custom scheduler, timing service, new CI job or changes to existing consumers.

## Decisions

1. Put pytest 9.2.0 and a compatible pytest-xdist in the uv development group and
   commit resolved locks for DevBase and the Python starter. Keep application dependencies
   empty. Keep mise responsible for Python and uv. Avoid a second pytest installation in
   either project. Other consumers retain their standalone tool option and exclusions.
2. Prepare with `uv sync --locked` in local onboarding and before relevant CI tiers.
   Use explicit project opt-in for CI setup, scoped to these projects. Run the verified
   test environment offline with a locked invocation. Keep `uv run pytest` for the
   generic component, setting locked/offline options locally for the two adopters.
   Route starter `task test` through the selected check. Set pytest options once in
   project configuration. A global runner could miss the project plugin.
3. Start with a bounded worker count and measure before tuning. Keep the two-test
   starter small, with two workers by default. Document `-n 0` for debugging.
   Task-level parallelism would need a separate partition of the suite and could
   repeat expensive setup. Give each test its own writable Git, hooks, Task and tool
   state. Use ephemeral loopback ports. Serialize access to any unavoidable shared
   resource. Do not retry flaky cases into a pass.
4. Switch discovery first, then replace TestCase inheritance and manual setup with
   ordinary assertions, fixtures, tmp_path, monkeypatch and parametrization where useful.
   Keep subprocesses for actual integration boundaries. Exercise pure permutations
   directly and retain real order, error and trust checks. Preserve SHA-1 and SHA-256
   coverage wherever object format can affect behavior.

## Risks / Trade-offs

- Parallel collection can diverge. Use stable case identifiers and ordering. Compare
  serial and parallel results, accounting for old subtests and consolidated cases.
- A generated lock can drift when the project name changes. Exercise distinct valid
  names, verify both locks and prepare test fixtures from local cached packages offline.
  Never download in tests or silently fall back to a global executable.
- Disk contention and tool startup may limit speedup. Use pytest durations and actual
  wall time on the same host. Include setup conditions and report failures. A faster
  partial run does not count toward the goal.

## Migration Plan

Migrate on the post-prek baseline before `allow-project-config-edits`. Use the current
selection and gate files until that change moves them to the Taskfile. Leave old pins
and existing applications untouched. Roll back by restoring the matching prior test,
configuration, lock, template and CI revisions together.
