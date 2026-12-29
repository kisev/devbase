# Tasks

Queue position 3, after replace-license-policy-with-advisory-audit and before allow-project-config-edits.
Serialize shared files and apply the verification rules in force on the reviewed base.
One author owns the change and its task boxes. Serialize all writes to the same checkout,
shared Task cache, evidence pages and generated files. No edits to consumers or archived changes.

Each task that changes runtime inputs or templates also owns the corresponding .devbase/manifest.json
and affected self-hosted outputs in sequence. Preview and review only the intended self-sync diff,
apply via the documented local sync, then require another sync to report No changes and dev:check to pass.
Use a disposable copy if uncommitted local work could be affected.

## 1. Shorten the simple check path

- [x] 1.1 No functional dependency. Own scripts/devbase.py, `tests/test_{runtime,offline_project,devbase_core}.py`,
  docs/{en,ru}/reference/cli.md and changelog/{en,ru}.md. Dispatch plain reviewed argument lists directly after
  existing verification. Preserve complex command behavior and Tombi follow-up. Run the named unittest modules
  and a disposable Task consumer with Ruff and Tombi, logging tool arguments and subprocess counts. Verify
  zero nested Task invocations for literal checks, refusal before launch on unselected or corrupt inputs,
  correct project paths with spaces and nonzero public status for tool failures and missing tools.

## 2. Retire obsolete generation

- [x] 2.1 After 1.1, own scripts/devbase.py,
  `tests/test_{devbase_core,offline_project,compact_gates,stack_go,templates_hooks}.py`,
  `tests/test_{base_source,runtime,project_tombi}.py`
  and docs/{en,ru}/reference/components.md.
  Remove obsolete multi-task generation and template-only handling while retaining safe retirement of old files,
  verified catalog validation and a minimal fallback for complex commands. Replace output-string assertions
  with public behavior checks. Run those modules and show that Go substitution, markdown globs, pipeline
  failures, staged jobs and Tombi overrides still behave correctly. Report eliminated code and launch counts
  relative to 0.3.0. Reject relocation of the old dispatcher into another language or file.

## 3. Retire the standalone diagnostic

- [x] 3.1 After 2.1, own `scripts/diagnose.py`, `tests/test_diagnose{,_docs,_protocol}.py`, README.md,
  docs/{en,ru}/{README.md,how-to/diagnose.md,reference/diagnostics.md,reference/cli.md},
  skills/devbase/{SKILL.md,references/foundation.md} and changelog/{en,ru}.md. Remove the script,
  dedicated tests, JSON v1 guidance and standalone pages. Replace live links with brief troubleshooting
  guidance and document the breaking change. Keep historical evidence. Verify no live callers or broken
  links, including skill references. Exercise a missing and a malformed Taskfile in disposable copies,
  confirm normal offline dev:check and hook errors remain visible, and run tests.test_docs_examples,
  tests.test_devbase_skill, tests.test_runtime_hooks and tests.test_dogfood_gates.

## 4. Replace the hook runtime with prek

- [x] 4.1 After 3.1, own `scripts/{devbase,devbase_hooks,tombi_uv,bootstrap}.py`, `remote/`, `core/tools.toml`,
  `stacks/`, `templates/{bootstrap,hooks,examples,agents}/`, `mise.toml`, `taskfile.yml`, `lefthook.yml`,
  `.pre-commit-config.yaml`, `.devbase/{config,gates}.toml`, the affected job definitions under `.github/`,
  `tests/`, `README.md`, `AGENTS.md`, `docs/{en,ru}/`, `skills/devbase/` and `changelog/{en,ru}.md`.
  Deliver selected native entries, switch validation, bootstrap and explicit installation to pinned prek,
  remove all Lefthook dispatch, migration and corresponding test-only machinery. Preserve the verified Task
  source path and publish the reviewed migration and rollback procedure with the staged uv limitation.
  Verify clean tool installation and startup, run the affected unit, bootstrap, docs and integration suites,
  and exercise the self-hosted configuration in disposable repositories. Demonstrate that selected hooks
  still work after removing the old launcher and that an explicit missing config fails validation.
- [x] 4.2 After 4.1, own `tests/test_{templates_hooks,runtime_hooks,remote_includes,project_tombi}.py`
  and the corresponding bilingual baseline evidence. Run real Git commits with correct and incorrect
  staged files, a partially staged first commit, spaces, missing tools and unselected components.
  Check restoration after ordinary failures, native shell, Go and Tombi behavior and retained uv checks
  in fast and full. In separate fixtures exercise the same YAML with prek and pre-commit, a failing
  commit-msg check, an empty-commit push to a local bare remote and an explicit stock migration without
  double execution. Demonstrate native chaining on a disposable pre-existing hook and verify the
  documented upgrade avoids duplicating checks. Preserve existing project tasks. Record versions, commands,
  observed counts and exits.

## 5. Integrated acceptance

- [x] 5.1 After 4.2, own only this checklist and the execution report. On the final checkout run
  openspec validate simplify-devbase-runtime --strict and openspec validate --all --strict.
  Verify implementation against each scenario, run the mandatory local gates under the applicable evidence
  rules including a real task full, and obtain independent review of the exact candidate. Report commands,
  durations, failures, skips and findings. Recheck affected behavior after fixes. No new gate or CI job.

## Workflow follow-up

- Keep specification sync, archive, commit and publication subject to separate explicit authorization.
