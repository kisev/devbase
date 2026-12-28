# Verification Report: verify-update-source

Advisory `openspec-verify-change` (`opsx verify`) review of the implemented change against proposal, delta specs,
design and tasks. Verification is advisory and does not replace tests, `task fast`, `task pre-push`, `task full`,
`openspec validate --all` or explicit operator approval.

## Summary

| Dimension | Status |
| --- | --- |
| Completeness | 7/7 tasks complete; 5/5 ADDED requirements present |
| Correctness | 5/5 requirements mapped; 13/13 scenarios covered by implementation and synthetic tests |
| Coherence | Design decisions followed; no issues found |

## Completeness

- Tasks: 7/7 complete (`openspec instructions apply --change verify-update-source --json`, state `all_done`).
- Delta specs: `remote-includes` adds 3 requirements (trusted digest binding, moving-ref exact target and Lefthook
  record, old-loader boundary and compatible manifest restore); `sync` adds 2 requirements (verified remote apply and
  separation from locked check/pinned CI no-op).
- No REMOVED or RENAMED requirements.

## Correctness and scenario mapping

- Trusted include digest and root association: implemented in `remote/taskfile.yml` (native `ROOT_TASKFILE`,
  `vars.DEVBASE_TASKFILE_SHA256`, direct `includes.devbase` `taskfile`/`flatten: true`/`checksum`, canonical
  `DEVBASE_TASKFILE` substitution and ambiguity refusal) and `scripts/devbase.py` verified target validation. Covered
  by `tests/test_remote_includes.py` including the two-source A/D refusal, neighbor-include positive control,
  zero-write and marker assertions.
- Exact moving-ref target and fresh adoption: explicit full target is required for fresh preview/setup/sync; no
  branch/tag re-resolution or `clone --branch` remains. Covered by fresh A/B marker tests, tag-move R7–R9 test,
  raw-SHA checksum/Lefthook tests and pinned CI no-op tests.
- Old-loader boundary and manifest restore: new engine refuses remote writes without verified target; existing
  manifest restore uses exact manifest commit and compatible old flags; old 0.2.0 CLI is not passed unsupported
  expected-flags. Covered by `test_setup_restore_uses_manifest_and_old_cli_without_new_flags` and
  `test_old_loader_without_target_refuses_before_writes`.
- Verified remote apply: target commit and include digest checked before candidate launch; mismatch exits non-zero
  with no project writes. Covered by marker positive control (marker reachable for successful candidate) and refusal
  marker absence (including setup restore digest mismatch).
- Locked check and pinned CI sync separation: content-based offline check preserved when main advances; pinned CI
  sync stays no-op only. Covered by existing and new remote/runtime tests.

## Trust boundary

- The project-owned root Taskfile is trusted project input. Native Task resolves and verifies
  `includes.devbase.checksum` before any include command runs when Task 3.55.0 loads the include; the entrypoint
  does not claim to establish primary trust inside already executing untrusted root code.
- The entrypoint receives native `ROOT_TASKFILE` and the declared digest as arguments, then strictly checks only
  that actual root file (no general YAML parser or sibling-text search): anchored digest under top-level `vars`,
  direct `includes.devbase` with `flatten: true`, matching canonical `taskfile` (literal or
  `{{.DEVBASE_TASKFILE | default "..."}}` honoring the environment override) and native `.TASKFILE`. Missing,
  ambiguous or neighbor-supplied checksum associations refuse before candidate fetch/launch and before project
  writes; distinct legitimately-named project includes remain accepted.
- Before launching fetched candidate `scripts/devbase.py`, the entrypoint verifies exact commit `HEAD` and SHA-256
  of candidate `remote/taskfile.yml` against the trusted target; the candidate cannot self-report proof. Raw SHA
  mode additionally validates exactly one matching Lefthook remote record (canonical URL, exact ref, configs) without
  executing project hooks.

## Old 0.2.0 transition and restore

- Restore of an existing manifest fetches the exact manifest commit, compares fetched include bytes with the
  declared trusted digest before launch and invokes the engine with only old-CLI-compatible flags (`--devbase`,
  `--remote`, existing `--ref` behavior); it never passes unsupported `--expected-*` flags to an old CLI.
- A synthetic old-CLI wrapper (self-contained `scripts/devbase.py` that rejects `--expected-*` with 201 and records
  argv) proved restore succeeds without those flags; a digest mismatch refuses without launching the wrapper marker
  and without manifest changes; explicit transition through a reviewed new `dev:sync --target-commit` then locked
  `task --offline dev:check` succeeds. Tests synthesize the old CLI and do not bind to checkout git history.
- Old cached loader bytes cannot provide the new protection: the new engine refuses remote writes lacking the
  verified target binding with migration guidance. Docs (`docs/en/how-to/update-base.md`,
  `docs/ru/how-to/update-base.md`, skill references) distinguish restore, reviewed new sync, and locked check.

## Real probes and simulations

- Task 3.55.0 synthetic probe (`/tmp/opencode/task-contract-*`): checksum literal and YAML anchor alias work for
  local and Git includes and reject changed bytes with exit 111 before any marker; templated checksum is not
  rendered; remote `.TASKFILE` is a URL, not loaded bytes; cached offline old include passes while online/`--download`
  refresh rejects old checksum before marker; pre-verified local input works with an advanced `main`.
- Isolated synthetic project/Git fixtures (own HOME/TMPDIR/XDG, `file://` instead of external network):
  - E63–E65: mismatched include/runtime sync refuses before candidate marker and writes no project files; consistent
    locked check remains valid.
  - R7–R9: moved tag with identical include bytes applies only the explicit planned commit or requires a new target.
  - Two-source root `reviewed.yml` vs `actual` remote include: loader refuses before candidate marker with zero
    project writes; positive control with the same target commit writes marker C in dry-run and leaves project files
    unchanged; neighbor `project.yml` include accepted.
  - Raw SHA missing checksum, wrong Lefthook ref, two remotes, wrong configs all refuse before writes/marker.
  - Old 0.2.0 wrapper restore and reviewed transition marker checks pass.
- Targeted tests (via `mise exec`): remote/runtime/bootstrap/skill/docs/stack/CI fixture adaptations passed after the
  first pre-push failure; final `task --offline fast` passed.

## Gate evidence

- First `mise exec -- task pre-push`: exit 201, 395.361 s, 541 tests (380.429 s), 74 failures + 1 error due
  directly affected test fixtures calling remote engine without verified target arguments and stale docs/template
  expectations; fixed in test fixtures/docs only, `remote/taskfile.yml` unchanged.
- Retry `mise exec -- task pre-push`: exit 0, 456.719 s, 541 passed, 0 skipped, 43 OpenSpec items.
- `mise exec -- task full`: exit 0, 473.004 s, 541 passed, 0 skipped, 43 OpenSpec items.
- `openspec validate --all`: 43 passed, 0 failed. Local sync: `No changes`.
- Reviewed `remote/taskfile.yml` SHA-256:
  `c4648e45fad86457df38d04c22c207519fe1ecd5b414cb307b2541f3fb7ef111`.

## Issues and limits

- CRITICAL: none.
- WARNING: none.
- SUGGESTION: none.
- Limits: probes used local `file://` remotes and sanitized HTTP loopback fixtures, not hosted GitHub Actions or real
  network/TLS; old CLI compatibility was simulated synthetically rather than fetching historical 0.2.0 objects; no
  archive, push, tag, release or consuming-repository change was performed. All checks ran advisory-only before any
  explicit commit decision.

## Final Assessment

All checks passed. Ready for archive review under the advisory process.
