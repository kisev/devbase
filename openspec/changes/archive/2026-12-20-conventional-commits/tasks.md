# Tasks

## Planning record

- Owned paths: `1.1` owns `templates/planning-rules/commits.md` and `templates/planning-rules/README.md`; `1.2` owns
  `AGENTS.md`, `openspec/config.yaml`, `docs/en/explanation/governance.md`, `docs/ru/explanation/governance.md`, and
  the commit-rule sections/cross-references in `docs/en/explanation/planning-rules.md` and
  `docs/ru/explanation/planning-rules.md`; `1.3` owns `tests/test_planning_rules.py`; `1.4` owns
  `openspec/changes/conventional-commits/tasks.md` only. Docs indexes, README, skill reference pages, bootstrap pages
  and other documentation pages remain owned by their respective changes; `tests/test_docs_examples.py` is shared
  docs-test integration owned outside this change, which records the needed assertions for it.
- Dependencies: `1.1` has none; `1.2` depends on `1.1` so docs link the existing copyable fragment; `1.3` depends on
  `1.1` and `1.2` so tests assert the final fragment, repository guidance and localized docs; `1.4` depends on `1.1`,
  `1.2` and `1.3`. The dependency graph is acyclic.
- Contract/interface changes: adds the documented Conventional Commits 1.0.0 convention and the copyable
  `templates/planning-rules/commits.md` fragment; adds `## Commit conventions` / `## Соглашение о коммитах` governance
  sections and planning-rules cross-references. Existing gates, hooks, tools, sync ownership, language-switch links,
  fenced-block parity, operator-only commit rule and `openspec/config.yaml` guidance remain unchanged; no new required
  task, hook, check or tool is added. Bootstrap agent composition inherits the rule through its own separately updated
  plan, not this change.
- Acceptance tests: `1.3` -> `tests/test_planning_rules.py`; shared docs assertions are recorded for the docs-test
  integration owner (`tests/test_docs_examples.py`); full verification
  `python3 -m unittest tests.test_planning_rules -q`, `openspec validate --all`, markdown lint/format on changed
  Markdown, `ryl check`/`ryl format --check` on `openspec/config.yaml`, and `ruff format --check`/`ruff check` on
  changed tests.
- Serialization points: `templates/planning-rules/README.md` is owned only by `1.1`; shared guidance/config/localized
  docs are owned only by `1.2`; `tests/test_planning_rules.py` is owned only by `1.3`; `tests/test_docs_examples.py`
  remains with the shared docs-test integration owner; the change task record is owned only by `1.4`. No two tasks have
  overlapping owned paths; `1.1` -> `1.2` -> `1.3` -> `1.4` is sequenced.
- Ceremony: full record (shared governance behavior change documented across DevBase and inherited projects).
- Closeout: `task fast`, `task pre-push`, `task full` and `openspec validate --all` remain required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive with CRITICAL findings fixed and its result recorded.
  Verify is not a required task gate or CI step and never replaces required checks or authorizes commit or archive
  without explicit operator approval. No commit or archive is performed by this change; existing history is not
  rewritten and the rule applies to subsequent commits.

## Tasks

- [x] 1.1 Add the copyable Conventional Commits 1.0.0 fragment and list it in the planning-rules index

  - Owned paths: `templates/planning-rules/commits.md`, `templates/planning-rules/README.md`
  - Dependencies: none
  - Contract: adds a copyable `templates/planning-rules/commits.md` fragment with the full Conventional Commits 1.0.0
    rule (`<type>[optional scope]: <description>`, types `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
    `build`, `ci`, `chore`, `revert`, imperative English description, optional body/footer, `!` and/or
    `BREAKING CHANGE:` footer, no secrets, subsequent commits only, no history rewrite, explicit operator-only commits,
    documented convention without a new required gate/hook/tool) and references it from the planning-rules README.
    Consumers: `1.2` docs and consuming/generated projects; bootstrap agent composition later inherits this fragment.
  - Acceptance tests: `tests/test_planning_rules.py` covers fragment presence, required
    format/type/breaking/inheritance tokens and README reference; shared docs-test integration
    (`tests/test_docs_examples.py`) mirrors the checks.
  - Serialization points: `templates/planning-rules/commits.md` and `templates/planning-rules/README.md` are owned only
    by task `1.1`; no other task edits them.
  - Verification: markdownlint-cli2 and mdformat --check on both changed files.

- [x] 1.2 Document the rule in DevBase guidance, config and bilingual governance and planning-rules explanations

  - Owned paths: `AGENTS.md`, `openspec/config.yaml`, `docs/en/explanation/governance.md`,
    `docs/ru/explanation/governance.md`, `docs/en/explanation/planning-rules.md`,
    `docs/ru/explanation/planning-rules.md`
  - Dependencies: `1.1`
  - Contract: adds the Conventional Commits 1.0.0 rule to `AGENTS.md` and concise authoring context to
    `openspec/config.yaml`; adds equivalent `## Commit conventions` / `## Соглашение о коммитах` sections to EN/RU
    governance pages and fragment/governance cross-references to EN/RU planning-rules pages, keeping language-switch
    links and fenced blocks identical and preserving existing verify/operator/gate guidance. Consumers: `1.3` tests and
    DevBase contributors/agents.
  - Acceptance tests: `tests/test_planning_rules.py` asserts the rule and fragment references in `AGENTS.md`, config
    and both locales, plus EN/RU fenced-block and link checks; shared docs-test integration mirrors the checks in
    `tests/test_docs_examples.py`.
  - Serialization points: all six guidance/config/docs paths are owned only by task `1.2`; no other task edits them.
  - Verification: mdformat --check and markdownlint-cli2 on four changed Markdown docs; `ryl check openspec/config.yaml`;
    `python3 -m unittest tests.test_planning_rules -q`.

- [x] 1.3 Extend planning-rules and docs tests for the commit convention and stale-claim absence

  - Owned paths: `tests/test_planning_rules.py` (docs assertions in shared `tests/test_docs_examples.py` belong to the
    docs-test integration owner)
  - Dependencies: `1.1`, `1.2`
  - Contract: adds `commits.md` to expected fragments and tests asserting the Conventional Commits 1.0.0 format,
    all types, imperative English, breaking-change markers, no-secrets rule and DevBase/consuming/generated/run-via-
    DevBase scope in `AGENTS.md`, `openspec/config.yaml`, the copyable fragment and EN/RU governance/planning-rules
    docs; required config checks prove no commitlint/commit-msg check, task, hook, CI check or tool pin exists in root
    `.devbase/gates.toml`, `.devbase/taskfile.yml`, `.devbase/lefthook.yml`, root `taskfile.yml`/`lefthook.yml`,
    `core/tools.toml`, `mise.toml`, generated bootstrap/stacks files and CI workflows; positive new-gate claims are
    rejected while accurate negations are allowed and the brittle bare `commitlint` ban is replaced. Docs-level
    needles for `tests/test_docs_examples.py` are recorded for the shared docs-test integration owner. No existing
    assertions are weakened.
  - Acceptance tests: `tests/test_planning_rules.py` passes with the new cases and all existing cases green; shared
    docs-test integration runs `tests/test_docs_examples.py` with the recorded needles.
  - Serialization points: `tests/test_planning_rules.py` is owned only by task `1.3`; `tests/test_docs_examples.py`
    remains with the shared docs-test integration owner and no other task edits it.
  - Verification: `ruff format --check` and `ruff check` on changed tests;
    `python3 -m unittest tests.test_planning_rules -q`; docs-test integration runs `tests.test_docs_examples`.

- [x] 1.4 Run relevant verification and record the completed implementation evidence

  - Owned paths: `openspec/changes/conventional-commits/tasks.md`
  - Dependencies: `1.1`, `1.2`, `1.3`
  - Contract: records exact verification results for the implemented change and leaves no unchecked implementation task;
    states that no commit, archive, push or history rewrite occurred and advisory verify is recorded for closeout.
  - Acceptance tests: `openspec validate --all` passes; changed Markdown passes mdformat --check and markdownlint-cli2;
    `ryl check openspec/config.yaml` passes; changed tests pass ruff format/check and
    `python3 -m unittest tests.test_planning_rules -q`; shared docs-test integration owns
    `tests/test_docs_examples.py`.
  - Serialization points: `openspec/changes/conventional-commits/tasks.md` is owned only by task `1.4`; no other task
    edits it.
  - Verification: `openspec validate --all`; `mdformat --check` and `markdownlint-cli2` on changed Markdown;
    `ryl check openspec/config.yaml`; `ruff format --check`/`ruff check` on changed tests;
    `python3 -m unittest tests.test_planning_rules -q`; shared docs-test integration runs `tests.test_docs_examples`.

## Verification evidence

- `markdownlint-cli2` on the 20 changed/related Markdown files (AGENTS, planning-rules fragment and README, EN/RU
  governance and planning-rules docs, skill package and reference docs, change artifacts) — exit 0, 0 issues.
- `mdformat --check` on the 17 non-skill changed/related Markdown files — exit 0.
- `ryl check openspec/config.yaml` and `ryl format --check openspec/config.yaml` — exit 0, already formatted.
- `ruff format --check` and `ruff check` on `tests/test_devbase_skill.py`, `tests/test_planning_rules.py` and
  `tests/test_offline_project.py` — exit 0, no issues.
- `ty check .` — exit 0, all checks passed.
- `python3 -m unittest tests.test_devbase_skill tests.test_planning_rules tests.test_offline_project -v` — exit 0,
  ran 28 tests, OK (including 12 `tests.test_planning_rules` tests and the new sync-ownership regression test).
- `openspec validate --all` — exit 0; `change/conventional-commits` valid, totals 14 passed, 0 failed;
  long-requirement warnings remain across items including `conventional-commits/specs/governance/spec.md`
  "Commits follow Conventional Commits 1.0.0".
- Shared `tests/test_docs_examples.py` was finalized by the docs-test integration/baseline worker: the old
  `](governance.md)` Russian planning-rules assertion was updated to the
  `governance.md#соглашение-о-коммитах` anchor plus the release-policy, profile-enumeration and Node-scope needles,
  and `python3 -m unittest tests.test_docs_examples -v` passed (33 tests OK, including baseline checks for this rule).
- No commit, archive, push, history rewrite, implementation script, stack, package, `templates/agents/**`,
  `templates/bootstrap/**`, baseline, other active change or existing `openspec/specs/**` file was modified.
- Advisory `openspec-verify-change`: see the post-fix report below; verify is advisory and does not replace
  `task fast`, `task pre-push`, `task full`, `openspec validate --all` or explicit operator approval.

## Advisory openspec-verify-change report (final after fixes)

Using change: `conventional-commits`.

| Dimension | Status |
| --- | --- |
| Completeness | 4/4 tasks, 2/2 requirements |
| Correctness | 2/2 requirements covered, all scenarios documented and tested |
| Coherence | Design followed; ownership and docs-test boundary reconciled; no issues |

Issues: no CRITICAL, WARNING or SUGGESTION findings after fixing the independent verify findings (planning-rules
rule tokens and scope, Russian governance anchor, config scope, concrete no-new-gate/tool configuration tests,
sync ownership regression test, artifact ownership and refreshed verification evidence).

Final assessment: All checks passed. Ready for archive. Verify is advisory and does not replace tests, `task fast`,
`task pre-push`, `task full`, `openspec validate --all` or explicit operator approval; no commit or archive was
performed.

## Final baseline verification

- Final baseline evidence in `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` (2026-12-20) records
  the Conventional Commits 1.0.0 rule, its docs-test coverage and the final green required gates; advisory
  `openspec-verify-change` findings were addressed and no CRITICAL findings remain. No commit, archive, push or history
  rewrite was performed.
