# Design

## Context

The 0.3.0 root taskfile delegates to dev:fast, dev:pre-push and dev:full. The compact declaration
in .devbase/gates.toml ends fast at task 13 and pre-push at the last of 16 tasks.
tests/test_dogfood_gates.py already runs entrypoints against recording leaves.
AGENTS.md still requests three live invocations and openspec/config.yaml points Apply at an archived checklist.

## Goals / Non-Goals

Reduce repeated local work with the current tools. Keep the public commands, real full acceptance,
independent verification, hook behavior and separately required hosted jobs. No process manager,
test selection service, persistent cache, network calls or new required gate.

## Decisions

1. Reuse the existing recording fixture to compare ordered leaf calls including arguments, offline mode,
   effective directory, tier-specific behavior and stop-on-error. The expanded names alone do not prove
   equivalence. Exercise changed wrappers directly and fall back to individual runs if in doubt.
2. Run focused tests on edits. For final acceptance use the stable tree, including uncommitted inputs,
   selected base, index where relevant, tool versions and environment. Cite actual output of public full,
   including tests and OpenSpec. Report any skips with reasons. A matching commit alone is insufficient.
   Use the existing review report. Neither a timing probe nor an earlier branch run establishes acceptance.
3. Replace unconditional repeats in self-hosted instructions only. Keep the ability to call each tier.
   Keep inherited rules for other projects. Fix the archived checklist reference to point at the active
   change. Historical evidence stays as recorded. Do not edit archived changes.
4. Establish before and after suite invocation counts on equivalent clean inputs. Compare elapsed suite
   time separately from wall clock. One run previously took about 450 seconds, so deduplication alone
   cannot make the full suite fast. Use standard unittest durations during an already required run when
   available to identify remaining costs. No separate benchmarking suite.

## Risks / Trade-offs

- False equivalence hides a wrapper failure. Test a wrapper-only failure and changed compact boundaries.
- Timing fluctuates. Acceptance uses executions and coverage, with elapsed time as supporting evidence.
- A required check is skipped for a missing tool. Report the gap and rerun with the tool before acceptance.

## Migration Plan

First establish the controls under the previous verification rules. Apply the evidence rule only after
the controls pass and this procedure is approved. Revert to separate runs on uncertainty. No consumer migration.
