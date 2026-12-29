# Tasks

## 1. Guard CI tasks before engine launch

- [x] 1.1 Add an early `CI` pair guard to the embedded entrypoint in `remote/taskfile.yml` so all DevBase engine tasks
  fail before ref parsing, source acquisition, runtime cache access, engine launch or writes when `DEVBASE_SOURCE` or
  `DEVBASE_TASKFILE` is missing, incomplete or not a matching local `<source>/remote/taskfile.yml` pair; verify with
  isolated `mise exec` targeted remote-include tests.
  - Owned paths: `remote/taskfile.yml`.
  - Dependencies: none.
  - Contract: guard runs inside the DevBase command, not Task include loading or project tasks; preserve non-CI local
    behavior and existing #5 root checksum, digest, exact-commit, setup rejection and pinned launch checks.
  - Acceptance tests: `tests/test_remote_includes.py` cases for missing/incomplete/mismatched pair, E71 failed sync
    with unchanged manifest/tree, project-only task unaffected, verified self-hosted clean sync `No changes`, drift
    sync refused without writes, and existing checksum/target/raw tests.
  - Serialization: only this change owns `remote/taskfile.yml`; neighbor #10 owns hooks and
    `tests/test_runtime_hooks.py`, disjoint from this write set.

## 2. Regression coverage and handoff verification

- [x] 2.1 Verify with isolated `mise exec` the direct composite action check/sync, pinned engine clean-noop/drift tests
  and #5 source verification tests; run `openspec validate guard-ci-pair-before-engine`, `git diff --check` on owned
  paths, confirm no root checksum or neighbor files changed, and record the modified `remote/taskfile.yml` SHA-256 for
  independent review.
  - Owned paths: `tests/test_remote_includes.py`, `tests/test_base_source.py`, `tests/test_ci_workflows.py`,
    `openspec/changes/guard-ci-pair-before-engine/`.
  - Dependencies: task 1.
  - Contract: no network, real hooks, shared cache, consumer edits, staging, commits, sync, fast, full, validate --all
    or verify; existing composite and self-hosted paths remain intact.
  - Acceptance tests: targeted isolated test suites pass, OpenSpec delta validates, diff check is clean and the
    reported SHA-256 matches the final `remote/taskfile.yml`.

## 3. Integration work

- [x] 3.1 Update shared English/Russian documentation, skill guidance and `Unreleased` changelog for the verified CI
  source pair, pre-engine refusal and Task include boundary. Owned paths: `docs/`, `skills/devbase/`, `changelog/`.
  Depends on task 2. Acceptance: `tests.test_docs_examples` and `tests.test_devbase_skill` pass and formatting checks
  cover changed Markdown.
- [x] 3.2 Refresh managed provenance through standard local sync, require a second `No changes`, run
  `mise exec -- task fast`, `openspec validate --all`, status, diff check and resource inspection, and keep the root
  Taskfile checksum unchanged. Owned paths: `.devbase/manifest.json`, shared verification state. Depends on 3.1.
  Serialization: integration owner only after both parallel changes stop writing. Acceptance: clean sync no-op, fast
  and OpenSpec validation pass, and no root checksum or neighbor code changes.

## 4. Direct CLI CI guard correction

- [x] 4.1 Add the engine-level CI guard in `scripts/devbase.py` before project/source access: require matching local
  `DEVBASE_SOURCE`/`DEVBASE_TASKFILE`, explicit matching `--devbase`, reject `--remote` and `setup`, and keep sync
  pinned to `No changes` or fail-closed refusal without writes. Update `proposal.md`, `design.md`, `specs/sync/spec.md`,
  shared EN/RU docs, skill guidance and `Unreleased` changelog to remove the direct-CLI exception. Owned paths:
  `scripts/devbase.py`, `openspec/changes/guard-ci-pair-before-engine/`, shared docs/skill/changelog. Acceptance:
  direct CLI missing/incomplete/foreign pair, changed-template, setup, clean/drift pinned and option tests pass before
  review.
- [x] 4.2 Add direct CLI snapshot regressions in `tests/test_base_source.py` for relative configured source with changed
  template, missing/incomplete/mismatched/foreign pair, missing `--devbase`, `--remote`, setup on fresh/existing
  projects, clean pinned `No changes` including `--resolve overwrite` and `--dry-run` separately, and drift refusal
  under each option. Isolate synthetic local test harnesses from inherited host `CI`/pair environment without disabling
  explicit CI tests. Owned paths: `tests/`. Acceptance: targeted tests pass under an inherited outer `CI=true` pair
  while explicit composite/self-hosted tests keep their verified pair behavior.
- [x] 4.3 Re-run targeted tests, standard local sync with second `No changes`, `mise exec -- task fast`,
  `openspec validate --all`, status, diff check and resource inspection; report the updated `remote/taskfile.yml`
  SHA-256 and do not change the root Taskfile checksum. Owned paths: `.devbase/manifest.json`, verification state.
  Acceptance: all checks pass, no neighbor hook edits, no pre-push/full/commit.

## Integration closeout (not tracked)

- Serial pre-push/full gates passed (557 tests each, 0 skipped), advisory verification is recorded in
  `verification.md`, and the reviewed local commit is performed after final docs, validation, sync and diff checks.
  Archive remains a separate explicit operator action.
