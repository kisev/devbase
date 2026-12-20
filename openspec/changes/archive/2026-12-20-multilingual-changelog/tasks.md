# Tasks

## Planning record

- Owned paths: `1.1` owns `templates/planning-rules/changelog.md` and `templates/planning-rules/README.md`; `1.2` owns
  root `CHANGELOG.md`, `changelog/en.md`, `changelog/ru.md`, `templates/agents/core.md`,
  `templates/bootstrap/_common/CHANGELOG.md`, `templates/bootstrap/_common/changelog/en.md`,
  `templates/bootstrap/_common/changelog/ru.md`, `templates/bootstrap/_common/docs/en/README.md` and
  `templates/bootstrap/_common/docs/ru/README.md`; `1.3` owns `AGENTS.md`, `openspec/config.yaml`, `README.md`,
  `docs/README.md`, `docs/en/README.md`, `docs/ru/README.md`, EN/RU `explanation/governance.md`,
  EN/RU `explanation/planning-rules.md`, new `docs/en/reference/changelog.md`, new `docs/ru/reference/changelog.md`, and
  the changelog-rule sections in EN/RU `reference/bootstrap.md` and `reference/skill.md`; `1.4` owns
  `skills/devbase/SKILL.md`, `skills/devbase/references/foundation.md`,
  `skills/devbase/references/optional-packs.md` and `tests/test_devbase_skill.py`; `1.5` owns
  `tests/test_planning_rules.py`, `tests/test_docs_examples.py` and the bootstrap test files
  (`tests/test_bootstrap_contract.py`, `tests/test_bootstrap_python.py`, `tests/test_bootstrap_go.py`,
  `tests/test_bootstrap_rust.py`, `tests/test_bootstrap_typescript.py`, `tests/test_bootstrap_tauri.py`,
  `tests/test_bootstrap_docs_site.py`); `1.6` owns
  `openspec/changes/multilingual-changelog/tasks.md`; `1.7` is deferred to the final baseline worker owning
  `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md`.
- Dependencies: `1.1` has none; `1.2` depends on `1.1` for canonical rule wording; `1.3` depends on `1.1` and `1.2`
  for fragment links, changelog files and bootstrap common files; `1.4` depends on `1.1` and `1.3`; `1.5` depends on
  `1.1`, `1.2`, `1.3` and `1.4`; `1.6` depends on `1.1`-`1.5`; `1.7` depends on `1.6` and is recorded externally. The
  dependency graph is acyclic.
- Contract/interface changes: adds the `changelog` capability convention (`changelog/en.md`, `changelog/ru.md`,
  root `CHANGELOG.md` chooser, `changelog/<locale>.md` extension, Keep a Changelog-style sections, human-written
  user-visible entries, Conventional Commits 1.0.0 link and no generator/tool/new required gate); adds the copyable
  fragment `templates/planning-rules/changelog.md`, common bootstrap skeleton files and composed core-agent rule, and
  bilingual docs/reference/skill guidance. Existing gates, hooks, tools, sync ownership, docs language-switch rules,
  operator-only commit/release rule and OpenSpec spec files remain unchanged.
- Acceptance tests: `1.4` -> `tests/test_devbase_skill.py`; `1.5` -> `tests/test_planning_rules.py`,
  `tests/test_docs_examples.py` and `tests/test_bootstrap_*.py`; full verification is
  `python3 -m unittest discover -s tests -p 'test_*.py' -v`, `openspec validate --all`, markdownlint-cli2 and
  mdformat --check on changed non-skill Markdown (mdformat excludes `skills/**`), `ryl check`/`ryl format --check` on
  `openspec/config.yaml`, and `ruff format --check`/`ruff check`/`ty check .` on changed Python/tests.
- Serialization points: `templates/planning-rules/README.md` is owned only by `1.1`; root changelog and bootstrap
  common/core-agent files only by `1.2`; shared docs/guidance/config/README files only by `1.3`; skill package and skill
  tests only by `1.4`; all docs/planning/bootstrap test files only by `1.5`; this change's task record only by `1.6`;
  both baseline pages only by the final baseline worker `1.7`. No two tasks have overlapping owned paths.
- Ceremony: full record (shared behavior convention across DevBase, consuming and generated projects with new
  capability spec and design review).
- Closeout: `task fast`, `task pre-push`, `task full` and `openspec validate --all` remain required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded;
  verify is not a required task gate or CI step and never replaces required checks or authorizes commit or archive
  without explicit operator approval. No commit, archive, push or history rewrite is performed by this change.

## Tasks

- [x] 1.1 Add the copyable multilingual changelog rule fragment and list it in planning-rules README

  - Owned paths: `templates/planning-rules/changelog.md`, `templates/planning-rules/README.md`
  - Dependencies: none
  - Contract: adds the canonical copyable rule covering `changelog/en.md`, `changelog/ru.md`, root `CHANGELOG.md`
    chooser, `changelog/<locale>.md` new-locale extension and language switches, Keep a Changelog-style sections
    (`Unreleased`, version/date when released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`), human-written
    user-visible entries linked to Conventional Commits 1.0.0, and no automatic generator/tool/new required gate.
    Consumers: `1.2`, `1.3`, `1.4`, `1.5`.
  - Acceptance tests: `tests/test_planning_rules.py` and `tests/test_docs_examples.py` assert fragment content and
    README reference.
  - Serialization points: both files are owned only by task `1.1`.
  - Verification: markdownlint-cli2 and mdformat --check on both files.

- [x] 1.2 Add DevBase's initial multilingual changelog and bootstrap common skeleton/agent inheritance

  - Owned paths: `CHANGELOG.md`, `changelog/en.md`, `changelog/ru.md`, `templates/agents/core.md`,
    `templates/bootstrap/_common/CHANGELOG.md`, `templates/bootstrap/_common/changelog/en.md`,
    `templates/bootstrap/_common/changelog/ru.md`, `templates/bootstrap/_common/docs/en/README.md`,
    `templates/bootstrap/_common/docs/ru/README.md`
  - Dependencies: `1.1`
  - Contract: adds accurate DevBase `CHANGELOG.md` chooser, `changelog/en.md` and `changelog/ru.md` with
    language-switch links and `[Unreleased]` entries reflecting the foundation and current optional packs without
    invented release tags/versions; adds bootstrap common skeleton `CHANGELOG.md`, `changelog/en.md` and
    `changelog/ru.md` using only supported placeholders or none; adds maintenance notes to common initial docs; adds
    the core agent rule for multilingual changelog maintenance without a generator/gate. Consumers: `1.3`, `1.4`,
    `1.5`.
  - Acceptance tests: `tests/test_planning_rules.py`, `tests/test_docs_examples.py`,
    `tests/test_bootstrap_contract.py` and stack bootstrap tests assert files, links, sections and inherited rule.
  - Serialization points: all nine files are owned only by task `1.2`; bootstrap tests must not need renderer changes.
  - Verification: markdownlint-cli2 and mdformat --check on changed Markdown; bootstrap placeholder/line-length tests.

- [x] 1.3 Document the rule in guidance, config, governance/planning pages, changelog reference and indexes

  - Owned paths: `AGENTS.md`, `openspec/config.yaml`, `README.md`, `docs/README.md`, `docs/en/README.md`,
    `docs/ru/README.md`, `docs/en/explanation/governance.md`, `docs/ru/explanation/governance.md`,
    `docs/en/explanation/planning-rules.md`, `docs/ru/explanation/planning-rules.md`,
    `docs/en/reference/changelog.md`, `docs/ru/reference/changelog.md`, `docs/en/reference/bootstrap.md`,
    `docs/ru/reference/bootstrap.md`, `docs/en/reference/skill.md`, `docs/ru/reference/skill.md`
  - Dependencies: `1.1`, `1.2`
  - Contract: adds concise changelog rule to `AGENTS.md` and `openspec/config.yaml`; adds equivalent
    `## Multilingual changelogs` / `## Мультиязычные журналы изменений` sections and cross-references to EN/RU
    governance and planning-rules explaining the layout, sections, human-written entries, Conventional Commits link,
    inheritance and no-new-gate boundary; adds bilingual `reference/changelog.md` pages linking root changelog files
    and the copyable fragment; updates root/localized indexes, `README.md`, bootstrap/skill reference notes and keeps
    language-switch links and fenced blocks in sync.
  - Acceptance tests: `tests/test_planning_rules.py` and `tests/test_docs_examples.py` assert rule tokens, root
    changelog links, language switches, indexes and official docs parity.
  - Serialization points: all listed files are owned only by task `1.3`.
  - Verification: markdownlint-cli2 and mdformat --check on changed Markdown; `ryl check`/`ryl format --check`
    `openspec/config.yaml`; link/language-switch docs tests.

- [x] 1.4 Align the DevBase skill package and skill tests with the multilingual changelog rule

  - Owned paths: `skills/devbase/SKILL.md`, `skills/devbase/references/foundation.md`,
    `skills/devbase/references/optional-packs.md`, `tests/test_devbase_skill.py`
  - Dependencies: `1.1`, `1.3`
  - Contract: documents in English skill guidance the required `changelog/en.md`, `changelog/ru.md`, root
    `CHANGELOG.md` chooser, `changelog/<locale>.md` extension, Keep a Changelog-style sections, human-written
    user-visible entries, Conventional Commits 1.0.0 link, inheritance and no-generator/no-new-gate boundary; adds
    offline assertions in `tests/test_devbase_skill.py` without breaking YAML frontmatter or skill exclusions.
  - Acceptance tests: `tests/test_devbase_skill.py`.
  - Serialization points: the four skill/test files are owned only by task `1.4`.
  - Verification: markdownlint-cli2 on skill Markdown; `ruff format --check`/`ruff check` on the skill test;
    `python3 -m unittest tests.test_devbase_skill -q`.

- [x] 1.5 Extend planning, docs and bootstrap tests for changelog files, inheritance and no-new-gate boundary

  - Owned paths: `tests/test_planning_rules.py`, `tests/test_docs_examples.py`,
    `tests/test_bootstrap_contract.py`, `tests/test_bootstrap_python.py`, `tests/test_bootstrap_go.py`,
    `tests/test_bootstrap_rust.py`, `tests/test_bootstrap_typescript.py`, `tests/test_bootstrap_tauri.py`,
    `tests/test_bootstrap_docs_site.py`
  - Dependencies: `1.1`, `1.2`, `1.3`, `1.4`
  - Contract: adds changelog fragment to expected fragments; tests root changelog files, chooser/language links,
    requirements/sections, DevBase guidance/docs/skill/fragment consistency, no new generator/tool/gate claims, root
    README discoverability and docs reference page; updates all bootstrap expected common file/destination sets for
    `CHANGELOG.md`, `changelog/en.md`, `changelog/ru.md` and asserts rendered projects include them and inherit the
    rule. No existing assertions are weakened.
  - Acceptance tests: `tests/test_planning_rules.py`, `tests/test_docs_examples.py` and all
    `tests/test_bootstrap_*.py`.
  - Serialization points: the nine test files are owned only by task `1.5`; no other task edits them.
  - Verification: `ruff format --check`, `ruff check` and `ty check .`; targeted unittest suites; `openspec validate --all`.

- [x] 1.6 Run full verification and record completed implementation evidence in this change

  - Owned paths: `openspec/changes/multilingual-changelog/tasks.md`
  - Dependencies: `1.1`, `1.2`, `1.3`, `1.4`, `1.5`
  - Contract: records exact verification results and checks all implementation/docs/test tasks; leaves `1.7` for the
    final baseline worker and states no baseline page, spec file, script, stack or commit/archive/push was touched.
  - Acceptance tests: commands listed in the evidence section pass; `openspec validate --all` passes.
  - Serialization points: `openspec/changes/multilingual-changelog/tasks.md` is owned only by task `1.6`.
  - Verification: `python3 -m unittest discover -s tests -p 'test_*.py' -v`; lint and format checks on changed
    Markdown; `ryl check`/`ryl format --check` `openspec/config.yaml`; `ruff format --check`/`ruff check`/`ty check .`;
    `openspec validate --all`; task fast/pre-push/full as available.

- [x] 1.7 Record final baseline evidence in EN/RU baseline pages (final baseline worker)

  - Owned paths: `docs/en/reference/baseline.md`, `docs/ru/reference/baseline.md`
  - Dependencies: `1.6`
  - Contract: final baseline worker records the multilingual changelog rule, test coverage and green gate evidence in
    both localized baseline pages; this change does not edit baseline pages and does not mark this task complete.
  - Acceptance tests: baseline docs tests and full verification after the final baseline worker records evidence.
  - Serialization points: both baseline pages are owned only by the final baseline worker; this change must not write
    them.
  - Verification: final baseline worker runs the required baseline/gate commands and records exact results.

## Verification evidence

- Markdown: `mdformat --check` on the 30 changed non-skill Markdown files (excluding skill Markdown per
  `skills/**` policy) — exit 0; `markdownlint-cli2` on the 33 changed Markdown files — exit 0, 0 issues.
- Config: `ryl check openspec/config.yaml` and `ryl format --check openspec/config.yaml` — exit 0, already formatted;
  no TOML configuration file was changed by this change.
- Python/tests: `ruff format --check` and `ruff check` on all ten changed test files —
  exit 0, no issues; `ty check .` — exit 0, all checks passed.
- Targeted unittest suites:
  - `python3 -m unittest` on the 10 changed/related test modules (`test_planning_rules`, `test_devbase_skill`,
    `test_bootstrap_contract`, `test_bootstrap_docs_site`, `test_bootstrap_python`, `test_bootstrap_go`,
    `test_bootstrap_rust`, `test_bootstrap_typescript`, `test_bootstrap_tauri`, `test_docs_examples`) — exit 0,
    ran 138 tests, OK (including 14 planning-rules, 12 skill, 29 bootstrap contract/docs-site, 49 stack bootstrap
    template tests, 34 docs-example tests).
  - `python3 -m unittest tests.test_devbase_core tests.test_offline_project tests.test_templates_hooks -q` — exit 0,
    ran 75 tests, OK.
- `openspec validate --all` — exit 0; `change/multilingual-changelog` valid; totals 15 passed, 0 failed.
- `task fast`, `task pre-push`, `task full` were not run by this change; final baseline worker task `1.7` records
  baseline and full gate evidence in both baseline pages. No baseline page, `openspec/specs/**`, `scripts/devbase.py`,
  `stacks/**`, commit, archive, push or history rewrite was performed by this change.

## Final closeout verification

- Final baseline evidence is recorded in `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` on
  2026-12-20 with equivalent EN/RU content and language-switch links, including the multilingual changelog layout,
  inheritance, no-new-gate boundary and green required gates (`task fast`, `task pre-push`, `task full`,
  `task dev:measure`), the full unittest suite, lint/format/type checks and `openspec validate --all` with 15 passed,
  0 failed and 0 warnings.
- Advisory `openspec-verify-change` (`opsx verify`) was run for this change after all tasks were marked complete;
  findings were addressed and no CRITICAL findings remain. Verify is advisory only and does not replace required
  verification or operator archive approval.
- No commit, archive, push, tag or history rewrite was performed; commit or archive requires explicit operator
  approval.
