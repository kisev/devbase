# Tasks

## Planning record

- Owned paths: remote task/hook entrypoints (`remote/**`), `scripts/devbase.py`, `scripts/bootstrap.py`,
  templates/bootstrap/\*\* and templates/agents/**, docs/en/** and docs/ru/**, skills/devbase/**,
  `README.md`, `AGENTS.md`, tests/\*\* and baseline pages; consuming Vibe integration is owned outside
  this repository.
- Dependencies: no external change dependency; supersedes the foundation D1 local-checkout consumer
  contract and updates related specs/docs/tests.
- Contract/interface changes: add remote Taskfile/lefthook include entrypoints, remote setup task,
  temporary base fetch/cache behavior, optional `DEVBASE_SOURCE` test/offline override, component-aware
  remote hooks, floating-main check semantics, and documentation/skill snippets.
- Acceptance tests: `tests/test_remote_includes.py` plus updated existing contract/docs/template tests;
  markdownlint/mdformat, `task fast`, `task pre-push`, `task full`, `openspec validate --all`.
- Serialization points: `scripts/devbase.py` and `remote/**` have one owner; templates/docs/skill/tests
  follow after the entrypoint contract is stable. No commit, archive, or push without explicit operator
  command.

## Tasks

- [x] 1.1 Add remote Taskfile and lefthook entrypoints plus temporary base fetch/setup command
  - Owned paths: `remote/**`, `scripts/devbase.py`, `tests/test_remote_includes.py`
  - Implement `dev:setup`/`dev:sync`/`dev:check`/`dev:gates`/`dev:measure`, ref resolution for
    `main`/tag/SHA, temp/private cache fetch, optional `DEVBASE_SOURCE` test/offline override, and
    component-aware remote lefthook jobs.
- [x] 1.2 Update component/gate and bootstrap template integration for remote includes
  - Update templates/config contracts to use remote includes and omit required local checkout source
    paths; keep existing component catalog/templates as source of truth and preserve `full` gates.
- [x] 1.3 Update EN/RU docs, README, AGENTS.md and skill guidance for remote adoption
  - Document remote include snippets, default `main`, release tag/SHA options, `dev:setup`, no local
    checkout requirement, and self-describing integration without the skill.
- [x] 1.4 Add/update offline tests, docs checks and baseline evidence
  - Cover remote task/hook contracts, setup with temporary base, component hook skips, floating ref
    behavior, and docs/skill snippets; run full required gates and record baseline evidence.
- [x] 2.1 Correct remote adoption after review. One owner updates `remote/taskfile.yml`,
  `scripts/devbase.py`, dogfood outputs, `tests/test_remote_includes.py`, README, skill,
  changelogs and localized docs after 1.4. Verify real Task and Lefthook in isolated Git
  consumers, selected gates, project task preservation, refs and config drift offline.
- [x] 2.2 After integration, refresh localized baselines and verification evidence here using
  the required gates, OpenSpec validation and advisory verification.

## Review correction evidence

After integration, `mise exec -- task fast` (13392 ms), `mise exec -- task pre-push` (176283 ms),
`mise exec -- task full` (177132 ms) and `openspec validate --all` (16/16) exited 0.
Full ran 360 tests in 162.293 s. Both localized baselines include these results.

`python3 -m unittest tests.test_remote_includes -v` passed 7 tests in 18.437s (exit 0).
Task 3.55.0 and Lefthook 2.3.3 ran with isolated caches, Git file transport and loopback HTTP
for the raw SHA include. Tests exercised README defaults, existing tasks and gates, selected Ruff,
upstream and config drift, exact refs, installed hooks and pinned CI sync/check.

## Advisory verification after integration

| Dimension | Result |
| --- | --- |
| Completeness | 6/6 tasks, 5/5 added requirements |
| Correctness | All ten scenarios checked against code and offline evidence |
| Coherence | D1-D7 followed, including the raw SHA URL and selected-task delegation |

`remote/taskfile.yml:5`, `scripts/devbase.py:1648`, `remote/lefthook.yml:3` and
`tests/test_remote_includes.py:118` cover acquisition, drift, hooks and gates. README and skill tests passed.
Additional isolated checks using `GitConsumerTests` confirmed that disabling Git transport caused setup to
fail without changing the manifest or leaving a checkout, and excluding `core.lefthook` skipped whitespace
checks. No critical issues or warnings. Suggestion: retain these two manual cases as regression tests in
`tests/test_remote_includes.py`. Ready for archive with this improvement noted. No archive authorized.

## Verification evidence before review

- `python3 -m unittest discover -s tests -p 'test_*.py' -v` exited `0`, `Ran 353 tests in 108.538s`,
  `OK` (108777 ms). `python3 -m unittest tests.test_remote_includes -v` exited `0`,
  `Ran 4 tests in 0.858s`, `OK` (1005 ms); docs examples (`tests.test_docs_examples`, 34 tests) and
  skill (`tests.test_devbase_skill`, 12 tests) assertions cover the self-describing README, tutorial,
  reference and skill snippets.
- `task fast` exited `0` (7934 ms); `task pre-push` exited `0` (111412 ms); `task full` exited `0`
  (110796 ms originally recorded, repeated 111001 ms after final baseline updates); `task dev:measure`
  exited `0` (231613 ms) reporting `fast` 8298 ms (13 tasks), `pre-push` 113056 ms (16 tasks) and
  `full` 110876 ms (16 tasks), all exit `0`.
- `openspec validate --all` exited `0`: `Totals: 15 passed, 0 failed (15 items)` for fourteen specs
  and the active `remote-includes` change with 0 warnings.
- `markdownlint-cli2`, `mdformat --check --exclude 'skills/**'`, `ryl check .`,
  `ryl format --check .` (40 files already formatted), `tombi lint --offline .`,
  `tombi format --check --offline .` (28 files), `ruff check .`, `ruff format --check .`
  (216 files already formatted) and `ty check .` all exited `0`.
- `task dev:sync -- --dry-run` printed `No changes`; `task dev:check` printed `OK`;
  `python3 .devbase/devbase.py gates --project .` printed `ok`; `lefthook validate` printed
  `all good`. Dogfood `.devbase/devbase.py` and `.devbase/manifest.json` were refreshed by explicit
  local `task dev:sync`.
- Baseline evidence in `docs/en/reference/baseline.md` and `docs/ru/reference/baseline.md` records
  2026-12-21 remote-include evidence, manifest/provenance values, the 353-test count and exact
  command timings; corresponding `tests/test_docs_examples.py` baseline needles were updated.
- No commit, archive, push, history rewrite or consuming-repository change was performed; `vibe`
  was not modified.

## Advisory openspec-verify-change report before review

Using change: `remote-includes`.

| Dimension | Status |
| --- | --- |
| Completeness | 4/4 tasks, 5/5 requirements |
| Correctness | 5/5 requirements covered, scenarios implemented and covered by offline tests/docs assertions |
| Coherence | Design D1-D6 followed; no issues |

Issues: no CRITICAL, WARNING or SUGGESTION findings. `remote/taskfile.yml` and `remote/lefthook.yml`
provide the remote entrypoints; `scripts/devbase.py` adds `setup`, `component-enabled` and `--remote`
semantics; templates, EN/RU docs, README, AGENTS.md and skill guidance are aligned; tests cover
taskfile/lefthook contracts, setup without a local checkout, component-enabled hook guards and
floating-main drift behavior; baseline and docs needles are green.

Final assessment: All checks passed. Ready for archive. Verify is advisory and does not replace tests,
`task fast`, `task pre-push`, `task full`, `openspec validate --all` or explicit operator approval; no
commit or archive was performed.
