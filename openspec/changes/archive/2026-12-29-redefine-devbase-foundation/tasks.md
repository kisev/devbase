# Tasks

## 1. Product charter

- [x] 1.1 Publish the target and current limits in both architecture guides and verify every charter example.

  - Owned paths: `docs/en/explanation/architecture.md` and `docs/ru/explanation/architecture.md`.
  - Dependencies: the reviewed charter delta and design in this change. No runtime work or other proposal required.
  - Contract: one concise charter per locale, identical in meaning. Distinguish current `core`, drift handling and
    `task dev:sync` from the target. Preserve existing links, usage instructions and language switches.
  - Serialization: a single author owns both pages through corrections. Do not edit overlapping drafts or
    regenerate project files. Record review evidence outside the change.
  - Acceptance: compare both pages with each delta scenario. Check Ruff alone, mixed selection and preset growth,
    Git reconciliation and protected paths, and both decisions on custom logic. A reader must identify the
    current limitations and the synced base revision to consult without inferring any new command or permission.
  - Verification: run the following from the repository root. Resolve failures attributable to this task
    before marking it complete.

  ```sh
  python3 -B -m unittest \
    tests.test_docs_examples.DocumentationContentTest.test_all_local_links_and_language_switches_resolve \
    tests.test_docs_examples.DocumentationContentTest.test_localized_pages_have_identical_fenced_blocks \
    tests.test_docs_examples.DocumentationContentTest.test_documented_content_covers_component_model_and_contracts
  mdformat --check docs/en/explanation/architecture.md docs/ru/explanation/architecture.md
  markdownlint-cli2 docs/en/explanation/architecture.md docs/ru/explanation/architecture.md
  openspec validate redefine-devbase-foundation --strict
  ```

## Workflow follow-up

- After implementation, run advisory verification and independent review. Resolve findings with the author.
- On the stable candidate the integration owner runs `task fast`, `task pre-push`, `task full` and
  `openspec validate --all`. Reconcile evidence with the reviewed files. Report blockers without waiving checks.
- No commit, specification sync, archive, consumer update or additional change is authorized by this plan.
