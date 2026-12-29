# Tasks

Start from the post-prek baseline before allow-project-config-edits. Work in order.
One owner serializes shared files, generated outputs, caches and evidence. Each slice
owns its matching test fixtures, EN/RU docs and baseline entries. Use disposable
consumers only. Keep both passing and failing evidence. No edits to archive history.

## 1. Run DevBase tests from a locked environment

- [x] 1.1 Own root pyproject.toml, uv.lock, mise.toml, taskfile.yml, .gitignore,
  AGENTS.md, README.md, core/tools.toml, stacks/ci/, .github/, self-hosted generated
  files and `tests/test_{toolchain,ci_*,dogfood_gates,stack_python,docs_examples}.py`.
  Capture original discovery and subtest coverage. Prepare pytest and xdist with
  uv for local use and the existing CI jobs. Switch discovery without losing cases.
  Move the root pytest pin assertions to the uv lock in the same step as removing
  the redundant root mise entry. Preserve the standalone catalog option.
  Verify clean locked setup, license and version evidence, offline serial execution
  without global pytest, missing or stale dependencies, and an unrelated CI caller.
  On a clean runner, prove fast resolves test imports with ty without executing tests.
  Run the named suites and verify generated files against the reviewed source.

## 2. Convert the DevBase suite and remove duplicated work

- [x] 2.1 Own `tests/test_{base_source,remote_includes,isolated_runtime,task_isolated,runtime*,offline_project}.py`,
  tests/remote_target.py and tests/conftest.py as needed.
  Convert to pytest. Isolate worktrees, caches, Git bindings and ports. Compare
  both Git object formats, bad pins, offline use, damaged sources, hooks and failure
  cases in serial and multi-worker runs. Retain the real README flow.
- [x] 2.2 Own `tests/test_{compact_gates,devbase_core,dogfood_gates,manifest_layout}.py`,
  `tests/test_{templates_hooks,project_tombi,tombi_uv,shell_shfmt}.py`. Replace repeated process
  launches for pure permutations with native pytest cases. Run these modules both
  ways. Compare Task launch counts for the two original 136-launch cases combined.
  Prove actual execution order, failure propagation, measurements and staged behavior.
- [x] 2.3 Own `tests/test_{stack_*,ci_*,pack_license,security,toolchain}.py`. Convert
  to pytest and run serially and concurrently. Retain real positive and negative tool
  checks, offline CI fixtures and separate blocking and advisory outcomes.
- [x] 2.4 Own `tests/test_{bootstrap_*,devbase_skill,docs_examples,planning_rules}.py`
  and remaining test helpers. Convert all remaining DevBase cases. Verify rendered
  projects, inherited rules, docs examples, offline Tauri and docs-site checks with
  and without workers. Check the entire suite for residual TestCase and discovery use.

## 3. Deliver pytest and xdist in the Python starter

- [x] 3.1 Own templates/bootstrap/python/, templates/agents/python.md, stacks/python/,
  affected CI templates and generated outputs, skills/devbase/, and matching bootstrap,
  stack, toolchain, CI, docs and skill tests. Deliver native greeting tests, locked dev
  tools and one selected pytest check. Render two project names. Check both locks,
  clean setup, independent fast type checking and offline serial and parallel tests.
  Run the CLI without test packages.
  Verify actual tier invocation counts, a failing assertion, no new test hook, idempotent
  sync, preserved project overrides and explicit opt-out in a separate consumer.

## 4. Enable and verify default parallel execution

- [x] 4.1 Own root and starter pytest settings, Taskfiles, tests/, AGENTS.md, README.md
  and changelog/{en,ru}.md. Choose bounded defaults from measured runs. Compare case
  IDs and results in serial and repeated parallel runs, accounting for each original
  case and subtest. Test worker failure, missing xdist, broken collection and empty
  selection in disposable fixtures. Verify public test tasks, affected tiers and
  debugging commands, with no silent skips, retries or automatic serial fallback.
- [x] 4.2 Own verification evidence and this checklist. Validate this change and all
  OpenSpec items strictly. Run required gates under the applicable evidence rules.
  Time the real final task full on the reference host and report test duration,
  total wall time, worker count, comparison with 317.85 seconds and any gap to
  60 seconds. Identify remaining costs if above target. Verify implementation against
  each scenario and obtain independent review of the final candidate. Recheck fixes.

## Workflow follow-up

- Keep specification sync, archive, commit and publication subject to separate explicit authorization.
