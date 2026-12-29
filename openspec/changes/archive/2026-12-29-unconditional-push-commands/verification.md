# Verification

Measured on the working tree changes on top of `4c7eee2`, not on a commit, with the pinned Linux toolchain
(Git 2.53.0, Task 3.55.0, Lefthook 2.3.3, Python 3.15.3).

## Isolated local Git probe

`openspec/changes/unconditional-push-commands/probe.py` creates disposable synthetic source, consumer, home,
cache, bare receiver, local file transport and Git configuration. It installs wrappers with `task -y dev:setup`,
executes the real `lefthook` binary through a tracing wrapper that only logs argv and `exec`s it, and records
JSONL with `transport`, exit code, body events (entry, argv, stdin, code), `lefthook_runs`, and `refs_before` /
`refs_after` snapshots of the local bare receiver. Assertions check exact expected entries, argv, stdin bytes,
body code, Git exit code, ref changes and one `lefthook run pre-push` call per case.

Reproduction writes to a fresh temporary path and does not overwrite the saved evidence:

```bash
out=$(mktemp "${TMPDIR:-/tmp}/devbase-push-probe.XXXXXX.jsonl")
mise exec -- python3 -I -B openspec/changes/unconditional-push-commands/probe.py > "$out"
```

The saved `evidence.jsonl` was updated only after reviewing a fresh run; OIDs vary between runs, and all probe
assertions ran inside the script. It has 31 JSONL records with no private paths (temporary paths are normalized
to `$PROBE`):

- 29 records use real `git push` between disposable test repositories: 13 per `jobs`/`commands` form covering
  empty input, new-ref rejection/allowance, empty-commit-ahead rejection/allowance, multiple-refs
  rejection/allowance, deletion prepare/rejection/allowance, order, shell-parameter rejection and native
  file-template selection, plus 3 personal-config push records for empty input, unmatched `glob` and matched
  `glob`.
- 2 records use `git hook run --to-stdin=<file>` with real OIDs and synthetic equal-upstream stdin because Git's
  real transport does not send equal refs. They verify code 42 rejection, exact argv/stdin and unchanged refs.
- Every record reports `lefthook_runs: 1`; rejected updates preserve `refs_before`, while allowed updates match
  the expected ref snapshot. The `jobs` and `commands` shell-parameter records prove `echo "${profiles:-prod}"`
  runs once (marker `prod`) with code 42 and no created ref; the `file-template-native` records prove real
  `${push_files}` is not forced and creates the new ref with zero body calls.
- The personal records prove filtered personal config keeps native selection: unmatched `glob` calls only the
  project job, matched `glob` calls the project job and personal job once each, with exact stdin per entry.

## Regression tests without push

The mandatory suite does not execute `git push`. `mise exec -- python3 -m unittest -v` passed the five targeted
follow-up tests in `26.051s`:

```text
test_push_shell_parameters_and_file_templates ... ok
test_conditional_and_unknown_push_groups_stay_native ... ok
test_unconditional_push_commands_and_jobs ... ok
test_push_personal_filters_and_glob ... ok
test_clone_dispatch_and_verify ... ok
```

The P1 regressions cover both `commands` and `jobs` for `${profiles:-prod}` (preflight `--force`, observed body
marker, code 42) and the four exact Lefthook file-template substrings in shell/quoted contexts (preflight empty,
observed native dispatch). The P2 tests assert preflight `--force`/empty and observable body dispatch separately:
visible unsupported fields (`glob`, `skip`, `interactive`, `timeout`, command `priority`, `exclude_tags`) stay
native with no markers, while `jobs.priority` is absent from the effective dump and therefore follows the simple
shape with `--force` and one marker. The earlier full runtime-hook run on the preceding working snapshot was
`17/17` in `60.792s`; it was not repeated after the review follow-up.

## Gates and manifest

- `python3 -I -B scripts/devbase.py sync --project .` printed `UPDATE .devbase/manifest.json` and changed no other
  tracked path.
- `mise exec -- openspec validate --all`: `40 passed, 0 failed` (the existing unrelated `stacks` archive info remains).
- `mise exec -- task fast`: exit code `0` (markdownlint 0 issues, mdformat, ryl, tombi, ruff check/format, ty,
  actionlint and zizmor all passed).

No `pre-push`/`full`, baseline, advisory verify, commit, archive, publication, consumer/Vibe changes or real
checkout hook changes were performed.

## Final gates and advisory verify

Measured on the working tree changes on top of `4c7eee2` (not a commit), with no behavioral, test or documentation
changes after the independent review before these gates. One strictly serial pass, both exit 0:

| Command | Exit | Seconds | Tests |
| --- | --- | --- | --- |
| `mise exec -- task pre-push` | 0 | 329.684 | 499 passed (unittest 315.100 s), 40 OpenSpec items |
| `mise exec -- task full` | 0 | 328.611 | 499 passed (unittest 314.887 s), 40 OpenSpec items |

Advisory `openspec-verify-change` (`opsx verify`) used the change artifacts and the implementation/tests above.
No findings required behavior, test or artifact rewrite after review; only baseline and this verification report were
added. The report is advisory and does not replace the gates.

| Dimension | Status |
| --- | --- |
| Completeness | 5/5 tasks, 1 ADDED requirement |
| Correctness | 1/1 requirement covered, 3 scenarios covered |
| Coherence | Design decisions followed; 1 suggestion |

Issues: CRITICAL none; WARNING none. SUGGESTION: design Context names the former `_unfiltered_push` helper while
`scripts/devbase_hooks.py` now calls `_unconditional_push`; behavior and decisions match, so no post-review artifact
edit was made.

Final assessment: No critical issues or warnings. 1 suggestion to consider. Ready for archive (with noted
improvement). Archive was not performed; commit remains subject to explicit operator command.
