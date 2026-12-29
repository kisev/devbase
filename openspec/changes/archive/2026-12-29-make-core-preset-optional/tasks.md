# Tasks

Requires allow-project-config-edits and its root Taskfile contract. Keep the approved verification rules.
One author owns the change and its task boxes. Serialize all writes to the same checkout,
shared Task cache, evidence pages and generated files. No edits to consumers or archived changes.

Each task owns its affected self-hosted outputs in sequence. Review the intended Git diff, verify setup
preserves customized settings and run dev:check without creating local delivery state.
Use a disposable copy if uncommitted local work could be affected.

## 1. Resolve the requested component set

- [x] 1.1 After the delivery change, own scripts/devbase.py, remote/taskfile.yml, taskfile.yml,
  `tests/test_{devbase_core,bootstrap_contract,compact_gates}.py`,
  docs/{en,ru}/reference/{config,components}.md
  and changelog/{en,ru}.md. Implement explicit presets and backward-compatible selection across setup,
  validation, native hook delivery and upgrade preview. Run the named modules against omitted and
  empty legacy profiles, explicit core, explicit empty presets with Ruff, a Python preset with shell formatting
  minus pytest, a membership change, mixed keys and unknown inputs. Compare Taskfile inputs with actual
  delivered files, tasks and prek jobs. Preserve implicit core for historical inputs.

## 2. Deliver an independent component end to end

- [x] 2.1 After 1.1, own scripts/devbase.py,
  `tests/test_{runtime,runtime_hooks,offline_project,templates_hooks,devbase_skill,docs_examples}.py`,
  skills/devbase/, README.md, AGENTS.md, docs/{en,ru}/ and changelog/{en,ru}.md.
  Exercise the real supported Task include and hook path in a disposable offline fixture. Complete minimal
  prerequisite handling and publish both selection examples. Run the named modules. Verify first setup
  and sync work with no tier tasks or mappings. Run Ruff directly and via prek, including an invalid file.
  Select core.gates separately and prove all three tiers require real coverage without installing a push hook.
  Verify repeated setup preserves overrides, staged Ruff lint and format run, and license,
  EditorConfig, CI and unrelated core jobs are absent. Verify a missing Ruff binary and invalid existing gate
  mapping remain visible failures. Deselect Ruff and prove the offer drops Ruff while retaining
  the project's settings and custom hook entries for review. Compare a migrated 0.3.0 fixture and the
  unchanged self-hosted selection.

## 3. Integrated acceptance

- [x] 3.1 After 2.1, own only this checklist and the execution report. On the final checkout run
  openspec validate make-core-preset-optional --strict and openspec validate --all --strict.
  Verify implementation against each scenario, run the mandatory local gates under the applicable evidence
  rules including a real task full, and obtain independent review of the exact candidate. Report commands,
  durations, failures, skips and findings. Recheck affected behavior after fixes. No new gate or CI job.

## Workflow follow-up

- Keep specification sync, archive, commit and publication subject to separate explicit authorization.
