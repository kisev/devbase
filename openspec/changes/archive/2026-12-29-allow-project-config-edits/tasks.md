# Tasks

After modernize-devbase-testing and before make-core-preset-optional.
One author serializes shared paths, fixtures, caches and evidence. Each slice owns its
matching tests and examples. Exercise migration in disposable Git projects. Do not edit
consumers or historical plans. Preserve prek, advisory licensing and verification rules.

## 1. Deliver settings through the Task include

- [x] 1.1 After the runtime and testing changes, own remote/taskfile.yml, scripts/devbase.py, core/,
  stacks/python/files/ruff.toml.tmpl and
  `tests/test_{devbase_core,base_source,offline_project,runtime,remote_includes}.py`.
  Prove the Taskfile selection and reviewed source path with a fresh Ruff project and no
  .devbase directory. Exercise setup, dry-run, sync and offline check. Verify a committed
  120-column override, a target update from py312 to py313 and Git reconciliation. Test
  unchanged bytes, repeated offers, dirty destinations and refusal before writes or execution
  on mismatched source inputs. Run the named suites.

## 2. Run native tiers and pinned CI

- [x] 2.1 After 1.1, own taskfile.yml, .github/, remote/, scripts/{devbase,task_isolated}.py,
  core/, stacks/, packs/, .pre-commit-config.yaml and
  `tests/test_{compact_gates,dogfood_gates,ci_*,runtime*,isolated_runtime,task_isolated,pack_license,security,project_tombi,stack_*,templates_hooks}.py`.
  Expose native tiers through core.gates in the existing catalog. Exercise direct check calls
  with core.gates excluded, with no tier tasks and with a project-owned pre-push hook.
  Prove missing or failing direct checks stay visible, and custom CI requirements stay intact.
  Test the default selection, a missing full mapping and a workflow calling a missing tier.
  Run direct Python, Tombi, actionlint, zizmor and security checks without tier tasks.
  Inject a missing binary and a failing linter. Confirm failures propagate without a tier error.
  Move tool overrides and CI inputs
  to standard locations. Prove real task order, measurement, offline behavior, required
  failures, advisory-only findings, Tombi opt-out and no CI writes. Exercise wrong checkout,
  damaged runtime and a missing required task. Run the named suites with pytest. Preserve
  locked CI preparation for DevBase and the Python starter before offline test tiers.

## 3. Migrate the shipped examples and retire the legacy path

- [x] 3.1 After 2.1, own .devbase/, taskfile.yml, remote/, scripts/, templates/, stacks/,
  core/, .github/, affected root configs, tests/, AGENTS.md, README.md, docs/{en,ru}/,
  skills/devbase/ and changelog/{en,ru}.md. Convert self-hosting and bootstrap templates,
  record how later specification sync updates any obsolete Purpose text about Lefthook remotes,
  keep archive history unchanged,
  remove legacy readers, writers and manifest-only tests, and document migration, rollback
  and repeated explicit refreshes. Exercise each generated project, native hooks and Git
  conflict cases including staged changes, ignored paths, links, tracked deletions and
  unrelated dirty files. Verify the Python starter still runs pytest with xdist once per
  longer tier and custom projects can still exclude pytest. Check old pins independently and run the complete test suite.
  Verify current setup and sync create no private project state.

## 4. Integrated acceptance

- [x] 4.1 After 3.1, own only this checklist and the execution report. Run openspec validate
  allow-project-config-edits --strict and openspec validate --all --strict. Verify all
  scenarios, run the applicable gates including real task full, and obtain independent
  review of the final candidate. Record commands, durations, skips and findings. Recheck
  affected behavior after fixes. No new gate or CI job.

## Workflow follow-up

- Keep specification sync, archive, commit and publication subject to separate explicit authorization.
