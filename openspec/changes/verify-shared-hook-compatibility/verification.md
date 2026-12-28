# Verification

Measured on the working tree changes over `ea213f4` with isolated disposable Git repositories and pinned tools
(Git 2.53.0, Task 3.55.0, Lefthook 2.3.3, Python 3.15.3). No DevBase hooks, consumer repositories or real hooks in
this checkout were executed or modified.

## Full runtime suite and targeted regressions

`mise exec -- python3 -m unittest -v tests.test_runtime_hooks` passed all `31` tests in `114.175s` (`1:54.36`
wall time), `OK`. Final targeted rerun of the 13 new/regression methods passed in `29.565s` (`29.801` wall time),
`OK`:

- inventory PATH isolation markers: `test_inventory_tools_ignore_linked_relative_path` proves empty/relative `PATH`
  elements use only the initiating tree's marked `git` and `lefthook`, both from main and linked, with zero markers in
  the sibling tree.
- partial index and snapshots: existing `test_split_project_and_yaml_on_linked_index` plus
  `test_partial_index_single_snapshot_hook_check` cover single and linked partial staged snapshots, alternative
  `GIT_INDEX_FILE`, unchanged indexes and hook-check compatibility; `test_false_neighbor_with_duplicate_git_dir_and_index`
  refuses duplicate actual Git directory/index registrations.
- mandatory pre-commit jobs: `test_pre_commit_exclude_tags_cannot_suppress_mandatory_jobs` refuses personal
  `exclude_tags: [devbase-guard, devbase-staged]` with zero shared changes, allows a project tag exclusion, and proves
  real `git hook run pre-commit` still rejects a badly staged shell file through mandatory dispatch.
- overrides: `test_lefthook_config_override_refuses_before_shared_writes` covers absolute and relative
  `LEFTHOOK_CONFIG` refusal with unchanged hooks/launcher, and clean neighbor `hook-check` without override.
- managed hook files: `test_user_files_stock_post_commit_and_symlink_safety` preserves configured stock `post-commit`,
  a mode-000 foreign `save.note` and an unrelated executable 1 MiB backup; a spy proves those files are not opened,
  and an extra symlink at managed `pre-push` is refused by hook-check/setup and real hook run without changing it.
  `test_extra_known_wrappers_refuse_without_removal` still covers known DevBase/stock managed wrappers.
- shared setup base cases remain green: first audit personal-group mismatch and shared-relative/worktree hooks path,
  conflicting launcher before writes, compatible single/linked repeats preserving user events, deterministic race
  refusal with zero shared changes, and extra launcher/path checks.

## Follow-up targeted verification

The review follow-up ran only the new and adjacent cases (no repeat of full `tests.test_runtime_hooks`):
`test_pre_commit_exclude_tags_cannot_suppress_mandatory_jobs`, `test_unregistered_snapshot_copy_refuses`,
`test_hardlinked_index_between_worktrees_refuses`, `test_partial_index_single_snapshot_hook_check`,
`test_split_project_and_yaml_on_linked_index`, `test_false_neighbor_with_duplicate_git_dir_and_index` and
`test_split_tombi_before_first_commit`. The combined run finished in `17.542s` with six passing cases and one assertion
string mismatch in the exclude test; after correcting that expected output to ASCII-checkable text, the exclude test
passed alone in `8.447s` (`8.723` wall time) with no runtime code change.

- mandatory and nested pre-commit jobs: personal `exclude_tags` values `devbase-guard, devbase-staged`,
  `devbase-runtime` and `shfmt` are refused by setup from both main and linked, `hook-check`, `dev:staged` and real
  `git hook run pre-commit`, with hooks and launcher unchanged; project-only `exclude_tags: [project]` is accepted by
  setup in both trees, and real pre-commit still rejects unformatted `bad.sh` through the selected `shfmt` job.
- snapshot copies and original protection: a registered linked tree with a personal `owner-check` job exiting `42`
  fails real pre-commit while its `hook-check` passes; an unregistered copy with copied `.git` pointing at that linked
  worktree, no local personal config and the same linked index (also with `GIT_INDEX_FILE` set) fails both `hook-check`
  and real pre-commit with `Cannot inventory current Git worktree`. Legitimate single/linked staged snapshots and the
  original alternative index checks remain green.
- existing object identity: removing the linked index is tolerated by `hook-check` and setup, while hardlinking the
  linked index to the main `.git/index` (`os.path.samefile` true) is refused by setup and `hook-check` with
  `shares actual index` and zero shared changes; duplicate Git directory alias behavior remains refused.

## Scope and checks

Inventory anchors tool lookup to the initiating worktree, runs declarative Lefthook dumps offline without executing
sibling hooks, Taskfile tasks or job commands, and rejects ambient `LEFTHOOK_CONFIG`. Mandatory dispatchers,
`devbase-runtime` and every nested job name derived from the manifest's selected components and runtime hook templates
cannot be suppressed through personal or shared `exclude_tags`, while project-only exclusions remain allowed.
`hook-check` accepts only a staged snapshot carrying the private marker and index identity written by `_pre_commit`
and verifies real worktrees and effective config without bypassing by path name, copied `.git` or environment
variables. Unknown user hooks and unmanaged foreign files are preserved; preview/setup for compatible trees still
prepare runtime/cache/launcher and are not claimed read-only. Hook continuity during replacement (point 4a), private
worktree installation and arbitrary `core.hooksPath` support remain out of scope.

Standard local sync updated `.devbase/manifest.json`, then reported `No changes`; `mise exec -- openspec validate --all`
passed `41 passed, 0 failed` (the existing unrelated `stacks` archive info remains). Final `mise exec -- task fast`
exited `0` with markdownlint `0 issues`, mdformat, ruff check/format and ty passing. No `pre-push`/`full`, baseline,
advisory verify, commit, archive, consumer or real hook installation changes were performed.

## Advisory verification report: verify-shared-hook-compatibility

Run with the `openspec-verify-change` skill against the `spec-driven` change artifacts (`proposal`, `specs`,
`design`, `tasks`) and the final working tree. This is advisory and does not replace the required gates or archive
approval.

### Summary

| Dimension | Status |
| --- | --- |
| Completeness | 5/5 tasks, 1 added requirement |
| Correctness | 1/1 added requirement covered, 7/7 scenarios covered |
| Coherence | Design decisions followed, no issues |

### Checks

- **Task Completion**: `progress` is `5/5` complete with no remaining tasks; all five task descriptions are present
  and checked.
- **Spec Coverage**: The delta spec adds one requirement, `Shared setup verifies every affected worktree before writing`.
  Implementation is present in `scripts/devbase_hooks.py`: shared compatibility in
  `_shared_compatibility` (`scripts/devbase_hooks.py:651`), hooks-path/origin checks in `_check_tree_paths`
  (`scripts/devbase_hooks.py:459`), lock/apply verification in `_setup` (`scripts/devbase_hooks.py:824`), inventory
  isolation and guards in `_dump`, `_launcher_config` and `_forbidden_exclude_values`
  (`scripts/devbase_hooks.py:284`, `:315`, `:368`), snapshot and object-identity guards in `_snapshot_source`,
  `_write_snapshot_marker` and `_pre_commit` (`scripts/devbase_hooks.py:574`, `:953`, `:981`), and bounded wrapper
  inspection in `_read_wrapper_candidate` and `_check_extra_known_wrappers` (`scripts/devbase_hooks.py:532`, `:553`).
- **Requirement Implementation Mapping**: The requirement maps to `run()` dispatch (`scripts/devbase_hooks.py:1018`),
  pre-lock and under-lock `_siblings`/`_shared_compatibility` checks, read-only launcher verification, extra-wrapper
  diagnostics, refusal before shared writes, preserved unknown hooks, inventory PATH/Lefthook override boundaries,
  private staged snapshot markers and duplicate path/device/inode rejection.
- **Scenario Coverage**: Covered by isolated regressions in `tests/test_runtime_hooks.py`:
  personal group mismatch (`:868`), relative/worktree hooks path (`:900`), extra known wrappers (`:938`),
  compatible single/repeat (`:982`), lock race (`:1051`), PATH and override isolation (`:1096`, `:1142`), mandatory
  and nested `exclude_tags` (`:1165`), single/linked partial-index snapshots (`:1213`, `:754`), managed/foreign hook
  files (`:1238`), duplicate Git dir/index (`:1292`), unregistered snapshot copy (`:1319`) and hardlinked index
  (`:1348`). The final gates ran `514` tests successfully in both `pre-push` and `full`.
- **Design Adherence**: The implementation follows the recorded decisions for worktree inventory, offline declarative
  dumps, read-only preflight, strict under-lock checks, PATH anchoring, ambient `LEFTHOOK_CONFIG` refusal, mandatory
  job protection, private snapshot verification, identity duplicates and bounded managed-hook reads. The ambient
  `LEFTHOOK_EXCLUDE` inventory fix was reviewed and is consistent with the design's staged-dispatch boundary.
- **Code Pattern Consistency**: New checks reuse the existing `ValueError` diagnostic style, standard-library-only
  helpers and isolated disposable-repository test fixtures; no significant pattern deviations found.

### Issues

1. **CRITICAL**: None.
2. **WARNING**: None.
3. **SUGGESTION**: None.

### Final Assessment

All checks passed. Ready for archive.
