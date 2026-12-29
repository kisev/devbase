# Tasks

Start here to avoid repeated verification in subsequent changes. Use existing acceptance rules
until the revised evidence policy is approved and its controls are demonstrated.
One author owns the change and its task boxes. Serialize all writes to the same checkout,
shared Task cache, evidence pages and generated files. No edits to consumers or archived changes.

## 1. Prove what the local entrypoints cover

- [x] 1.1 No dependency. Own tests/test_dogfood_gates.py and tests/test_compact_gates.py.
  Extend recording fixtures for public and mapped commands, exact order, offline arguments, working directory,
  differing boundaries, wrapper-only failure and stop-on-first-failure. Preserve real task definitions.
  Verify with python3 -m unittest tests.test_dogfood_gates tests.test_compact_gates -v and confirm the current
  13/16/16 calls, identical long sequences, and refusal to count the divergent case as covered.

## 2. Use one complete local run

- [x] 2.1 After 1.1, own AGENTS.md, openspec/config.yaml, skills/devbase/, docs/{en,ru}/,
  changelog/{en,ru}.md and associated `tests/test_{devbase_skill,docs_examples,planning_rules}.py`.
  Reconcile active checklist guidance, focused iteration, self-hosted final coverage, timing and honest reporting.
  Keep copyable consumer obligations and published evidence intact. Verify the three named test modules,
  a skipped required tool, a changed wrapper and a fresh full run whose actual test count is reported once.
  Compare suite durations and invocation counts against the recorded pair. Do not edit historical checklists.

## 3. Integrated acceptance

- [x] 3.1 After 2.1, own only this checklist and the execution report. On the final checkout run
  openspec validate deduplicate-devbase-verification --strict and openspec validate --all --strict.
  Verify implementation against each scenario, run the mandatory local gates under the applicable evidence
  rules including a real task full, and obtain independent review of the exact candidate. Report commands,
  durations, failures, skips and findings. Recheck affected behavior after fixes. No new gate or CI job.

## Workflow follow-up

- Keep specification sync, archive, commit and publication subject to separate explicit authorization.
