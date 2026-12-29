# DevBase foundation, optional packs and final verification baseline

**Language:** English | [Русский](../../ru/reference/baseline.md)

## Native project settings on 2026-12-29

Development runs for `allow-project-config-edits` on top of `89e9605`, before this record.
Linux, mise, Python 3.15.3 and Task 3.55.0. No new tool pins. The earlier clean-install and
binary-start records below still apply. The historical commands describe their original revisions.

| Command | Exit | Seconds |
| --- | --- | --- |
| `task dev:sync -- --dry-run` | 0 | 0.400 |
| `task --offline dev:check` | 0 | 0.311 |
| `task --offline dev:gates` | 0 | 0.347 |
| `actionlint -no-color -shellcheck= -pyflakes=` | 0 | 0.006 |
| `zizmor --offline --format plain --no-progress --color never .github/workflows` | 0 | 0.322 |
| `prek validate-config .pre-commit-config.yaml` | 0 | 0.007 |
| `openspec validate --all` | 0 | 0.468 |
| `task fast` | 201, 0 | 9.36, 13.57 |
| `task pre-push` | 201, 0 | 13.14, 54.29 |
| `task --offline --silent dev:measure` | 0 | 65.21 |
| `task full` | 0 | 53.34 |

The first fast run stopped on Markdown formatting. Ruff caught a nested condition on the first
pre-push run. Neither failure counted as evidence. Earlier fixture failures covered the renamed
checkout, scanner environment, alternate Git index, hook installation, missing tier tasks,
retired state and stale documentation. The first combined suite failed three documentation
assertions (exit 1, 31.24 s). All passed after fixes. The successful pre-push and full runs
each ran 395 tests once, without skips (31.81 and 32.01 s), then validated 19 OpenSpec items.
Both included native CI checks, rendered workflow lint, hook, security, docs-site and release tests.
Measurement executed 13 fast calls and 16 pre-push calls, reporting the identical full sequence
as reused. Tombi warned about missing offline schemas. License coverage remained incomplete and advisory.
GitHub Actions steps ran locally with temporary Git remotes.

Independent review found skipped tasks, misleading measurements, invalid Tombi inputs,
rejected Oxc comments, Taskfile spelling mismatches and missing hook settings at render time.
Retests passed after correction. At the next authorized specification sync, reconcile the stale
Lefthook wording in the `remote-includes` Purpose with the single reviewed Task include and native
prek hooks. Preserve archived text. The execution report records advisory Verify and final acceptance.

## Historical records

Recorded on 2026-12-21 for the current DevBase tree. The foundation changes
(`openspec/changes/archive/2026-12-19-devbase-foundation`, `openspec/changes/archive/2026-12-19-license-policy` and
`openspec/changes/archive/2026-12-19-base-source`) and the nine optional-pack changes (`stack-expansion`, `ci-pack`,
`security-pack`, `bootstrap`, `docs-site`, `tauri-rust-gui`, `devbase-skill`, `conventional-commits` and
`multilingual-changelog`) are archived. Remote adoption and CI reuse are recorded in
`openspec/changes/archive/2026-12-21-remote-includes/` and `openspec/changes/archive/2026-12-21-native-ci-reuse/`.
`openspec/specs/` contains fifteen specs (`bootstrap`, `changelog`, `ci`, `docs-site`, `gates`, `governance`,
`licenses`, `planning-rules`, `profiles`, `remote-includes`, `security`, `skill`, `stacks`, `sync`, `tauri`).
After archiving, `openspec validate --all` reports `Totals: 15 passed, 0 failed (15 items)`.
`full` remains the mandatory merge gate.

## License audit tools on 2026-12-29

The advisory audit uses the Trivy 0.77.0 inventory and a reviewed [OSADL snapshot](license-policy.md)
dated 2026-10-22. DevBase pins `aqua:jqlang/jq` 1.8.2 for offline lookups. The [jq license
notices](https://github.com/jqlang/jq/blob/jq-1.8.2/COPYING) identify MIT for the main code.
On Linux x86-64, mise 2026.12.20 used an empty temporary home with private data, state,
configuration and cache directories, `MISE_IGNORE_CONFIG=1` and `PATH=/usr/bin:/bin`.
The initial registry trial without DNS failed (1, 0.04 s). The explicit backend worked with network
access during installation. The installed binary needs no download during the audit.

| Command | Exit | Seconds |
| --- | --- | --- |
| `mise install aqua:jqlang/jq@1.8.2` | 0 | 5.93 |
| `mise exec aqua:jqlang/jq@1.8.2 -- jq --version` (jq-1.8.2) | 0 | 0.01 |

## Local verification coverage on 2026-12-29

For `deduplicate-devbase-verification`, the working tree over `0a97c06` used synced base
`35cb15f53a3560ded6795ca1a144ca3733bdc36de4a3d7cff8765c6a5e152349` with Task 3.55.0 and
Python 3.15.3 through mise. The recording fixtures found 13/16/16 calls and one test task per long tier.
The changed pre-push wrapper failed after all 16 calls. A probe without actionlint and zizmor reported
`OK (skipped=1)` and was rejected as evidence. The same test with tools passed (0, 0.524 s).

| Command through mise | Exit | Seconds |
| --- | --- | --- |
| `python3 -m unittest tests.test_dogfood_gates tests.test_compact_gates -v` (29) | 0 | 18.94 |
| `python3 -m unittest tests.test_devbase_skill tests.test_docs_examples tests.test_planning_rules -v` (66) | 0 | 22.96 |
| `task dev:sync -- --dry-run` (No changes) | 0 | 0.29 |
| `task dev:check` | 0 | 0.29 |

An earlier `task fast` stopped at Markdown lint (201, 8.24 s). The first 66-test run failed
on inherited Git signing (1, 21.85 s). Fixed Markdown formatting and isolated the temporary fixture commit.
The next `task fast` stopped at mdformat (201, 14.32 s). Normalized the two localized links.
Without local sockets, the first `task full` failed in four loopback fixtures (201, 480.35 s).
All four passed with loopback available (0, 5.12 s). That partial run did not count for acceptance.

On the same working files and index, `GIT_CONFIG_GLOBAL=/dev/null mise exec -- task full`
passed with loopback available (0, 478.58 s wall time). It ran the suite once, 617 tests in
461.443 s with no skips, and validated 22 OpenSpec items. The run covered the first 13 calls of
`fast` and all 16 of `pre-push`. No separate pre-push timing or exit code is claimed.
The earlier pair ran 611 tests twice in 448.587 and 449.391 s, each with a yq skip.
The saving comes from avoiding a duplicate invocation. Individual suites still take several minutes.
The unchanged public test command does not request per-test durations.

`task --offline dev:gates` passed (0, 0.29 s). The successful full run included YAML, TOML and
Markdown lint and format checks. Tombi warned about missing cached schemas for offline use.
Advisory Verify covered all 3 requirements and 12 scenarios. Independent review confirmed the
implementation after clarification of the command list and the skipped-tool probe. No findings remain.

## Hook expectations and safe runtime recovery on 2026-12-28

The `verify-hook-expectations` and `recover-runtime-safely` changes passed independent review. The
previously passing `mise exec -- task fast` (7.24 s) and `mise exec -- task dev:check` (0.16 s) were
retained; no production source changed after those checks.

The first repeated pre-push attempt failed in `test_installed_hook_and_tree` because the 13 GiB
`/tmp` tmpfs was full and Git could not write the disposable clone. No assertion failed. Without
deleting shared temporary data, both gates were rerun serially with
`TMPDIR=/home/kisev/.cache/devbase-pre-push-tmp`:

| Command | Exit | Tests | Unittest seconds |
| --- | --- | --- | --- |
| `task pre-push` | 0 | 611 | 273.641 |
| `task full` | 0 | 611 | 270.122 |

Wall-clock durations were not retained. Advisory verification found no issues:

| Change | Tasks | Requirements | Scenarios | Design |
| --- | --- | --- | --- | --- |
| `verify-hook-expectations` | 3/3 | 2/2 | 16/16 | Consistent |
| `recover-runtime-safely` | 3/3 | 1/1 | 8/8 | Consistent |

For №12, the test-only oracle in `tests/hook_expectations.py` is covered by real hook, lifecycle,
index-variant, negative-control and output-compatibility tests in `tests/test_hook_expectations.py`.
For №14, `scripts/devbase.py` cache locking/publication is covered by isolated recovery tests and
setup/concurrency integration tests in `tests/test_isolated_runtime.py` and `tests/test_runtime.py`.
No production runtime change was made for №12. Final bilingual-document checks passed afterward.

## Read-only diagnostics before Task on 2026-12-28

Verified the `diagnose-before-task` change over `324f2c5` before its local commit. The entry is a standalone
Python standard-library script and is not added to the managed runtime or sync inputs. The 29 targeted diagnostic,
protocol and documentation tests, `mise exec -- task fast`, and `mise exec -- task dev:check` passed before the
heavy gates; their individual wall times were not retained.

The heavy gates ran serially on the same unchanged input. Both passed the full 586-test suite and validated all 49
OpenSpec items:

| Command | Exit | Wall seconds | Unittest tests | Unittest seconds | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 258.746 | 586 | 249.625 | 49 passed, 0 failed |
| `mise exec -- task full` | 0 | 250.624 | 586 | 242.306 | 49 passed, 0 failed |

Targeted synthetic tests verify the JSON v1 protocol, all four simultaneous causes, safe paths, executable-name and
compact-gate catalog handling, and fail-closed unknown boundaries. Disposable Git fixtures verify registered nested
worktree evidence and split-index non-access; audit and trap controls verify no write, network or tool execution.
These results do not establish compatibility of arbitrary Git/Lefthook configuration, OS-level isolation, a Vibe or
other consumer migration, or hosted CI behavior. The final baseline and advisory verification report were added after
the full gate; their Markdown formatting and the final OpenSpec set were checked separately.

## Shared hook compatibility on 2026-12-28

Verified the working tree over `ea213f4` with the `verify-shared-hook-compatibility` change. Standard local sync
refreshed `.devbase/manifest.json` and a second sync reported `No changes`; `mise exec -- task fast` exited 0 before
the heavy gates. The first `mise exec -- task pre-push` failed (201, 405.777 s) after 514 tests (391.687 s) because
`lefthook dump` merged ambient `LEFTHOOK_EXCLUDE=shfmt` into the effective `pre-commit.exclude_tags`, which the new
mandatory/nested job guard rejected. The inventory `_dump` now ignores ambient `LEFTHOOK_EXCLUDE`, while `run()` still
rejects `devbase-*` exclusions and tagged staged dispatch still clears the variable. Review confirmed the fix on real
hooks; no tests were changed after that review. The successful retry and the full gate ran serially on the same stable
tree with no edits between them:

| Command | Exit | Seconds | Unittest tests | Unittest seconds | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 397.764 | 514 | 383.213 | 41 passed, 0 failed |
| `mise exec -- task full` | 0 | 433.231 | 514 | 418.489 | 41 passed, 0 failed |

Both gates ran every required task in compact order: `devbase-check`, `lefthook-validate`, both CI checks, all
docs and Python checks, `dev:check-core-license-policy`, `test` and `openspec-validate`. All exited 0. The failed
pre-push output and its summary were preserved outside the repository. Temporary Git commits, tags and worktrees
occurred only inside disposable test fixtures; DevBase itself had no commit, staging, tag, push, hook installation
or archive during these gates.

## Selected check identity and license tiers on 2026-12-27

Verified the working tree over `2599849` with the `validate-check-identity-and-license-tiers` change. Standard local
sync refreshed only `.devbase/manifest.json`. Targeted gates, schema, docs-content, skill and affected stack, security
and CI fixtures passed, and `mise exec -- task fast` exited 0 after the review fixes and was not repeated.

The two heavy gates ran serially on the same stable tree with no edits between them:

| Command | Exit | Seconds | Unittest tests | Unittest seconds | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 332.952 | 495 | 317.824 | 39 passed, 0 failed |
| `mise exec -- task full` | 0 | 320.638 | 495 | 306.207 | 39 passed, 0 failed |

Both gates ran every required task in compact order: `devbase-check`, `lefthook-validate`, both CI checks, all
docs and Python checks, `dev:check-core-license-policy`, `test` and `openspec-validate`. All exited 0. Temporary
Git commits, tags and worktrees occurred only inside disposable test fixtures; no DevBase commit, staging, tag, push,
hook installation or archive occurred during these gates.

## Explicit gate task names on 2026-12-27

Verified the working tree over `c1269b5` with the `reject-ambiguous-gate-task-names` change. Standard local sync
refreshed only `.devbase/manifest.json`; targeted gates, skill, docs-content and dogfood tests passed, and `task fast`
passed earlier on the same tree and was not repeated.

An initial `task pre-push` failed (201, 446.597 s) after 488 tests (429.343 s) because eight isolated-HOME
fixtures could not resolve the `tombi` and `ryl` mise shims (`not a valid shim` or shim fallback recursion). As in
the earlier baseline, `mise exec --` placed the pinned `tombi 1.12.1` and `ryl 0.30.1` binaries on PATH. The
authorized retry and the full gate ran serially on the same tree with no edits between them:

| Command | Exit | Seconds | Unittest tests | Unittest seconds | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 426.923 | 488 | 404.458 | 38 passed, 0 failed |
| `mise exec -- task full` | 0 | 431.275 | 488 | 410.112 | 38 passed, 0 failed |

Both gates ran every required task in compact order: `devbase-check`, `lefthook-validate`, both CI checks, all
docs and Python checks, `dev:check-core-license-policy`, `test` and `openspec-validate`. All exited 0. Temporary
Git commits, tags and worktrees occurred only inside disposable test fixtures; DevBase itself had no commit, staging,
tag, push, hook installation or archive.

## License compatibility checkpoint on 2026-12-22

The disposable `RuntimeHooks.setup_consumer` fixture used a local Git source and private caches.
The installed pack matched the working source. Its revision and runtime digest matched the manifest.
`task --offline dev:check-core-license-policy` passed legacy mode (0, 0.297 s). After explicit migration,
`task -y dev:sync` (0, 0.244 s) and `task --offline dev:check` (0, 0.134 s) passed.
The same license task passed the reviewed source copy (0, 0.339 s), blocked an extra delivered file
(201, 0.298 s) and rejected a replaced runtime before execution (201, 0.048 s).

`python3 -IB packs/licenses/license_policy.py licenses --project "$mixed" --format json --prepare`
returned 1 in 0.170 s as intended. Three nested owners had two Cargo records, two uv records and
four npm records. Six groups identified next actions without `src/`, `dist/` or a check script.
`python3 -IB packs/licenses/license_policy.py licenses --project "$nested" --format json` returned 1
in 0.146 s. Both private site tools were verified. Two root Python records still needed delivery evidence.
These were offline temporary projects with real locks. No consumer release was assessed.
`python3 -IB -m unittest discover -s tests -p test_pack_license.py -q` passed 69 tests (0, 11.338 s).

Final serial run over `8fe6702`: `task fast` passed (0, 6.376 s). `task pre-push` failed (201,
167.176 s). Two of 482 tests inherited a `ryl` shim that could not resolve the binary in their
isolated home. `mise exec` put the pinned `ryl 0.30.1` binary on PATH ahead of the shim. The binary
started with only PATH and a fresh HOME. Both affected tests passed (0, 3.640 s test time):

```bash
mise exec -- python3 -B -m unittest \
  tests.test_runtime_hooks.RuntimeHooks.test_missing_destinations_and_deletions \
  tests.test_runtime_hooks.RuntimeHooks.test_split_project_and_yaml_on_linked_index
```

`mise exec -- task full` passed (0, 154.739 s), including all
482 tests in 147.523 s and all required tasks from the pre-push tier. `openspec validate --all --strict`
passed 37 items (0, 0.711 s).
The authorized retry `mise exec -- task pre-push` passed (0, 165.965 s), including 482 tests
in 158.997 s and 37 OpenSpec checks. Neither fast nor full was repeated.

## Shared input links and verbose Lefthook on 2026-12-22

On `9953931`, setup suggested stock migration despite a sibling `lefthook.yml`
with two hard links. With both fixes,
`unshare -Urn python3 -B -m unittest tests.test_runtime_hooks tests.test_devbase_skill tests.test_docs_examples`
passed 62 tests in 36.817 s (exit 0). The migration test rejected 24 combinations
of four files, two initiating trees and three modes before migrating regular inputs.
Verbose jobs retained diagnostics. Invalid dump output blocked dispatch.

In a separate disposable project a split Python file triggered a successful installed
hook. Ruff wrote three cache files through the ignored `.ruff_cache` link. The working
file was unchanged. This observation covers one tool and fixture.

Serial run, all exits 0: `task dev:sync -- --dry-run` 0.121 s, `task dev:sync` 0.114 s
(manifest only), repeat preview 0.108 s (`No changes`), `task fast` 6.618 s,
`task pre-push` 164.235 s, `task full` 167.802 s and `openspec validate --all`
0.643 s (36 items). Each heavy gate passed 467 tests in 156.344 and 160.527 s respectively.

## Staged inputs and shared hook migration on 2026-12-22

On `d3c67ea` with both changes, `task dev:sync` updated only the manifest and
`task dev:sync -- --dry-run` reported `No changes`. Both exited 0.
`unshare -Urn python3 -B -m unittest -v tests.test_runtime_hooks tests.test_tombi_uv tests.test_project_tombi tests.test_devbase_skill`
passed 38 tests in 28.457 s (exit 0). The expanded `stage_fixed` test also passed
separately in 0.964 s and in both gates.

Six alternating pairs of `git hook run pre-commit` in small disposable offline
projects staged one nested `pyproject.toml`. Median wall times for matching and
partially staged files were 370.5 and 379.5 ms by default, 407.5 and 414 ms with
`tombi_uv` (all exits 0). Setup was excluded. Partial checks copy project files,
so these measurements do not predict large checkout costs.

One serial run, all exits 0: `task fast` 6.078 s, `task pre-push` 155.717 s,
`task full` 158.487 s and `openspec validate --all` 0.553 s (34 items).
The two test runs passed 465 tests each in 148.501 and 150.578 s.

## Optional Tombi uv schema on 2026-12-22

On `66ad231` plus the change, `task dev:sync` updated the manifest and
`task dev:sync -- --dry-run` returned `No changes`. Both exited 0.
`unshare -Urn python3 -B -m unittest -v tests.test_tombi_uv tests.test_project_tombi`
passed 12 tests in 32.672 s (exit 0). The uv 0.14.0 schema and MIT notice matched the
originals byte for byte. All 168 references resolved locally.

Six alternating pairs in disposable Git projects with separate caches and no network
gave these wall-clock medians (all exits 0). Three paths were listed, one with lint
disabled. The root and nested paths were staged. Setup time is excluded.

| Command | Default (ms) | With `tombi_uv` (ms) |
| --- | --- | --- |
| `task --offline dev:check-docs-tombi-lint` | 516 | 691 |
| `git hook run pre-commit` | 1183 | 1383 |

Serial verification, one invocation each. Pre-push and full each passed 460 tests
(373.819 and 348.329 s in unittest). OpenSpec validated 32 items.

| Command | Exit | Seconds |
| --- | --- | --- |
| `task fast` | 0 | 19.698 |
| `task pre-push` | 0 | 395.555 |
| `task full` | 0 | 364.121 |
| `openspec validate --all` | 0 | 0.788 |

## Self-hosted compact gates on 2026-12-22

Serial runs on the change over `ca2df7d` preserved all 14 check mappings and the public task order
(13/16/16). Pre-push and full each passed 453 tests in 322.434 and 329.879 seconds respectively.

| Command | Exit | Seconds |
| --- | --- | --- |
| `task fast` | 0 | 14.373 |
| `task pre-push` | 0 | 337.925 |
| `task full` | 0 | 347.934 |
| `openspec validate --all` | 0 | 0.870 |
| `openspec validate --all --strict` | 0 | 0.825 |

With Task 3.55.0 and recording stand-ins for leaf tasks, the old arrays requested 45 calls
and the compact list requested 16. The test task appeared twice and once respectively.
The last two compact measurements shared results and duration. No real measurement run was timed.

## Compact measurement on 2026-12-22

Compared exports of `0407fe2` before and after the patch with Task 3.55.0.
`CompactGates.write_tasks` created one disposable 6/10/16 project. Tasks append their names
to a cleared log. Position 7 optionally exits 9. Each CLI used the same project and base inputs:
`python3 -I -B scripts/devbase.py measure --project "$fixture" --devbase "$source"`.
After one warm-up per version and case, A ran old then new, B reversed that order.

| Case | CLI exit | Old launches | New launches | Old wall ms A/B | New wall ms A/B |
| --- | --- | --- | --- | --- | --- |
| Success | 0 | 32 | 16 | 1746/1770 | 953/961 |
| Failure at 7 | 1 | 32 | 16 | 1722/1776 | 941/986 |

New successful prefix observations were 303/501/802 and 322/522/823 ms. On failure,
Task returned 201 at 339 and 364 ms. These fixture observations include no consumer workloads.

Integration on `8b3f5cf` preserved the license and hook changes. The 25 targeted tests passed
in 8.247 s. Sync updated only the manifest and the preview returned `No changes`. The serial
pre-push and full runs each passed 450 tests (321.297 and 314.341 s of unittest time).

| Command | Exit | Seconds |
| --- | --- | --- |
| `task dev:sync` | 0 | 0.301 |
| `task dev:sync -- --dry-run` | 0 | 0.298 |
| `task --offline dev:hook-check` | 0 | 0.369 |
| `task fast` | 0 | 15.520 |
| `task pre-push` | 0 | 338.733 |
| `task full` | 0 | 332.796 |
| `openspec validate --all` | 0 | 0.839 |

## Required license evidence and pnpm archives on 2026-12-22

The serial runs below used the merged source on `0407fe2`. Both pre-push and full passed 448 tests,
including 55 license tests. Sync refreshed only the manifest. The preview returned `No changes`.

| Command | Exit | Seconds |
| --- | --- | --- |
| `task dev:sync` | 0 | 0.336 |
| `task dev:sync -- --dry-run` | 0 | 0.331 |
| `task dev:check` | 0 | 0.327 |
| `task --offline dev:hook-check` | 0 | 0.352 |
| `task fast` | 0 | 13.401 |
| `task pre-push` | 0 | 297.427 |
| `task full` | 0 | 321.680 |
| `openspec validate --all` | 0 | 0.920 |
| `openspec validate --all --strict` | 0 | 0.825 |

An unmodified cached colorama 0.4.6 distribution supplied RECORD proof for BSD-3-Clause. Offline
fixtures covered four owners with installed metadata and synthetic wheels, an empty required npm lock
beside a populated lock, a local-only uv lock and distinct missing or malformed wheel evidence.

The same pack in an isolated export scanned four copied pnpm locks without installed project packages.
It reconciled all 1,307 scoped occurrences with 188 distinct locally cached project archives and
17 manager archives verified separately against public npm integrity and the lock SHA-512 values.
All 14 alternate-directory `@types` occurrences and all 68 manager occurrences declared MIT.
The CLI exited 1: 319 allowed, 6 denied and 982 unknown. This partial cache cannot establish a
consumer verdict. The pack read no registry data and ran no package code.

## Installed Git hooks on 2026-12-22

Two disposable clones used the same local upstream `9c92f2c2ebb222fd209ff1960f3714b7fc4ea34f`
through Git URL substitution and separate empty caches. Times are wall seconds for one run per column.
The first two columns after the component measure `task -y dev:setup`. The last measures
`task --offline dev:hook-check`. All six commands exited 0.

| Component | First setup | Repeat setup | Warm check |
| --- | --- | --- | --- |
| `shell.shfmt` | 0.504 | 0.531 | 0.309 |
| `docs.tombi` | 0.499 | 0.522 | 0.283 |

Both clones ran the project pre-commit job, rejected an invalid message, ran push verification once
and failed offline verification after removal of `pre-push`. Git network protocols were disabled
after setup. These are local fixture timings. No remote push or production checkout was involved.

The first pre-push run exposed four standalone staged fixtures without installed wrappers and an
ambiguous commit convention sentence. All five tests passed after correction. The final serial runs
below each included 442 tests in pre-push and full. Sync preview returned `No changes`.

| Command | Exit | Seconds |
| --- | --- | --- |
| `task dev:sync -- --dry-run` | 0 | 0.298 |
| `task fast` | 0 | 14.552 |
| `task pre-push` | 0 | 323.191 |
| `task full` | 0 | 323.231 |
| `openspec validate --all` | 0 | 0.821 |

## Compact gate tiers and reviewed Cargo licenses on 2026-12-22

The fixture reduced 48 task entries to 16. The ordered prefixes stayed at 6, 10 and 16 tasks.
A temporary Taskfile with no-op tasks and a logging wrapper around Task recorded 64 distinct process IDs
in 2.515 s: 32 for tier execution and 32 for measurement, each with `--offline` and one task name.
Both `task pre-push` and `task full` passed 440 tests, 158 npm checks and 26 OpenSpec items.
Sync preview reported `No changes`. Times are wall seconds.

| Command | Exit | Seconds |
| --- | --- | --- |
| `python3 -B -m unittest discover -s tests -p test_compact_gates.py` | 0 | 0.284 |
| `python3 -B -m unittest discover -s tests -p test_pack_license.py -k unicode -k cargo -k overrides` | 0 | 0.553 |
| `task dev:sync` | 0 | 0.235 |
| `task dev:sync -- --dry-run` | 0 | 0.219 |
| `task dev:check` | 0 | 0.219 |
| `openspec validate --all` | 0 | 0.735 |
| `task fast` | 0 | 12.459 |
| `task pre-push` | 0 | 248.265 |
| `task full` | 0 | 248.619 |
| `python3 -I -B packs/licenses/license_policy.py licenses --project "$generated" --format json` | 1 | 0.879 |

The last command rechecked the Tauri render below with unchanged `Cargo.lock` SHA-256
`9fb664b89da8358497221e02c06fad8af60b54a25058056663bd743a6d76617d`.
All 377 external Cargo identities matched. Only 23 decisions changed from unknown to allowed:
18 Unicode grants, one conjunction and four legacy slash declarations. Of 377 crates, 372 passed,
none were unknown and five MPL-2.0 denials still blocked the project: `cssparser`, `cssparser-macros`,
`dtoa-short`, `option-ext` and `selectors`. All 158 npm decisions remained allowed.

### Advisory review of the two changes

| Change | Tasks | Requirements | Scenarios | Design and implementation |
| --- | --- | --- | --- | --- |
| `compact-gate-tiers` | 1/1 | 2/2 | 6/6 | Consistent |
| `recognize-reviewed-cargo-licenses` | 1/1 | 2/2 | 4/4 | Consistent |

`scripts/devbase.py:1474` expands prefixes before both validation paths. `tests/test_compact_gates.py:52`
checks equivalence with explicit arrays. `packs/licenses/license-policy.toml:23` lists the exact Unicode grant.
`packs/licenses/license_policy.py:1615` limits slash conversion to Cargo. Tests at `tests/test_pack_license.py:234`
and `:1207` cover grant boundaries and other ecosystems. No findings or skipped checks.

## License evidence, required locks, consumer tooling and Tauri on 2026-12-22

The reviewed `remote/taskfile.yml` SHA-256 is
`d6132a598b01226fa5a4aa2a5988138691027e0e55a92f0e79616d76911d044a`.
The isolated runtime and manifest tests cover shared runtime checks and the Oxfmt 100-column boundary.
Both final gates ran 431 tests, checked all 158 npm identities and validated 24 OpenSpec items.
Sync preview reported `No changes`. Times below are wall seconds.

| Command | Exit | Seconds |
| --- | --- | --- |
| `python3 -B -m unittest discover -s tests -p test_pack_license.py` (45 tests before required locks) | 0 | 15.020 |
| `python3 -B -m unittest discover -s tests -p test_pack_license.py -k required_locks` | 0 | 3.455 |
| `task dev:sync` | 0 | 0.235 |
| `task dev:sync -- --dry-run` | 0 | 0.243 |
| `task dev:check` | 0 | 0.215 |
| `task dev:check-core-license-policy` | 0 | 0.506 |
| `task fast` | 0 | 11.680 |
| `task pre-push` | 0 | 241.268 |
| `task full` | 0 | 233.962 |
| `openspec validate --all` | 0 | 0.707 |

Earlier runs caught Markdown issues (`task fast`, 201, 6.463 s), a private template root name
(`task pre-push`, 201, 11.311 s) and twelve MPL-2.0 lightningcss packages (`task full`, 201, 12.040 s).
The standalone `python3 -m unittest discover -s tests -p 'test_*.py' -v` run (1, 223.050 s) found a
revision-only fixture that also changed JSON layout. Both final runs passed with the corrected fixture.

### Generated Tauri 2 project

Linux, Node 26.15.1, npm 11.21.3, Vite 7.3.8 (MIT), Rust 1.100.1. A clean render of `tauri-rust-gui`
used `tauri-proof` as the project name. Vite development and preview served HTTP 200 on ports 1420 and 4173.
Both Vitest and Rust ran two tests each. The native run set `CARGO_PROFILE_DEV_DEBUG=0`,
`CARGO_PROFILE_TEST_DEBUG=0` and `CARGO_INCREMENTAL=0`. Before icon generation the Rust test command
failed (101, 66.447 s) on a missing `32x32.png`. The build used a temporary 1024-pixel square PNG.

| Command in the generated project | Exit | Seconds |
| --- | --- | --- |
| `npm ci --no-fund --no-audit` | 0 | 16.225 |
| `npm exec --offline -- vite --version` | 0 | 0.382 |
| `npm test` | 0 | 0.708 |
| `npm run build` | 0 | 0.590 |
| `cargo generate-lockfile` | 0 | 3.440 |
| `cargo fetch --locked` | 0 | 1.711 |
| `npm run tauri -- icon ../app-icon.png` | 0 | 2.852 |
| `cargo test --locked --offline -j 4` | 0 | 4.619 |
| `npm run tauri -- build --debug --no-bundle -- --locked --offline -j 4` | 0 | 11.607 |

From DevBase, `python3 -I -B packs/licenses/license_policy.py licenses --project "$generated" --format json`
(1, 0.844 s) allowed all 158 npm records. The independently resolved `Cargo.lock` had 349 allowed, five
MPL-2.0 denials and 23 unknowns. `tauri-build` requires `tauri-utils`, which reaches `cssparser` through
`dom_query`. This generated project remains blocked. No exception was applied.

### Advisory OpenSpec verification

All ten tasks across four changes matched the implementation. No critical findings.

- `reconcile-npm-and-python-evidence`: per-target npm tests, verified grants and exact Blue Oak coverage
  preserve denial behavior. The 32 prior denials were replayed as expressions without a consumer pilot.
- `require-license-locks`: missing owners, invalid paths, empty inventory, extra locks and mixed uv sources
  are covered by the three required-lock tests.
- `stabilize-consumer-tooling`: isolation and manifest tests cover runtime rejection and 100/101 columns.
- `use-supported-tauri-vite`: render tests and the build above confirm the frontend contract. The Cargo
  findings remain a warning for adoption. No desktop session or installer was tested.

## Thin consumer runtime on 2026-12-22

Sync retired five managed runtime copies and refreshed the setup action and four workflows. Repeating sync
reported `No changes`. Discovery, `pre-push` and `full` each passed 417 tests. OpenSpec validated 20 items.
The first discovery run caught two obsolete fixture paths and a lost alternate Git index in the shfmt check.

| Command | Exit | Seconds |
| --- | --- | --- |
| `task dev:sync` | 0 | 0.201 |
| `task dev:check` | 0 | 0.191 |
| `python3 -m unittest discover -s tests -p 'test_*.py' -v` | 0 | 204.443 |
| `openspec validate --all` | 0 | 0.905 |
| `task fast` | 0 | 10.884 |
| `task pre-push` | 0 | 216.043 |
| `task full` | 0 | 215.873 |

An isolated self-host clone preserved the original checkout's existing Git hook. `task dev:setup` installed
the preflight (exit 0, 0.233 s). `git hook run pre-commit` passed 13 staged jobs (exit 0, 2.356 s).
With an empty index and `remote/lefthook.yml` removed, the same command failed (exit 201, 0.202 s).
Restoring the launcher made it pass (exit 0, 0.239 s). Git transport was restricted to local files.

## Tombi exclusions on 2026-12-22

`python3 -m unittest discover -s tests -p test_project_tombi.py -v` passed five tests in 8.480 s (exit 0).
Tombi 1.12.1, Task 3.55.0 and Lefthook 2.3.3 honored different lint and format rules on root and nested
paths, including spaces, with both hook sources and matchers. The previous `*.toml` glob missed nested
files under `doublestar`. The synced engine is unchanged from `05d23b6`.

`task dev:sync` reported `No changes` in 0.151 s. `task fast` took 9.007 s, `task pre-push` 174.129 s
and `task full` 173.172 s. All four commands exited 0. Both longer gates ran 399 tests and validated
19 OpenSpec items with `openspec validate --all`.

## Project Tombi configuration on 2026-12-22

`python3 -m unittest discover -s tests -p test_project_tombi.py -v` passed four tests in 4.768 s (exit 0).
With Tombi 1.12.1, Task 3.55.0 and Lefthook 2.3.3, the same sample passed and failed both offline checks
and staged jobs as project rules changed. Sync preserved both unchanged and edited files during handoff.

`task dev:sync` reported `No changes` in 0.150 s. `task fast` took 8.904 s, `task pre-push` 171.846 s
and `task full` 171.494 s. All four commands exited 0. Both longer gates ran 398 tests and validated
18 OpenSpec items with `openspec validate --all`.

## Shell formatting on 2026-12-22

`python3 -m unittest discover -s tests -p test_shell_shfmt.py -v` passed five tests in 9.007 s (exit 0).
The fixture runs `task --offline dev:check-shell-shfmt` and
`lefthook run pre-commit --job shfmt --no-auto-install --no-tty`
with Task 3.55.0, Lefthook 2.3.3 and shfmt 3.15.0. It covers both matchers,
partial staging in an alternate index, exclusions, project indentation and repeated sync. Before the fix,
the Task check failed on untracked dependency scripts and excluded files (inner command exit 123).
The new remote also passed a separate compatibility check with the actual engine from
`050f18096b29ba0fb629de01c06def12da96635b0759f2abad8395070755b6f1`: each malformed script failed once
and each corrected script passed, at the root and three directories deep.

`task dev:sync` reported `No changes` in 0.146 s. `task fast` took 8.534 s, `task pre-push` 161.434 s
and `task full` 164.672 s. All four commands exited 0. Both longer gates ran 394 tests and validated
17 OpenSpec items with `openspec validate --all`.

## License inventory evidence on 2026-12-22

The pack suite ran 39 tests covering allowed, denied, unknown, exception and prerequisite outcomes.
Trivy 0.77.0 included a development-only dependency even with `TRIVY_INCLUDE_DEV_DEPS=false`.
The second sync returned `No changes`. The first fast run found a missing level-one heading in the delta
specification (MD041). After correction, fast passed without running license policy. Both pre-push and full
ran the synced license check and 389 tests. OpenSpec validated all 16 items.

| Command | Exit | Seconds |
| --- | --- | --- |
| `python3 -m unittest discover -s tests -p test_pack_license.py` | 0 | 11.656 |
| `task dev:sync` (1) | 0 | 0.178 |
| `task dev:sync` (2) | 0 | 0.187 |
| `task dev:check` | 0 | 0.170 |
| `task fast` (MD041) | 201 | 4.335 |
| `task fast` | 0 | 8.791 |
| `task pre-push` | 0 | 160.332 |
| `task full` | 0 | 173.967 |
| `openspec validate --all` | 0 | 0.734 |

## Toolchain refresh on 2026-12-22

Fresh `MISE_DATA_DIR`, `CARGO_HOME` and `RUSTUP_HOME` directories isolated the install. The first `mise exec`
also provisioned other configured tools in temporary storage. The second sync reported `No changes`.

```bash
mise install python@3.15.3 node@26.15.1 rust@1.100.1 tombi@1.12.1 \
  npm:markdownlint-cli2@0.25.0 npm:oxlint@1.99.0 npm:oxfmt@0.84.0
```

Python 3.15.3 (PSF-2.0), Node v26.15.1 (MIT), rustc 1.100.1 (Apache-2.0 OR MIT), tombi 1.12.1 (MIT),
markdownlint-cli2 0.25.0 (MIT), oxlint 1.99.0 (MIT), oxfmt 0.84.0 (MIT).

| Command | Exit | Seconds |
| --- | --- | --- |
| `mise install` (7/7) | 0 | 36.037 |
| `mise exec -- python3 --version` | 0 | 33.903 |
| `mise exec -- node --version` | 0 | 0.079 |
| `mise exec -- rustc --version` | 0 | 0.111 |
| `mise exec -- tombi --version` | 0 | 0.073 |
| `mise exec -- markdownlint-cli2 --version` | 0 | 0.364 |
| `mise exec -- oxlint --version` | 0 | 0.126 |
| `mise exec -- oxfmt --version` | 0 | 0.132 |
| `task dev:sync` (1) | 0 | 0.143 |
| `task dev:sync` (2) | 0 | 0.139 |
| `task dev:check` | 0 | 0.134 |
| `task fast` | 0 | 8.501 |
| `task pre-push` | 0 | 157.290 |
| `task full` (383 tests) | 0 | 158.714 |
| `openspec validate --all` (16/16) | 0 | 1.541 |

## Wheel metadata and isolated Task caches on 2026-12-22

`offline-wheel-metadata` and `parallel-task-cache` were tested with both earlier pilot changes.
The offline pack fixtures cover allow, deny, unknown, exception, prerequisites, independent owners,
alternate wheels and malformed or conflicting evidence. Both localized staging examples copied two
local wheels by digest. The launcher fixtures used a local Git mirror and twelve concurrent discovery calls.

| Command | Exit | Seconds |
| --- | --- | --- |
| `python3 -m unittest discover -s tests -p test_pack_license.py` | 0 | 8.843 |
| `mise exec -- python3 -m unittest discover -s tests -p test_task_isolated.py` | 0 | 1.122 |
| `mise exec -- task dev:sync` | 0 | 0.352 |
| `mise exec -- task dev:check` | 0 | 0.241 |
| `mise exec -- python3 .devbase/devbase.py gates --project .` | 0 | 0.184 |
| `mise exec -- task fast` | 0 | 8.322 |
| `mise exec -- task pre-push` (first attempt) | 201 | 142.541 |
| `mise exec -- task pre-push` | 0 | 138.680 |
| `mise exec -- task full` | 0 | 137.793 |
| `mise exec -- openspec validate --all` | 0 | 0.769 |

Two hook tests initially picked the launcher example by position. Selecting the `project_task()` function
by name fixed both Git formats. The focused rerun
`mise exec -- python3 -m unittest discover -s tests -p test_remote_includes.py -k test_project_hook_isolates_native_include`
exited 0 in 2.809 seconds. Both upper tiers then passed 383 tests. OpenSpec passed 19 items.

## Pilot integration on 2026-12-22

`multi-project-licenses` and `pilot-remote-compatibility` were tested together before archive. The offline license
suite covers allowed, denied, unknown, exception and prerequisite cases. A separate local Trivy 0.77.0 fixture
reported `httpx@0.29.0` at the root and two distinct `httpx@0.28.1` script lock paths.

| Command | Exit | Seconds |
| --- | --- | --- |
| `python3 -m unittest discover -s tests -p test_pack_license.py` | 0 | 6.369 |
| `mise exec -- task dev:sync` | 0 | 0.239 |
| `mise exec -- task dev:check` | 0 | 0.245 |
| `mise exec -- task dev:gates` (remote task unavailable locally) | 200 | 0.162 |
| `mise exec -- python3 .devbase/devbase.py gates --project .` | 0 | 0.221 |
| `mise exec -- task fast` | 0 | 8.566 |
| `mise exec -- task pre-push` | 0 | 142.337 |
| `mise exec -- task full` | 0 | 138.348 |
| `mise exec -- openspec validate --all` | 0 | 0.782 |

Both upper tiers passed 376 tests including remote fixtures in both Git object formats. OpenSpec passed 17 items.
Task 3.55.0 cache contention and zizmor 1.33.1 SHA-256 findings remain documented limitations. The remote fixtures
use local mirrors. No live consumer or GitHub Actions run was part of this verification.

## Git checkout format verification

For `git-checkout-format`, `mise exec -- task fast` exited 0 in 13623 ms. The first
`mise exec -- task pre-push` exited 201 in 164293 ms because README exceeded 60 lines.
After shortening it, `mise exec -- task pre-push` exited 0 in 176442 ms and `mise exec -- task full`
exited 0 in 201329 ms (367 tests in 185.891 s, 16 OpenSpec items before archive).
With clean Git 2.53.0 defaults, the local Taskfile candidate fetched the public SHA-256 base for a SHA-1
project. Setup, check, gates, no-op sync and full passed. The local CI steps verified the same pinned revision.

## Environment, provenance and component selection

- Repository git revision (diagnostic only): `c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317`.
  `.devbase/manifest.json` uses `schema_version = 3` with `base_source` `url = "https://github.com/kisev/devbase.git"`
  and full `commit = "c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317"`, content-based
  `base_fingerprint` `ecceac0021279b402ec5e343b9c926e95d858188f7ec9cdecee38465e1589493` and diagnostic `base_revision`
  `c1ff141db0b1b85c344494b6ce10e01e3d6cd85e3c6a3388181d2689e9b3b317`. The manifest `base_source` commit matches
  `base_revision`; `task dev:sync` and `task dev:sync -- --dry-run` report `No changes`.
- `.devbase/devbase.py` SHA-256 is `dcd9c14a74c00f28357f4dafe38c3231361b3dddea493554072d12b609522455`, identical to
  `scripts/devbase.py`; `task dev:check` prints `OK` and `python3 .devbase/devbase.py gates --project .` prints `ok`.
- DevBase dogfoods `profiles = ["core", "ci"]` with explicit components `docs.ryl`, `docs.tombi`,
  `docs.markdownlint`, `docs.mdformat`, `python.ruff` and `python.ty`, and local `source = "."`. Effective selected
  components are `core.sync`, `core.taskfile`, `core.lefthook`, `core.editorconfig`, `core.license`,
  `core.license-policy`, `docs.ryl`, `docs.tombi`, `docs.markdownlint`, `docs.mdformat`, `python.ruff`, `python.ty`,
  `ci.actionlint`, `ci.zizmor` and `ci.github`. DevBase has no shell scripts, so it selects no shell components, and
  it selects no security components: its dogfooded gates contain no security tasks. The `ci.github` component
  materializes the five managed workflows `.github/workflows/devbase-fast.yml`, `devbase-pre-push.yml`,
  `devbase-full.yml`, `devbase-security.yml`, `devbase-docs-site.yml` and
  `.github/actions/devbase-setup/action.yml`; project-owned `.github/workflows/ci.yml` is not managed or written.
- Optional packs and shared conventions are present without changing the foundation boundaries: stack expansion
  (`python.uv`, `python.pytest`, `typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `typescript.vitest`,
  `rust.nextest`, `rust.deny`, `go.fmt`, `go.vet`, `go.staticcheck`, `go.govulncheck`), CI pack
  (`ci.actionlint`, `ci.zizmor`, `ci.github`), opt-in security profile (`security.secrets`,
  `security.vulnerabilities`), offline bootstrap renderer, VitePress docs-site template, Tauri 2 Rust GUI template,
  English DevBase skill and the Conventional Commits 1.0.0 shared rule. The standalone `packs/licenses/` pack remains
  the license domain owner; `core.license` renders MIT holder/year without `spdx`, and `core.license-policy`
  (`dev:check-core-license-policy`) runs only in `pre-push` and `full` with no commit hook and never in `fast`.
  `full` remains mandatory, hooks stay deterministic, offline and file-scoped with no generative LLM/OCR review, and
  the centralized catalog remains canonical with no declarative profile manifests. Node LTS `22.24.0` with npm is the
  pinned default only for Node-based templates (`typescript`, `docs-site`, `tauri-rust-gui`); no `bun` pin exists,
  Bun is optional/user-installed with the `NOASSERTION` and statically linked LGPL caveat, and `bun.lock`,
  `bun.lockb` and lockfile-less `package.json` remain fail-closed. The docs `mdformat` full check and staged hook
  exclude `skills/**` so mdformat 1.0.0 on Python 3.12 preserves YAML frontmatter while markdownlint and all gates
  stay intact.
- Conventional Commits 1.0.0 applies to subsequent commits in DevBase and generated or run-via-DevBase projects:
  `<type>[optional scope]: <description>` with type `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`,
  `build`, `ci`, `chore` or `revert`, concise imperative English summary, optional body/footer, breaking changes
  marked with `!` and/or a `BREAKING CHANGE:` footer, no secrets and no history rewrite. It is a documented
  convention carried by `templates/planning-rules/commits.md` and guidance docs, not a new required gate, hook, tool
  or CI step; commits remain explicit-operator-command only.
- Canonical pins live in `core/tools.toml` and mirror `mise.toml`: 29 tools, all permissive/allow-tier licensed.
  The current optional-pack pins are `uv = "0.14.0"` (Apache-2.0 OR MIT), `"pipx:pytest" = "9.2.0"` (MIT),
  `"npm:typescript" = "7.1.2"` (Apache-2.0), `"npm:vitest" = "5.1.2"` (MIT), `cargo-nextest = "0.9.154"` (MIT OR
  Apache-2.0), `cargo-deny = "0.22.3"` (MIT OR Apache-2.0), `go = "1.27.5"` (BSD-3-Clause),
  `staticcheck = "2026.2.2"` (MIT), `"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"` (BSD-3-Clause),
  `"aqua:rhysd/actionlint" = "1.7.12"` (MIT), `"aqua:zizmorcore/zizmor" = "1.33.1"` (MIT) and
  `"npm:@tauri-apps/cli" = "2.13.1"` (Apache-2.0 OR MIT). Existing pins include `node = "22.24.0"`,
  `gitleaks = "8.30.1"` and `trivy = "0.77.0"` (the single scanner pin for license inventory and vulnerability
  scanning); VitePress
  `1.6.4` is a project-template dependency of the docs-site template, not a DevBase core pin. No `bun`, VitePress or
  `ghalint` core pin exists.

### YAML migration pilot

The `docs.ryl` component migrates YAML linting and formatting from `.yamllint.yml` to `.ryl.toml`. `ryl check .`
exited `0` with non-fatal line-length warnings in `remote/lefthook.yml` (`79:121`, `122 > 120 characters`),
`remote/taskfile.yml` (`29:121`, `48:121`, `67:121`, `86:121`, `105:121`, `171:121`, `273:121`, `279:121`, `285:121`)
and `.devbase/taskfile.yml` (`78:121`, `192 > 120 characters`), and `ryl format --check .` reported
`40 files already formatted` with exit `0`.

## Clean toolchain install and binary starts

The full pinned toolchain was reinstalled cleanly into a temporary directory containing a copy of this repository's
`mise.toml` with isolated `MISE_DATA_DIR`, `MISE_CACHE_DIR` and `MISE_CONFIG_DIR`:

```bash
env MISE_DATA_DIR="$PWD/data" MISE_CACHE_DIR="$PWD/cache" \
  MISE_CONFIG_DIR="$PWD/config" MISE_TRUSTED_CONFIG_PATHS="$PWD" mise install
```

- Result: exit `0`, `29/29` tools installed in 110.5 s (110454 ms).
- `mise install --dry-run` in that environment: exit `0`, 57 ms (`mise all tools are installed`).
- Each pinned binary started with exit `0` via `mise exec -- <binary> <version-flag>` in the clean environment:

| Tool / mise identifier | Command | Observed version | Exit | Duration |
| --- | --- | --- | --- | --- |
| `task` | `mise exec -- task --version` | `3.55.0` | 0 | 91 ms |
| `lefthook` | `mise exec -- lefthook version` | `2.3.3` | 0 | 62 ms |
| `python` | `mise exec -- python --version` | `Python 3.12.16` | 0 | 59 ms |
| `node` | `mise exec -- node --version` | `v22.24.0` | 0 | 64 ms |
| `gitleaks` | `mise exec -- gitleaks version` | `8.30.1` | 0 | 381 ms |
| `trivy` | `mise exec -- trivy --version` | `Version: 0.77.0` | 0 | 129 ms |
| `aqua:owenlamont/ryl` | `mise exec -- ryl --version` | `ryl 0.30.1` | 0 | 61 ms |
| `tombi` | `mise exec -- tombi --version` | `tombi 1.12.0` | 0 | 59 ms |
| `npm:markdownlint-cli2` | `mise exec -- markdownlint-cli2 --version` | `v0.24.2` (markdownlint `v0.42.2`) | 0 | 315 ms |
| `pipx:mdformat` | `mise exec -- mdformat --version` | `mdformat 1.0.0` | 0 | 450 ms |
| `shellcheck` | `mise exec -- shellcheck --version` | `0.12.0` | 0 | 59 ms |
| `shfmt` | `mise exec -- shfmt --version` | `v3.15.0` | 0 | 61 ms |
| `ruff` | `mise exec -- ruff --version` | `ruff 0.17.8` | 0 | 65 ms |
| `ty` | `mise exec -- ty --version` | `ty 1.5.0` | 0 | 76 ms |
| `uv` | `mise exec -- uv --version` | `uv 0.14.0` | 0 | 65 ms |
| `pipx:pytest` | `mise exec -- pytest --version` | `pytest 9.2.0` | 0 | 334 ms |
| `rust` | `mise exec -- rustc --version` | `rustc 1.88.0` | 0 | 726 ms |
| `cargo-nextest` | `mise exec -- cargo-nextest --version` | `cargo-nextest 0.9.154` | 0 | 59 ms |
| `cargo-deny` | `mise exec -- cargo-deny --version` | `cargo-deny 0.22.3` | 0 | 59 ms |
| `npm:oxlint` | `mise exec -- oxlint --version` | `1.95.0` | 0 | 118 ms |
| `npm:oxfmt` | `mise exec -- oxfmt --version` | `0.80.0` | 0 | 173 ms |
| `npm:typescript` | `mise exec -- tsc --version` | `Version 7.1.2` | 0 | 105 ms |
| `npm:vitest` | `mise exec -- vitest --version` | `vitest/5.1.2` (node `v22.24.0`) | 0 | 117 ms |
| `npm:@tauri-apps/cli` | `mise exec -- tauri --version` | `tauri-cli 2.13.1` | 0 | 683 ms |
| `go` | `mise exec -- go version` | `go1.27.5 linux/amd64` | 0 | 57 ms |
| `staticcheck` | `mise exec -- staticcheck -version` | `staticcheck 2026.2.2 (0.8.2)` | 0 | 73 ms |
| `go:golang.org/x/vuln/cmd/govulncheck` | `mise exec -- govulncheck -version` | `govulncheck@v1.11.0` (Go `1.27.5`) | 0 | 288 ms |
| `aqua:rhysd/actionlint` | `mise exec -- actionlint --version` | `1.7.12` | 0 | 61 ms |
| `aqua:zizmorcore/zizmor` | `mise exec -- zizmor --version` | `zizmor 1.33.1` | 0 | 60 ms |

Pins, backends and permissive license metadata live in `mise.toml` and `core/tools.toml`; `tests/test_toolchain.py`
keeps them aligned and covers selected-binary startup.

## Gate mapping (`.devbase/gates.toml`)

- `required` has 16 tasks: `test`, `openspec-validate`, `devbase-check`, `lefthook-validate`,
  `dev:check-core-license-policy`, `dev:check-ci-actionlint`, `dev:check-ci-zizmor`, the six docs checks
  `dev:check-docs-ryl-check`, `dev:check-docs-ryl-format`, `dev:check-docs-tombi-lint`,
  `dev:check-docs-tombi-format`, `dev:check-docs-markdownlint`, `dev:check-docs-mdformat` and the three Python
  checks `dev:check-python-ruff-check`, `dev:check-python-ruff-format`, `dev:check-python-ty`.
- `fast` has 13 tasks: `devbase-check`, `dev:check-ci-actionlint`, `dev:check-ci-zizmor`, `lefthook-validate`, the
  six docs checks and the three Python checks. It explicitly excludes `dev:check-core-license-policy` and any
  security task.
- `pre-push` and `full` have 16 tasks each: `test`, `openspec-validate` and all `fast` checks plus
  `dev:check-core-license-policy`. `full` is the mandatory merge gate and cannot be weakened or bypassed.
- `[profile_checks]` maps every selected component check to its generated task, including
  `"core.license-policy" = "dev:check-core-license-policy"`, `"ci.actionlint" = "dev:check-ci-actionlint"` and
  `"ci.zizmor" = "dev:check-ci-zizmor"`. No `license-policy` or security hook job exists in `.devbase/lefthook.yml`.

## Integration after review

`mise exec -- python3 scripts/devbase.py sync --project .` upgraded the engine for `@@CI_SETUP@@`.
`mise exec -- task dev:sync` then printed `No changes`. Both exited `0`. Python 3.12.14 under mise
discovered 360 tests after fixing dynamic imports. `python3 -m unittest tests.test_remote_includes -v`
passed 7 tests in 18.437 s using local Git and loopback HTTP. No hosted Actions run was performed.

| Command | Exit | Wall time | Result |
| --- | --- | --- | --- |
| `mise exec -- task fast` | 0 | 13392 ms | Includes actionlint and zizmor |
| `mise exec -- task pre-push` | 0 | 176283 ms | `Ran 360 tests in 161.701s`, `OK` |
| `mise exec -- task full` | 0 | 177132 ms | `Ran 360 tests in 162.293s`, `OK` |

Both longer tiers ran `python3 -m unittest discover -s tests -p 'test_*.py' -v` and `openspec validate --all`.
The first pre-push attempt exposed a missing `@@CI_SETUP@@` case in the test renderer. The table records the
successful rerun after fixing it. External GitHub.com workflow calls require a full SHA with `ci.zizmor`.

## Verification commands before review

Run sequentially from the repository root before review. All commands below exited `0` unless noted. Durations are
wall-clock milliseconds on this host and are intended for comparison.

| Check | Command | Exit | Duration |
| --- | --- | --- | --- |
| sync dry-run | `task dev:sync -- --dry-run` | 0 | 201 ms |
| DevBase check | `task dev:check` | 0 | 240 ms |
| Gate validation | `python3 .devbase/devbase.py gates --project .` | 0 | 242 ms |
| License policy | `task dev:check-core-license-policy` | 0 | 256 ms |
| lefthook | `lefthook validate` | 0 | 17 ms |
| CI actionlint task | `task dev:check-ci-actionlint` | 0 | 94 ms |
| CI zizmor task | `task dev:check-ci-zizmor` | 0 | 386 ms |
| actionlint direct | `actionlint -no-color -shellcheck= -pyflakes=` | 0 | 43 ms |
| zizmor direct | `zizmor --offline --format plain --no-progress --color never .github/workflows` | 0 | 337 ms |
| YAML lint | `ryl check .` | 0 | 59 ms |
| YAML format | `ryl format --check .` | 0 | 60 ms |
| TOML lint | `tombi lint --offline .` | 0 | 307 ms |
| TOML format | `tombi format --check --offline .` | 0 | 316 ms |
| Markdown lint | `markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"` | 0 | 2970 ms |
| Markdown format | `find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) -prune -o -type f -name '*.md' -print0 \| xargs -0 -r mdformat --check --exclude 'skills/**'` | 0 | 4351 ms |
| Docs mdformat task | `task dev:check-docs-mdformat` | 0 | 4482 ms |
| Python lint | `ruff check .` | 0 | 34 ms |
| Python format | `ruff format --check .` | 0 | 34 ms |
| Python types | `ty check .` | 0 | 360 ms |
| OpenSpec | `openspec validate --all` | 0 | 446 ms |
| Unit tests | `python3 -m unittest discover -s tests -p 'test_*.py' -v` | 0 | 108777 ms |
| Fast tier | `task fast` | 0 | 7934 ms |
| Pre-push tier | `task pre-push` | 0 | 111412 ms |
| Full tier | `task full` | 0 | 110796 ms |
| Measure | `task dev:measure` | 0 | 231613 ms |

Key outputs: `task dev:sync -- --dry-run` printed `No changes`; `task dev:check` and direct check printed `OK`;
`gates --project .` printed `ok`; `task dev:check-core-license-policy` printed `OK no dependency manifests found`;
`lefthook validate` printed `all good`; `actionlint` and `zizmor` printed no findings (`zizmor`
`No findings to report. Good job! (5 ignored, 2 suppressed)`); `markdownlint-cli2` reported `0 issues in 0 files`;
`mdformat --check` exited `0` with no findings; `ryl format` reported `40 files already formatted`; `tombi`
reported `28 files linted successfully` / `28 files did not need formatting`; `ruff format --check` reported
`216 files already formatted`; `ty check .` reported `All checks passed!`; the full unit suite reported
`Ran 353 tests in 108.538s` and `OK`; `openspec validate --all` reported
`Totals: 15 passed, 0 failed (15 items)` for fourteen specs and the active `remote-includes` change with 0 warnings.

`task dev:measure` reported machine-readable tier totals for the passing run: `fast` 8298 ms (13 tasks, all
exit `0`), `pre-push` 113056 ms (16 tasks, all exit `0`) and `full` 110876 ms (16 tasks, all exit `0`).

## Optional-pack verification evidence

### Stack expansion

- Centralized catalog provides expanded Python (`python.ruff`, `python.ty`, `python.uv`, `python.pytest`), optional
  TypeScript (`typescript.oxlint`, `typescript.oxfmt`, `typescript.tsc`, `typescript.vitest`) on Node LTS `22.24.0`
  with npm and `package-lock.json`, expanded Rust (`rust.rustfmt`, `rust.clippy`, `rust.nextest`, `rust.deny`) and
  optional Go (`go.fmt`, `go.vet`, `go.staticcheck`, `go.govulncheck`). `deny.toml` is limited to `[bans]` and
  `[sources]`; `core.license-policy` stays authoritative. `python.pytest`, `typescript.vitest`, `rust.nextest`,
  `rust.deny` and `go.govulncheck` stay out of hooks; `go.govulncheck` runs in `full` only with the documented
  vulnerability-database/network caveat, and unit fixtures never invoke it or use the network. Selecting `node` with
  `typescript` (or colliding individual components) fails closed before writes naming destination and components;
  legacy `node` behavior, `uv`/`pytest`/`oxlint`/`oxfmt`/`tsc`/`vitest`/`cargo-nextest`/`cargo-deny`/`go`/
  `staticcheck`/`govulncheck` pins, explicit backends, permissive metadata and absence of a `bun` pin are asserted by
  the stack tests. Offline stack fixtures sync/check without network or secrets; no Bun lockfile support is claimed.
- Targeted suite:
  `python3 -m unittest tests.test_devbase_core tests.test_toolchain tests.test_stack_python`
  `tests.test_stack_typescript tests.test_stack_rust tests.test_stack_go -v`
  exited `0`, 92 tests OK, 47557 ms.
- New pins clean install and binary starts are recorded in the clean toolchain table above (`uv` `0.14.0`,
  `pipx:pytest` `9.2.0`, `npm:typescript` `7.1.2`, `npm:vitest` `5.1.2`, `cargo-nextest` `0.9.154`, `cargo-deny`
  `0.22.3`, `go` `1.27.5`, `staticcheck` `2026.2.2`, `govulncheck` `1.11.0`).

### CI pack

- Optional `ci` profile over `ci.actionlint`, `ci.zizmor` and `ci.github`. Both `actionlint` and `zizmor` checks are
  mandatory selected-component checks mapped under `[profile_checks]` into `fast`/`full` with no bypass; hooks are
  deterministic, file-scoped and offline; `ghalint` is optional guidance only, not pinned, shipped or required. The
  five managed reusable `workflow_call` workflows and the composite `devbase-setup` action are materialized by sync;
  the caller `.github/workflows/ci.yml` stays project-owned and unmanaged. The setup action validates public HTTPS
  `base_source.url` without token, checks out the exact full commit into a cache/temp directory keyed by URL and
  commit, passes `--devbase <checkout>` to `dev:check`/pinned `dev:sync`, and pinned CI sync fails closed on
  fingerprint/commit mismatch or drift while a clean no-op prints `No changes`. The security workflow boundary
  consumes optional security tasks and provisions an offline Trivy cache in a separate online step; the docs-site
  workflow uses Node `22.24.0`/npm and Pages least-privilege permissions with no Bun/VitePress core pin or server
  runtime. Release policy uses immutable full `major.minor.patch` tags only after a green `full`, moving `major.minor`
  on patches, `main` latest, no `v` prefix, consumer SHA pinning allowed without weakening gates, and a manual release
  checklist with no automatic tag/release/publishing workflow. Dogfooding maps both CI checks in `fast` and `full`.
- `python3 -m unittest tests.test_ci_contracts tests.test_ci_workflows -v` exited `0`, `44 tests in 8.749s`, `OK`
  (8867 ms). Direct and task-level `actionlint`/`zizmor` checks on `.github/workflows` exited `0` with no
  findings.

### Security pack

- Optional, opt-in `security` profile over check-only `security.secrets` and `security.vulnerabilities`; `core` alone
  never selects it and DevBase dogfooding contains no security tasks. `security.secrets` generates
  `dev:check-security-secrets` and runs `gitleaks dir . --redact --no-banner --exit-code 1` (`gitleaks = "8.30.1"`,
  `full` only, mandatory redaction); `security.vulnerabilities` generates `dev:check-security-vulnerabilities` and runs
  `trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`
  (`trivy = "0.77.0"`, `full` only) with a separately provisioned offline cache via `TRIVY_CACHE_DIR`; a missing
  database fails closed non-zero and never reports a clean scan. Both reuse existing pins (no new pin), map under
  `[profile_checks]` into `full` only, add no hooks (the existing staged `secret-scan` hook stays the only secret
  hook), keep `packs/licenses/`/`core.license-policy` authoritative and unchanged, and do not duplicate or replace
  the license gate.
- Offline `tests/test_security.py` fixtures use fake gitleaks/Trivy binaries to verify exact argv/redaction, no
  secret marker leakage, missing-DB non-zero failure, cached-DB pass, selection/exclusion, fixture sync/check/gates
  and no security files contain secret material. No real Trivy vulnerability DB scan is claimed as green.
  `python3 -m unittest tests.test_security -v` exited `0`, `Ran 9 tests in 3.330s`, `OK` (4314 ms
  ms). Clean-install binary starts for existing `gitleaks 8.30.1` and `trivy 0.77.0` are in the table above.

### Bootstrap

- `scripts/bootstrap.py` is a standard-library offline renderer with `list` and `render`, dynamic sorted template
  discovery (skipping `_common` and hidden directories), deterministic substitution of only
  `@@PROJECT_NAME@@`/`@@COPYRIGHT_HOLDER@@`/`@@COPYRIGHT_YEAR@@`/`@@DEVBASE_SOURCE@@`, fail-closed validation and no
  overwrite without explicit `--force`. `templates/bootstrap/_common/` provides the shared skeleton selecting
  `core`+`ci` plus the stack overlay, preserving license policy in `pre-push`/`full` only, CI checks in
  `fast`/`full`, project-owned `.github/workflows/ci.yml` caller and composed `AGENTS.md` from core and stack agent
  rules with one H1. Four base templates (`python`, `typescript`, `rust`, `go`) render deterministically offline and
  inherit the Conventional Commits 1.0.0 rule in `AGENTS.md`, README and bilingual docs; the Python template's
  stdlib `unittest`/CLI smoke runs offline; isolated render/sync/check/gates fixtures pass and no secrets or
  unresolved placeholders remain. Docs-site, Tauri, DevBase skill and root `conventional-commits` shared files are
  separate changes; Bun is not pinned/default, Bun lockfiles stay fail-closed, license policy is unchanged and `full`
  remains the merge gate.
- `python3 -m unittest tests.test_bootstrap_contract tests.test_bootstrap_python tests.test_bootstrap_go`
  `tests.test_bootstrap_rust tests.test_bootstrap_typescript tests.test_bootstrap_docs_site`
  `tests.test_bootstrap_tauri -v`
  exited `0`, 78 tests OK, 11142 ms
  (includes 17 contract, 9 Python, 5 Go, 7 Rust, 15 TypeScript, 12 docs-site and 13 Tauri tests).

### Docs-site

- Temp fixture `/tmp/opencode/devbase-docs-site-evidence/docs-evidence` rendered by
  `python3 scripts/bootstrap.py render docs-site --project docs-evidence --holder "Example Organization"`
  `--year 2026 --devbase-source /home/kisev/Projects/Github/kisev/devbase --output <temp>`
  exited `0` in 56 ms, rendering 27
  files. Fixture commands exited `0`:
  - `python3 /home/kisev/Projects/Github/kisev/devbase/scripts/devbase.py sync --project .`
    printed `No changes` in 94 ms;
  - `python3 /home/kisev/Projects/Github/kisev/devbase/scripts/devbase.py check --project .`
    printed `OK` in 99 ms;
  - `python3 /home/kisev/Projects/Github/kisev/devbase/scripts/devbase.py gates --project .`
    printed `ok` in 90 ms;
  - a repeated dry-run printed `No changes`.
- `mise exec -- node --version` exited `0` (`v22.24.0`, 71 ms); `mise exec -- npm --version` exited `0` (`10.9.9`,
  230 ms). `CI=true npm ci --no-audit --no-fund` in the fixture exited `0` in 2022 ms (`added 126 packages in 2s`;
  npm registry access was used for installation and is reported honestly, while no secrets were used); installed
  VitePress version check `node -p "require('./node_modules/vitepress/package.json').version"` exited `0` and printed
  `1.6.4` in 44 ms. `VITEPRESS_BASE=/docs-evidence/ npm run docs:build` exited `0` in 3137 ms
  (`vitepress v1.6.4`, build complete in 2.68s) and `docs/.vitepress/dist/index.html` exists (with `en/`, `ru/`,
  `assets/`, `404.html`, `hashmap.json`, `vp-icons.css`). `VITEPRESS_BASE=/docs-evidence/ npm run docs:llms` exited
  `0` in 176 ms (`llms.txt` 2631 bytes/12 pages, `llms-full.txt` 31878 bytes); a second run produced identical
  SHA-256 hashes `a9d010453664f13505f9105dda2f40815aa2a666a951db0dd1e7ea15a8f766ca` (`llms.txt`) and
  `5fe0ae6b5039fc31e5f9a595b1457178cbe5624ba4a13a470da91501d6ac8fa9` (`llms-full.txt`). The rendered config selects
  `core`, `docs`, `ci`, materializes managed workflows and keeps project-owned `.github/workflows/docs.yml` unchanged.
- `python3 -m unittest tests.test_bootstrap_docs_site -v` covered template rendering, bilingual Diátaxis trees,
  language switches, VitePress config/base precedence, Pages caller, deterministic llms output, skeleton gates and
  rendered fixture sync/check/gates (included in the bootstrap target above, 12 tests); docs tests are included in
  the targeted docs suite.

### Tauri 2 Rust GUI template

- Temp fixture `/tmp/opencode/devbase-tauri-evidence/tauri-evidence` rendered by
  `python3 scripts/bootstrap.py render tauri-rust-gui --project tauri-evidence --holder "Example Organization"`
  `--year 2026 --devbase-source /home/kisev/Projects/Github/kisev/devbase --output <temp>`
  exited `0` in 57 ms,
  rendering 28 files. `devbase.py sync|check|gates` exited `0` (`check` `OK`, `gates` `ok`, repeated dry-run
  `No changes`; sync materialized managed workflows/setup action and left project-owned `.github/workflows/ci.yml`
  unchanged; manifest `schema_version = 3` with selected `core.*`, `ci.*`, `rust.*`, `typescript.*` components and
  MIT `LICENSE`).
- `mise exec -- tauri --version` exited `0` (`tauri-cli 2.13.1`, 122 ms); `mise exec -- rustc --version` exited `0`
  (`rustc 1.88.0`, 358 ms). `cargo metadata --manifest-path <fixture>/Cargo.toml --no-deps --format-version 1`
  exited `0` in 459 ms and `--no-deps --offline` exited `0` in 23 ms; both reported `tauri` requirement `^2.13.1`,
  `tauri-build` requirement `^2.8.1`, edition `2021`, `rust_version` `1.88`, cdylib/rlib/staticlib library target,
  binary target and custom build script. Full `cargo build` was not run because it would fetch/build the large Tauri
  dependency graph; this is an environment limitation, not hidden as a pass. The template uses Tauri 2 as the default
  Rust GUI, minimal TypeScript + Vite on Node LTS `22.24.0`/npm, capabilities `core:default` deny-by-default,
  signing/key environment variable guidance, icon generation instructions only (no binary placeholder icons), no
  Electron, no Bun pin and Rune documented only as a future stack with no implementation. `tests.test_bootstrap_tauri`
  (13 tests) covers static/render/fixture contracts offline and is included in the bootstrap target above.

### DevBase skill

- `skills/devbase/SKILL.md` plus `skills/devbase/references/foundation.md` and `optional-packs.md` are English,
  valid `npx skills` frontmatter (`name: devbase`, single non-empty description), linked, secret/placeholder-free and
  cover the current foundation, settled optional packs, Conventional Commits 1.0.0, operator permission boundaries
  and no consuming-repository modification. `npx skills` is operator-only and was not invoked by tests or hooks.
  `docs.mdformat` check and hook exclude `skills/**` while markdownlint still covers Markdown and all gates stay
  intact. `python3 -m unittest tests.test_devbase_skill -v` exited `0`, `Ran 12 tests`, `OK`
  (114 ms). No new tool pin, profile, component, sync destination or commit hook was added.

### Multilingual changelog

- DevBase keeps top-level `CHANGELOG.md` as a language chooser linking `changelog/en.md` and `changelog/ru.md`;
  localized files carry language-switch links, Keep a Changelog-style sections (`[Unreleased]`, version/date when
  released, `Added`, `Changed`, `Fixed`, `Removed`, `Security`) and human-written user-visible entries. The convention
  is documented in `templates/planning-rules/changelog.md` and bilingual `docs/en/reference/changelog.md` /
  `docs/ru/reference/changelog.md`, surfaces in `AGENTS.md`, `openspec/config.yaml`, governance/planning-rules,
  bootstrap common skeleton `CHANGELOG.md` plus `changelog/en.md`/`changelog/ru.md`, and `templates/agents/core.md`
  inheritance, and aligns the DevBase skill references. New locales add `changelog/<locale>.md` with language-switch
  links and a chooser entry. Commit messages follow Conventional Commits 1.0.0, but changelog entries are never
  auto-generated; no generator, release automation, tool pin, hook, task, CI check or new required gate is added.
  Sync does not manage `CHANGELOG.md` or `changelog/`. Initial `Unreleased` entries describe the foundation and
  settled optional packs without invented release tags or versions.
- Verification: `tests/test_planning_rules.py` (14 tests), `tests/test_devbase_skill.py` (12 tests),
  `tests/test_docs_examples.py` (34 tests) and the bootstrap contract/template tests cover the fragment, chooser and
  language links, sections, docs parity, skill guidance, rendered common files and agent inheritance, and absence of
  any new changelog generator or required gate. The multilingual-changelog worker's targeted evidence reported 138
  tests OK across the 10 changed/related modules and 75 tests OK for core/offline/templates; the final full suite and
  required gates are recorded in the final verification table above.

### Conventional Commits 1.0.0

- Documented in `templates/planning-rules/commits.md`, `templates/planning-rules/README.md`, `AGENTS.md`,
  `openspec/config.yaml`, EN/RU governance and planning-rules pages and the skill references; generated bootstrap
  projects inherit the same rule through composed `AGENTS.md` and README/docs tests. `tests/test_planning_rules.py`
  covers format, all types, imperative English, breaking-change markers `!`/`BREAKING CHANGE:`, no secrets, no
  history rewrite, DevBase/consuming/generated scope and absence of new commitlint/hook/check/tool gates.
  `python3 -m unittest tests.test_docs_examples tests.test_planning_rules`
  `tests.test_templates_hooks tests.test_offline_project -v`
  exited `0`, 72 tests OK, 17380 ms (34 docs
  examples, 14 planning rules, 19 templates/hooks and 5 offline-project tests). Archiving was performed by explicit
  operator command; no commit, push or history rewrite was performed.

### Foundation regression suites

- `python3 -m unittest tests.test_pack_license tests.test_base_source -v` exited `0`, `42 tests in 12.428s`, `OK`
  (12552 ms): 25 license-pack tests and 17 base-source tests cover offline policy tiers,
  SPDX/exception/unsupported-manifest fail-closed behavior, schema v3 provenance, legacy v2 outdated/upgrade,
  fingerprint/commit/drift fail-closed pinned sync, explicit local sync, self-hosted `source = "."`, offline
  manifest-only rejection, CI setup checkout and no-fetch hooks. `tests/test_docs_examples.py` remains green
  including baseline, localized links, language switches, identical fenced blocks and no-secret checks.

## Remote includes change evidence

- Archived change `openspec/changes/archive/2026-12-21-remote-includes/` implements remote GitHub adoption through
  `remote/taskfile.yml` and `remote/lefthook.yml`; consumer root `taskfile.yml` includes
  `https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main` with `flatten: true` and root
  `lefthook.yml` uses `remotes` (`git_url: https://github.com/kisev/devbase.git`, `ref: main`,
  `configs: [remote/lefthook.yml]`). `task dev:setup`, `dev:sync`, `dev:check`, `dev:gates` and `dev:measure`
  resolve the selected ref (`main` default, release tags or full commit SHA), fetch it into a temporary directory
  unless optional `DEVBASE_SOURCE` is set, pass `--devbase <checkout>` with `--remote`, and leave no project-owned
  DevBase checkout behind. Remote lefthook jobs check selected effective components via
  `python3 .devbase/devbase.py component-enabled ...` and skip unselected components including `core.lefthook`;
  hooks stay offline with tool-managed remote include caches. Floating `main` checks still report modified or
  missing managed files and do not fail solely because upstream advanced; explicit `task dev:sync` updates managed
  content and provenance. No local DevBase checkout, symlink or `source` path is required, and no new tool pin or
  consuming-repository change was added.
- Before review, `python3 -m unittest tests.test_remote_includes -v` exited `0`, `Ran 4 tests in 0.858s`,
  `OK` (1005 ms). It covers remote taskfile task entries, default `main` ref, `DEVBASE_SOURCE`, `--remote` and
  `USER_WORKING_DIR`, remote lefthook component guards, setup/config/sync/check/component-enabled without a local
  checkout, and floating-main check behavior with modified-file drift detection.
- Docs and skill snippet coverage for the remote adoption flow remains in `tests/test_docs_examples.py`
  (34 tests) and `tests/test_devbase_skill.py` (12 tests); the full suite and required gates are recorded in the
  final verification table above.

## Advisory OpenSpec verify closeout

Advisory `openspec-verify-change` (`opsx verify`) was completed for all nine optional-pack changes before archive
(now under `openspec/changes/archive/2026-12-20-*`) after all tasks were marked complete. Findings were addressed
(including OpenSpec long-requirement warning cleanup, the Conventional Commits docs-test assertion and residual EN/RU
stacks documentation backtick and docs-site long-line markdownlint fixes), and no CRITICAL findings remain; each
archived task record documents its verify closeout. Verify is advisory only and never replaces tests, `task fast`,
`task pre-push`, `task full`, `openspec validate --all` or explicit operator approval. No commit, push, tag or history
rewrite was performed; commit or push requires an explicit operator command.

## Unconditional pre-push commands on 2026-12-27

Measured on the working tree changes on top of `4c7eee2` (not a commit), one strictly serial pass:
`mise exec -- task pre-push` then `mise exec -- task full`. Both exited 0. Each passed 499 unittest
tests (`315.100 s` and `314.887 s` of unittest time) and `openspec validate --all` with 40 items.
The isolated local Git probe and regression tests are recorded in
`openspec/changes/unconditional-push-commands/verification.md`.

| Command | Exit | Seconds | Tests |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 329.684 | 499 passed (unittest 315.100 s), 40 OpenSpec items |
| `mise exec -- task full` | 0 | 328.611 | 499 passed (unittest 314.887 s), 40 OpenSpec items |

## Active stock hook migration on 2026-12-28

Measured on the working tree changes on top of `4d02e47` (not a commit), one strictly serial pass:
`mise exec -- task pre-push` then `mise exec -- task full`. Both exited 0. Each ran 523 unittest tests
with zero skipped (`394.851 s` and `400.787 s` of unittest time) and `openspec validate --all` with
42 items. Targeted isolated-repository probes, real tmpfs/ext4 measurements and advisory verification are recorded in
`openspec/changes/preserve-active-hook-migration/verification.md`.

| Command | Exit | Seconds | Tests |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 410 | 523 passed, 0 skipped (unittest 394.851 s), 42 OpenSpec items |
| `mise exec -- task full` | 0 | 416 | 523 passed, 0 skipped (unittest 400.787 s), 42 OpenSpec items |

## Verify update source on 2026-12-28

Measured on the stable working tree on top of `130e52f` (not a commit), with one strictly serial pre-push then full
sequence after the reviewed test fixture adaptations. The first `mise exec -- task pre-push` attempt exited 201 after
541 unittest tests (380.429 s): 74 failures and 1 error because directly affected tests still called the engine with
`sync --remote` or `setup --remote` without the verified target arguments and a few docs/template assertions expected
the old examples. The cause was limited to those test/documentation inputs; `remote/taskfile.yml` did not change.
The adapted tree then passed both gates. The successful pre-push run exited 0 in 456.719 s with 541 passed tests
(440.171 s unittest) and 0 skipped; `openspec validate --all` passed 43 items. The subsequent full run exited 0 in
473.004 s with 541 passed tests (456.342 s unittest) and 0 skipped, 43 OpenSpec items. The reviewed
`remote/taskfile.yml` SHA-256 is
`c4648e45fad86457df38d04c22c207519fe1ecd5b414cb307b2541f3fb7ef111`; local sync reported `No changes`.
Advisory verification and the synthetic probe/simulation record are in
`openspec/changes/verify-update-source/verification.md`.

| Command | Exit | Seconds | Tests |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` (first attempt) | 201 | 395.361 | 541 tests, 74 failures, 1 error (unittest 380.429 s) |
| `mise exec -- task pre-push` | 0 | 456.719 | 541 passed, 0 skipped (unittest 440.171 s), 43 OpenSpec items |
| `mise exec -- task full` | 0 | 473.004 | 541 passed, 0 skipped (unittest 456.342 s), 43 OpenSpec items |

## License, gofmt and mise drift checks on 2026-12-28

Verified the working tree on top of `1c92e55` (not a commit) with the combined `reject-unknown-license-allow`,
`propagate-gofmt-failures` and `report-table-mise-drift` changes. Standard local sync refreshed only
`.devbase/manifest.json` and a second sync reported `No changes`. The first `mise exec -- task fast` exited 201 because
markdownlint found long lines in the new OpenSpec changes and ruff flagged a literal full-width digit in the #8 test.
The changes were wrapped, the test digit was escaped without changing its value, the #8 test was rerun, and
`mise exec -- task fast` then exited 0 in 12 s. `mise exec -- openspec validate --all` exited 0 with 46 items.

The two heavy gates ran serially on the same stable tree with no edits between them:

| Command | Exit | Seconds | Unittest tests | Unittest seconds | OpenSpec |
| --- | --- | --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 469 | 547 passed, 0 skipped | 452.783 | 46 passed, 0 failed |
| `mise exec -- task full` | 0 | 466 | 547 passed, 0 skipped | 450.950 | 46 passed, 0 failed |

Both gates ran every required task in compact order: `devbase-check`, `lefthook-validate`, both CI checks, all docs
and Python checks, `dev:check-core-license-policy`, `test` and `openspec-validate`. All exited 0. Targeted #6 pack
tests passed 9 tests in 4.260 s; related documentation, template and skill tests passed 14 tests in 2.126 s; the #8
ambiguous-pin test passed 1 test in 0.275 s after the escape fix. Temporary Git commits, tags and worktrees occurred
only inside disposable test fixtures; no DevBase commit, tag, push, hook installation or archive occurred during these
gates.

## CI guard and Lefthook ref cache package on 2026-12-28

Measured on the working tree on top of `f45359b` (not a commit), one strictly serial pass:
`mise exec -- task pre-push` then `mise exec -- task full`. Both exited 0. Each ran 557 unittest tests with zero
skipped (`426.770 s` and `469.388 s` of unittest time) and `openspec validate --all` with 48 items. The reviewed
`remote/taskfile.yml` SHA-256 is `81d805e653629dca47af239ddf7f9608e7150d318d7ad168bef42f70f3a807cd`; standard local
sync reported `No changes`. Targeted CLI, remote-include, composite, isolated-host-CI, hooks and documentation checks
are recorded in `openspec/changes/guard-ci-pair-before-engine/verification.md` and
`openspec/changes/encode-lefthook-ref-cache/verification.md`.

| Command | Exit | Seconds | Tests |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 451.791 | 557 passed, 0 skipped (unittest 426.770 s), 48 OpenSpec items |
| `mise exec -- task full` | 0 | 485.233 | 557 passed, 0 skipped (unittest 469.388 s), 48 OpenSpec items |

## Native hooks and check dispatch on 2026-12-29

Linux x86-64, Task 3.55.0, mise 2026.12.20. Each comparison used separate disposable Git repositories.
The first install attempt failed on DNS (exit 1, 0.12 s). Retrying with network access in empty mise
directories installed [prek 0.6.2 (MIT)](https://github.com/j178/prek/blob/v0.6.2/LICENSE).
The pre-commit 4.7.0 run checks interoperability only.

| Command or fixture | Exit | Seconds |
| --- | --- | --- |
| `mise install aqua:j178/prek@0.6.2` | 0 | 22.92 |
| `mise exec aqua:j178/prek@0.6.2 -- prek --version` | 0 | 0.01 |
| Root YAML, 13 checks passed once per manager | 0 | 5.14 |
| Go, shell and Tombi, partial edits in nested paths with spaces | 0 | 3.45 |
| Ruff, message rejection and empty push | 0 | 3.57 |
| Stock Lefthook 2.3.3 transition | 0 | 0.25 |

Both managers ran `validate-config .pre-commit-config.yaml` and `install --config .pre-commit-config.yaml`.
Each tool rejected the invalid staged example and accepted the corrected one (Git exits 1 and 0).
The index and pending text survived both outcomes, including the first Ruff commit. A rejected
message blocked the commit. The project push task ran once and rejected an empty commit pushed
to a local bare remote. Installing over a prior hook ran two checks. After `lefthook uninstall`,
a fresh `prek install --config .pre-commit-config.yaml` ran one. No live hooks were changed.

`python3 -m unittest tests.test_runtime_hooks tests.test_shell_shfmt tests.test_project_tombi tests.test_tombi_uv`
passed 25 tests (exit 0, 23.19 s). Missing Ruff or a missing required YAML failed offline.
Ordinary staged Tombi ran lint and format once each. Only tree checks applied the extra uv schema.
`task --offline dev:check-python-ruff-check` and `task --offline dev:check-docs-tombi-format` each launched the
tool once and exited 0 on both revisions. Nested Task launches per command fell from one in 0.3.0 to zero.

## Parallel pytest checks on 2026-12-29

Linux x86-64, 24 logical CPUs, Python 3.15.3, uv 0.14.0, Task 3.55.0. Both runs used prepared tools.
The comparison covers the public local gate, including checks outside pytest. CI also runs a separate measurement.

| Checkout | Command | Exit | Test seconds | Total seconds |
| --- | --- | --- | --- | --- |
| `373ac18` | `task full` | 0 | 298.366 | 317.85 |
| Pytest migration on `373ac18`, 14 workers | `task full` | 0 | 30.57 | 50.35 |

`uv sync --locked` installed pytest 9.2.0 and pytest-xdist 3.9.0. Both distributions declare MIT.
The advisory inventory still reports incomplete license evidence. The two compact gate tests launched Task
56 times in total, down from 136. The seven bootstrap suites now share their common checks.

An exported tree lacked Git history. Repeating discovery in a clone passed 484 cases and 2,157 subtests.
The first parallel migration run exposed 11 cache placement errors. Moving the caches outside the fixture
projects fixed them. Formatting checks also caught generated pytest cache documentation and Markdown and TOML
formatting issues. The corrected `task --offline fast` passed in 14.17 seconds (exit 0).
`uv run --locked --offline pytest -q --durations=20 --tb=short` passed 489 cases and 2,152 subtests in
41.54 seconds (exit 0). Four former subtests became separate cases and the standalone pin check moved to
the lock assertions. A new CI preparation test and a second explicit sequence account for the other changes.

Both generated projects passed offline. Each longer tier ran both greeting cases once and failed on an injected
assertion. Two workers took about a second for this tiny suite. Serial debugging took about 0.04 seconds.
Use a project name distinct from the test dependencies so uv can resolve the lock.

## Next step

The `vibe` adoption pilot remains a separate OpenSpec change in `vibe`, gated by the readiness gate in
[Governance](../explanation/governance.md) and referencing the DevBase `base_source` commit and `base_fingerprint`
from the synced manifest.
