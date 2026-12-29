# Design

## Context

The 0.3.0 tag still uses a 3,370-line implementation with a tier table by default and an opt-in
MIT-specific evaluator. Skills invoked the same policy from check, pre-push and full. In each
recorded run 381 entries were allowed and 31 denied before product tests. Of those 31, 14 were
sharp or libvips variants, 12 were lightningcss, four were pathspec occurrences and one was certifi.
These counts are a regression fixture shape, not an assessment of those packages.

## Goals / Non-Goals

Provide a visible assessment without taking release authority from maintainers. Replace bespoke
analysis with open-source tools, using the existing task, language and report channels. Leave
choice of LICENSE, tool pins, whole-project governance in consumers, security enforcement, cache
integrity and permissions for external actions alone. Do not copy any private project inventory.

## Decisions

1. Preserve core.license-policy and dev:check-core-license-policy as compatibility names. Keep the
   selected reporting step in pre-push and full, outside fast and commit hooks. Keep existing mapped
   command validation. The adapter handles scanner timeouts, missing executables, nonzero exits,
   incomplete metadata and bad output. Surface them as incomplete with a reason and return success
   for the scheduled audit. Emit warnings even in quiet CI. Bound execution and output. Never
   swallow a user cancellation, a broken trusted runtime or an unrelated gate failure. Avoid
   blanket ignore-error switches, shell fallbacks and CI-wide continue-on-error.
2. Trial the installed Trivy 0.77.0 for local license inventory including dev dependencies and
   license files. In an isolated npm example the default run saw only the MIT project file.
   Including development dependencies also found an MPL-2.0 tool. Neither run determined actual
   distribution or compatibility. Compare manifests, declared project tools, lock ownership and
   available artifact evidence with observed coverage. Report gaps rather than writing new parsers.
3. Prove a ready-made compatibility provider offline before replacing the old path. Flict is a
   candidate, not an approved dependency. Compare supported license expressions, direction of use,
   underlying data version, handling of unknowns and evidence for intended use. Require a real
   supported example with a documented expected outcome, a differing pair and an unsupported case.
   Require explicit uncertainty on unsupported scopes. A pairwise result applies only to its stated
   assumptions. Never derive legal certainty from a scanner category. If no provider satisfies
   these constraints, report the gap before integration. Do not silently ship inventory alone,
   add a mandatory network service or write a new evaluator.
4. Keep a small offline adapter at the current pack entrypoint. Record provider/version, project
   license source, component and version, occurrence paths, usage and delivery evidence, assessment,
   possible obligations, reason and next action. Group duplicates without hiding distinct contexts.
   Report scan completeness independently from findings. An unknown or failed assessment is never
   summarized as zero problems. Do not emit credentials, source excerpts or raw diagnostic dumps.
5. Remove the canonical policy table, embedded allow/deny decisions, MIT-only evaluation and manual
   exception workflow. Retire policy-specific report formats explicitly. Preserve known legacy config
   without rewriting it. Identify ignored clauses by name and retain required lock coverage expectations.
   Keep the MIT file template and its conflict checks independent. Preserve verification of every
   executable input and remove obsolete filenames from verified runtime lists. Existing pins stay intact.
6. Treat gate inclusion as scheduling. A validly selected report runs, but a negative assessment or a
   missing scanner does not fail the task. The gate graph itself must remain valid. Independent checks
   for secrets, vulnerabilities, supply integrity, lint, formatting and tests retain their existing exits.
   No automatic permission to merge, publish, mutate dependencies or replace a license follows.

## Risks / Trade-offs

- A silent scan failure looks green. Verify visible partial and failed states in captured task and CI output.
- An upstream tool may cover fewer ecosystems. Publish observed coverage for npm, pnpm, Python, Cargo,
  Go, Bun and external tools. Keep unsupported entries visible. Do not claim parity without evidence.
- An existing project may rely on the old exit code. Publish the behavior change before adoption.
  Keep separate project rules visible to their owners. No hidden switch back to mandatory enforcement.
- Prior specifications name historical blocking behavior. The delta replaces policy-specific requirements
  and updates affected scenarios. Preserve historical archives and unrelated pin and security contracts.

## Migration Plan

1. Rehearse a 0.3.0 to candidate update in a disposable consumer with a project-owned LICENSE, legacy policy
   and multiple locks. Use the reviewed Task include, a verified source and existing synchronization.
2. Check local Task wrappers, AGENTS.md, metadata preparation, CI matrices and publication jobs for
   independent blockers. Document separate owner action where needed. Updating DevBase alone cannot
   override those commands. Do not modify real projects or execute a release.
3. Run the same fixture twice, prove no drift and demonstrate both the warning and a real failing test.
   Roll back by restoring the prior reviewed base, matching pins and manifest together. Old pins restore
   the former blocking behavior.
