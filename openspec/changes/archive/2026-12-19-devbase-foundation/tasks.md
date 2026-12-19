# Tasks

## 1. Repository foundation

- [x] 1.1 Create the DevBase layout (`core/`, `stacks/`, `scripts/`, `templates/`, tests, README, AGENTS.md) and
  configure OpenSpec project rules in `openspec/config.yaml`. Verify: `openspec validate --all` passes and a fresh
  checkout contains the agreed layout.
- [x] 1.2 Add the canonical tool baseline table and `mise.toml`/Taskfile conventions for DevBase itself (hooks,
  `dev:sync`, `dev:check`, `dev:measure`). Verify: `task --list` exposes the contract tasks and `task hooks` installs
  hooks in the DevBase checkout.

## 2. Profiles

- [x] 2.1 Define the profile catalog (`core`, `docs`, `shell`, `python`, `rust`, `node`) and `.devbase/config.toml`
  parsing with project exclusions/extensions. Verify: unit tests cover profile selection, unknown profile rejection,
  additive composition and project override round-trip.
- [x] 2.2 Ship stack profile templates for the audit baseline (editorconfig, yamllint, tombi, markdownlint/mdformat,
  shellcheck/shfmt, ruff/ty, rustfmt/clippy, oxlint/oxfmt) with documented knobs and defaults. Verify: each
  profile renders deterministic files and unselected profiles produce no artifacts.

## 3. Sync and drift detection

- [x] 3.1 Implement `scripts/devbase.py` with `sync`, `check` and `measure` subcommands, dry-run, manifest/hash tracking
  and explicit base revision in `.devbase/manifest.json`. Verify: tests prove idempotence, dry-run writes nothing,
  repeated sync is a no-op and manifest round-trips.
- [x] 3.2 Implement local-edit protection: sync refuses to overwrite a managed file modified outside DevBase and reports
  the conflicting path; add explicit resolution behavior. Verify: tests cover modified managed file refusal, removed
  managed file recreation and project-owned file preservation.
- [x] 3.3 Wire the local Taskfile include contract (`.devbase/taskfile.yml` plus project-owned `taskfile.yml`) and
  `lefthook` integration after a local prototype confirms merge semantics. Verify: an offline test project runs
  `dev:sync`, `dev:check` and its own task with no network access.

## 4. Gate tiers

- [x] 4.1 Encode the `fast`/`pre-push`/`full` tier contract and validation that every existing required check maps to at
  least one tier. Verify: tests reject a tier mapping that drops a required check and accept a repartition that preserves
  `full`.
- [x] 4.2 Enforce deterministic commit hooks in generated templates: no LLM/OCR command in `pre-commit`; document the
  separate review stage. Verify: generated hooks contain no generative review job and hook validation passes.
- [x] 4.3 Add timing capture for tiers (`dev:measure`) so before/after measurements are repeatable. Verify: a run reports
  per-tier and per-task durations in a machine-readable format.

## 5. Planning rules and governance

- [x] 5.1 Ship the OpenSpec planning rule fragments (owned paths, dependencies, contract, acceptance tests, serialization
  points, vertical slices) as DevBase templates/documentation. Verify: an example change using the rules includes every
  field and passes `openspec validate`.
- [x] 5.2 Document the meta-spec relationship for consuming projects: reference DevBase specs and record deviations in
  the project's OpenSpec change. Verify: the documented workflow covers adoption and update without duplicated shared
  requirements.

## 6. Docs, tests and gates

- [x] 6.1 Write README/AGENTS documentation in the repository's language rules: how to add DevBase to a project, how to
  sync/check, what is managed vs project-owned, and how to run the DevBase gates. Verify: docs examples run against a
  fixture project.
- [x] 6.2 Run the DevBase gates and `openspec validate --all`; record the baseline. Verify: all pass with no skipped tests
  and no secret material in fixtures.

## 7. Hardening before consuming-project adoption

- [x] 7.1 Replace git-HEAD-only provenance with a deterministic content fingerprint of the base inputs and retain the git
  revision only as diagnostic metadata. Verify: tests prove that a self-source commit with unchanged content does not
  create `STALE_BASE`, dirty source content is represented, and a changed template produces a new fingerprint and an
  explicit sync requirement.
- [x] 7.2 Make the selected toolchain installable in a clean environment: correct registry identifiers and missing pins
  (including markdownlint and mdformat), and verify that each selected binary starts. Verify: clean installation and
  invocation succeed with no unresolved registry entry or unset shim.
- [x] 7.3 Extend profiles from rendered configuration to executable check contracts: required checks, invocations and tier
  mappings for every profile. Verify: Python declares and runs all of its selected lint/format/type checks, Rust lint
  includes clippy, and validation rejects any required profile check missing from `full`.
- [x] 7.4 Wire DevBase's own `fast`, `pre-push` and `full` tasks to the actual required lint, format, type, validation and
  test commands; fix existing ruff format/lint findings and markdownlint/mdformat configuration issues. Verify: every
  command named by the selected profiles runs and succeeds, not only the unit test suite.
- [x] 7.5 Re-record the baseline with exact commands, exit codes and durations, including ruff, the selected Python type
  checker (ty),
  markdownlint, mdformat, YAML/TOML/shell checks, OpenSpec, lefthook and sync checks. Verify: the baseline is green only
  when all required commands pass; no failed command is hidden by a passing unit-test summary.
- [x] 7.6 Re-run `openspec validate --all` after the hardening artifacts and implementation land, and document the
  readiness gate for the separate `vibe` adoption change. Verify: validation passes and no consuming repository was
  modified as part of this hardening.

## 8. Component model and self-dogfooding

- [x] 8.1 Make templates and checks first-class components grouped by profile presets: extend `.devbase/config.toml`
  with `components`/`exclude_components`, reject unknown and mandatory exclusions, render only selected components'
  artifacts and hook snippets, and record selected components in the manifest. Verify: tests cover single-component
  selection, profile-preset equivalence, exclusion, unknown/mandatory component rejection and manifest round-trip.
- [x] 8.2 Move profile checks and hook snippets to component granularity (`component` field in
  `stacks/<profile>/checks.toml`, per-component hook snippets), generate tasks only for selected components, and
  validate gates against selected component checks. Verify: generated taskfile and lefthook contain only selected
  components; profile presets still declare Python ruff/ty and Rust rustfmt/clippy checks.
- [x] 8.3 Switch DevBase's own `.devbase/config.toml` to the component model (core preset plus explicit docs/python
  components it uses, no unused shell components), resync so unneeded managed files are removed, and update Taskfile and
  gates. Verify: `task dev:sync -- --dry-run` is a no-op, `task dev:check` passes and generated `dev:check-*` tasks
  match selected components only.
- [x] 8.4 Update component/adoption/dogfooding documentation and tests, re-record the baseline, and run `task full` plus
  `openspec validate --all`. Verify: documented example selects individual components and runs against a fixture; all
  gates are green; no consuming repository is modified.
- [x] 8.5 Replace the `python.mypy` component with `python.ty` using Astral ty: ship `ty.toml` with Python 3.12 and
  `.devbase` exclusion, declare and run `ty check .` in `fast` and `full`, pin `ty = "1.5.0"` in the canonical table and
  DevBase `mise.toml`, remove the mypy component, template, check and tool pin. Verify: `ty check .` and clean toolchain
  install/invocation succeed; generated tasks, gates, docs and baseline use `python.ty` and `dev:check-python-ty`, and
  `openspec validate --all` passes.
- [x] 8.6 Limit the Node profile to `node.oxlint` and `node.oxfmt`: remove the Prettier component, template, check,
  hook and canonical pin, and make oxfmt the required formatter. Verify: generated Node tasks and hooks contain only
  oxlint and oxfmt, `openspec validate --all` passes, and all gates and baseline remain green.

## 9. Bilingual Diátaxis documentation

- [x] 9.1 Restructure documentation into localized `docs/en/` and `docs/ru/` trees with Diátaxis
  `tutorials/`, `how-to/`, `reference/` and `explanation/` sections and language-switch links. Keep the root
  `README.md` a short English entrypoint linking to localized indexes. Verify: indexes and links are valid, and stale
  old-path references are removed.
- [x] 9.2 Move runnable component/adoption examples into the tutorial/reference pages with matching Russian mirrors
  and update documentation fixture tests to execute them. Verify: the fixture selects individual components and all
  documentation tests pass.
- [x] 9.3 Move the baseline evidence into localized `reference/baseline.md` pages, update all links, and run `task full`
  plus `openspec validate --all`. Verify: baseline commands and durations stay intact; documentation markdownlint and
  mdformat checks pass; no consuming repository is modified.

## 10. Single-tool YAML lint and formatting

- [x] 10.1 Replace `docs.yamllint` with `docs.ryl`: ship a migrated `.ryl.toml` template, declare `ryl check .` and
  `ryl format --check .` checks in `fast`/`full`, add per-component YAML hooks, and pin `aqua:owenlamont/ryl` `0.30.1` in
  the canonical table and `mise.toml`. Verify: rendered config parses/passes tombi format, ryl check/format commands
  succeed, and tests cover lint/format profiles and generated `dev:check-docs-ryl-*` tasks.
- [x] 10.2 Pilot the migration from `.yamllint.yml` to `.ryl.toml`, compare lint diagnostics, remove yamllint from
  DevBase components/templates/hooks/pins, and update DevBase config, gates, taskfile and documentation (en/ru). Verify:
  only ryl handles YAML; `task dev:sync -- --dry-run` is a no-op, `task dev:check` passes, and docs tests execute the
  updated component example.
- [x] 10.3 Re-record the localized baseline with ryl commands/exit codes/durations, clean-install the toolchain, and run
  `task full` plus `openspec validate --all`. Verify: all gates pass; no consuming repository is modified.

## 11. OpenSpec verify workflow guidance

- [x] 11.1 Promote the advisory OpenSpec verify workflow to agents and inherited projects

  - Owned paths: `AGENTS.md`, `README.md`, `docs/en/**` (excluding baseline), `docs/ru/**` (excluding baseline),
    `templates/planning-rules/**`, `templates/examples/example-change/**`, `openspec/config.yaml`,
    `openspec/changes/devbase-foundation/specs/governance/spec.md`, `openspec/changes/devbase-foundation/tasks.md`,
    `tests/test_planning_rules.py`, `tests/test_docs_examples.py`
  - Dependencies: none; existing foundation governance requirements remain unchanged by name.
  - Contract: document `openspec-verify-change` (`opsx verify`) as advisory pre-archive implementation-vs-artifacts
    verification with CRITICAL findings fixed and the result recorded; keep tests, `task fast`/`pre-push`/`full` and
    `openspec validate --all` required; do not add a verify gate or CI step; document skill availability via
    `openspec config profile` and `openspec update`; expose copyable inherited-project guidance through planning-rule
    fragments and docs because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`; keep archive
    operator-only and archive order foundation -> license-policy -> base-source unchanged.
  - Acceptance tests: `tests/test_planning_rules.py` and `tests/test_docs_examples.py` assert the advisory verify
    workflow across AGENTS, README, EN/RU governance, EN/RU planning-rules and adoption/update/tutorial docs,
    planning-rule fragments, config archive guidance, example change and foundation governance spec, including
    EN/RU fenced-block parity; no network or secrets.
  - Serialization points: `openspec/changes/devbase-foundation/tasks.md`,
    `openspec/changes/devbase-foundation/specs/governance/spec.md` and `openspec/config.yaml` are owned by this task;
    no other task writes them for this change.
  - Verification: `mdformat --check` and `markdownlint-cli2` on changed markdown; `ruff format --check` and
    `ruff check` on changed tests; `python3 -m unittest tests.test_planning_rules tests.test_docs_examples -v`;
    `task fast`; `task dev:check`; `openspec validate --all`.
