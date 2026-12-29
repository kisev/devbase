# Tasks

## 1. Shared installation compatibility

One owner sequences shared paths. Owned paths: `scripts/devbase_hooks.py`, `tests/test_runtime_hooks.py`, optional
narrow test module, `docs/{en,ru}/reference/cli.md`, `docs/{en,ru}/how-to/update-base.md`, related hook docs,
`skills/devbase/**` if needed, `changelog/{en,ru}.md`, this change and `.devbase/manifest.json` generated only by
standard local sync. No dependencies; preserve other changes and main specs.

- [x] 1.1 Implement worktree inventory and compatibility preflight in `scripts/devbase_hooks.py`: effective hooks paths
  and `core.hooksPath` origin/scope for every tree, effective merged Lefthook groups and personal-config boundaries
  with offline declarative dump, read-only launcher verification, extra known wrapper detection, preserved user
  events, strict `_siblings` recheck under lock and pre-lock/under-lock refusal before shared launcher or wrapper
  writes. Contract: incompatible or unresolved shared state refuses with exact path/reason and zero shared changes;
  compatible trees keep normal behavior. Acceptance: targeted runtime tests plus reviewed isolated stand.
- [x] 1.2 Cover both audit failures and safety boundaries in `tests/test_runtime_hooks.py`: personal pre-push group
  mismatch and shared relative `.git/hooks` in a linked tree with zero shared changes and no false `hook-check`; extra
  known wrapper refusal with byte/inode preservation; conflicting launcher/wrapper refusal before writes; user hook
  event preservation; deterministic race between early check and lock refusal; compatible repeated setup bytes; single
  tree without neighbors. Owned paths: tests and optional fixture. Acceptance: targeted tests pass offline, no real
  DevBase checkout hooks or network.
- [x] 1.3 Document exact refusal reasons, inventory versus preview/apply boundaries, compatible personal settings and
  owner review for extra wrappers in `docs/{en,ru}/reference/cli.md`, `docs/{en,ru}/how-to/update-base.md`, related
  hook guidance, skill if needed and `changelog/{en,ru}.md`. Acceptance: localized docs checks and formatting pass.
- [x] 1.4 Refresh `.devbase/manifest.json` only with standard local
  `python3 -I -B scripts/devbase.py sync --project .`, run targeted tests, `openspec validate --all`, docs checks and
  `mise exec -- task fast`; record outcomes in this change when ready. No pre-push/full, baseline, advisory verify,
  commit, archive, consumer or real hook installation changes.
- [x] 1.5 Review follow-up: isolate inventory tool lookup with absolute PATH anchored to the initiating tree (including
  empty/relative elements and child Git), preserve staged snapshot checks through the internal private marker without
  path/env/copy bypass, reject mandatory pre-commit `exclude_tags` suppression including `devbase-runtime` and all
  selected nested staged job names, reject ambient `LEFTHOOK_CONFIG` overrides, restrict managed hook inspection to
  managed events with no symlink following and bounded single reads, preserve foreign events/files, and reject
  duplicate actual Git directories/indexes by path and existing device/inode identity including missing indexes before
  the first commit. Owned paths: `scripts/devbase_hooks.py`, `tests/test_runtime_hooks.py`, this change,
  docs/skill/changelog and generated manifest. Acceptance: targeted new/adjacent regressions, OpenSpec validation,
  standard sync and fast pass; full `tests.test_runtime_hooks` runs in final gates.
