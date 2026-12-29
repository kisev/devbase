# Tasks

## 1. Runtime and entrypoints

- [x] 1.1 Core owner after Tombi: own `scripts/devbase.py`, `remote/taskfile.yml`, root `taskfile.yml`,
  `stacks/core/**`, `stacks/shell/checks.toml`,
  `tests/test_{base_source,devbase_core,offline_project,remote_includes}.py`
  and `tests/test_runtime.py`. Implement external verified inventory, setup, restore, sync migration, native Task
  dispatch and offline nested calls. Test with these unittest modules: main advance, tags, both SHA formats,
  exact restore, concurrent publication, cold and tampered caches, conflict protection, drift and tier overrides.
  Serialize engine and Task edits here. Expose `dev:hook`, `dev:hook-check` and `dev:staged` for 1.2.
- [x] 1.2 Hook owner after interface agreement with 1.1: own `scripts/devbase_hooks.py`, `remote/lefthook.yml`,
  root `lefthook.yml`, `templates/hooks/**`, `tests/test_{templates_hooks,shell_shfmt,project_tombi,runtime_hooks}.py`.
  Provide offline native remote installation, preflight, direct guard and selected staged execution. Core owns
  the imports, fingerprint inclusion and CLI binding. Run those unittest modules with real Git and Lefthook
  for empty commits, cold caches, no transport, both matchers, linked worktrees, project jobs, alternate index,
  changed remote and invalid config. Serialize actual root installation with integration.

## 2. Consumers of the interface

- [x] 2.1 CI owner after 1.1 contract: own `stacks/ci/files/**`, `tests/test_ci_contracts.py`,
  `tests/test_ci_workflows.py` and `tests/test_security.py`. Export verified `DEVBASE_SOURCE` and
  `DEVBASE_TASKFILE` before Task, use the exact engine, require `runtime_sha256`, check selected security
  keys and retain cold database failures. Run those unittest modules with malformed provenance, dirty checkout,
  pinned no-op and absent component cases. Leave generated outputs to 3.1.
- [x] 2.2 Bootstrap owner after 1.1 and 1.2 contracts: own `scripts/bootstrap.py`, `templates/bootstrap/**`,
  `templates/agents/**`, `templates/examples/**` and `tests/test_bootstrap*.py`. Render native includes,
  local CI override, offline guard and one setup without required source path. Run bootstrap unittest discovery
  across all templates and prove exact state, repeat sync and project file protection. Coordinate entrypoint
  snippets before documentation.
- [x] 2.3 Check contract owner after 1.1 dispatch agreement: own `tests/test_stack_*.py`,
  `tests/test_pack_license.py` and `tests/test_toolchain.py`. Exercise the selected runtime catalog, standalone
  policy, tools and hooks through these modules with offline fixtures. Preserve prior negative coverage and
  coordinate any shared fixture requests with 1.1.
- [x] 2.4 Documentation owner after contracts stabilize: own `README*`, `AGENTS.md`, `docs/**` except both
  `reference/baseline.md`, `changelog/{en,ru}.md`, `stacks/*/README.md` and `tests/test_docs_examples.py`.
  Explain trust, migration, restoration, hook installation, CI override and recovery in both languages.
  Run the docs examples module and compare localized commands. Do not edit skill files.
- [x] 2.5 Hook owner after 1.2: own `skills/devbase/**` and `tests/test_devbase_skill.py`.
  Align skill guidance with the runtime, setup and offline hook contracts. Verify with the skill test
  module before handing these paths to integration.

## 3. Integration

- [x] 3.1 Core owner after 1 and 2: serialize `.devbase/**`, `.github/**`, both baseline pages, this change
  and remaining integration fixtures. Refresh generated destinations exclusively via sync. Verify actual
  self-hosting and pinned source in separate stages to avoid self-reference. Run unittest discovery,
  `openspec validate --all`, `task fast`, `task pre-push`, `task full` serially. Record commands, exit codes
  and durations in both baselines, then run advisory OpenSpec verification and address critical findings.
  Track the earlier stacks deltas before any future archive. No publication or archive.

## Advisory verification on 2026-12-22

All eight tasks are complete. The review mapped 22 added or modified requirements and 72 scenarios to
implementation and test evidence. No critical findings remain. The bilingual baselines record all three gates.

- `scripts/devbase.py:944-1045`, `remote/taskfile.yml:10-118` and `tests/test_runtime.py` cover publication,
  exact restoration, concurrent sync, pre-execution integrity checks and migration.
- `scripts/devbase_hooks.py:42-155`, `tests/test_runtime_hooks.py`, `tests/test_shell_shfmt.py` and
  `tests/test_project_tombi.py` cover offline launch, worktrees, index selection and staged checks.
- `scripts/devbase.py:1450-1535` and `scripts/devbase.py:1752-1786` enforce selected checks and gate mappings.
  Stack, CI, security, license and bootstrap suites cover the declared tiers and generated entrypoints.
- The disposable self-host clone passed setup, a real commit with the installed hook, pinned check and pinned
  no-op sync. The original checkout kept its existing Git hook.
- The removal of the floating shell fallback was checked against `scope-shell-shfmt/specs/stacks/spec.md:44`
  and `remote/lefthook.yml:4`. The canonical baseline is pending. Archive `scope-shell-shfmt` and
  `scope-tombi-checks` before this delta, following the order in `design.md`.
