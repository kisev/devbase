# Tasks

## 1. Unconditional pre-push commands and jobs

One owner sequences shared files. Owned paths: `scripts/devbase_hooks.py`, `tests/test_runtime_hooks.py`,
`docs/{en,ru}/reference/cli.md`, `changelog/{en,ru}.md`, `skills/devbase/**` if needed, this change directory and
`.devbase/manifest.json` generated only through standard local sync. No dependencies; do not touch existing changes,
main specs, wrappers or consumers.

- [x] 1.1 Replace the pre-push classifier with strict effective-dump validation for simple unconditional `commands`
  and `jobs` (allowlisted fields and types, tags boundary, exact Lefthook 2.3.3 file-template substrings, merged
  personal config fail-closed, visible unsupported keys rejected while fields omitted by Lefthook are not visible
  boundaries), while keeping the single wrapper invocation and hook-check protocol unchanged. Contract: only groups
  entirely made of supported entries return `--force`; every other group keeps native selection. Acceptance: targeted
  unit/integration tests cover equivalent commands and jobs, tags, personal filtered config, shell parameters,
  real file templates, visible/omitted fields with independent preflight and dispatch checks, and no regression for
  existing guarded jobs.
- [x] 1.2 Add isolated runtime-hook regressions using `git hook run` with real refs/stdin (empty, equal, new ref,
  empty commit ahead, multiple refs, deletion), body code 42 blocking and 0 allowing, exact arguments with spaces,
  final LF and order, one body execution per entry, personal filters, unmatched `glob` zero and matched one, and no
  repeated group/LFS. Do not invoke real `git push` in this mandatory suite. Owned paths:
  `tests/test_runtime_hooks.py` and optional narrow fixture; acceptance: targeted tests pass without network or
  writes to DevBase.
- [x] 1.3 Add a separate reproducible synthetic local Git probe under this change that performs real `git push` to a
  disposable local bare receiver for every supported scenario, records actual exit codes, body starts/finishes,
  arguments, stdin bytes, ref outcomes and glob counts, and runs offline with isolated HOME/TMPDIR/config/caches.
  Acceptance: rerun extracts evidence into `verification.md` without static substitution of dispatch results.
- [x] 1.4 Document exact supported forms, mixed/filtered and personal boundaries, preserved guarantees and the
  behavior change for previously skipped commands in `docs/{en,ru}/reference/cli.md`, `changelog/{en,ru}.md` and the
  skill foundation reference if needed. Acceptance: localized docs checks, markdownlint and mdformat pass.
- [x] 1.5 Refresh `.devbase/manifest.json` only with standard local
  `python3 -I -B scripts/devbase.py sync --project .`, then run targeted tests, `openspec validate --all` and
  `mise exec -- task fast`. Record measured results in `verification.md`; do not run pre-push/full, baseline, advisory
  verify, commit, archive or consumer changes.
