# Design

## Context

At `050f18096b29ba0fb629de01c06def12da96635b0759f2abad8395070755b6f1`, an isolated
SHA-256 repository with a second index reproduced three failures. The shell check returned
0 before adding untracked dependency scripts and 123 afterwards. Lefthook 2.3.3 with
`doublestar` missed `a/b/c/two words.sh`. Its default matcher checked `vendor/excluded.sh`
despite `overrides.paths.shfmt = ["vendor/**"]`.

Lefthook hid unstaged edits for root scripts in both partial staging directions. This
observation depends on the hook runner. A direct `shfmt -d --filename` probe with indexed
bytes and shfmt 3.15.0 respected four-space EditorConfig indentation. The old engine
recognizes `component-enabled shell.shfmt` and exits 2 for an unknown `check-shfmt` command.

## Goals / Non-Goals

Keep Git responsible for candidate paths and shfmt responsible for language and indentation.
Only script bytes gain an index snapshot guarantee. Config lookup continues in the project
visible to the running process. No new dependency, network access or generic runner.

## Decisions

1. Generate `python3 .devbase/devbase.py check-shfmt` for the tree.
   Use `git ls-files --stage -z` for paths, regular modes and blob IDs. Read existing regular working copies
   for tree mode. Reject unresolved index entries and avoid following symlinks. Pruning
   dependency directory names alone misses other installations and excludes tracked scripts.
2. With `--staged`, intersect with `git diff --cached --name-only -z --diff-filter=ACMRTU`.
   Include unmerged paths to report conflicts. Treat renames as deletion plus addition.
   Keep Git bindings. Feed each selected blob by object ID through `git cat-file blob` to
   `shfmt -d --filename <project-relative-path>` on stdin. Never write files or clear the
   index. This works even when invoked outside Lefthook's temporary stash.
3. Optional arguments after `--` restrict either mode to literal project-relative paths.
   Deduplicate before execution. Exclude `.git`, `.agents` and `.devbase` directory segments.
   Reuse `overrides.exclude` and `overrides.paths.shfmt` as an additive set of anchored
   slash-separated patterns. Match segments case-sensitively with `fnmatchcase`, allowing
   a whole `**` segment to match zero or more directories. Reject absolute and parent
   traversal inputs. Avoid shell expansion and tool-specific interpretation of explicit paths.
4. Generated jobs call staged mode directly. For the remote job use Lefthook's union of
   `*.sh` and `**/*.sh` as a coarse trigger, verifying both matchers with real Lefthook.
   Inspect successful top-level engine help for the exact `check-shfmt` command token.
   When absent, retain the previous `component-enabled` and `shfmt -d {staged_files}` branch.
   Older engines keep their original exclusion behavior. New staged mode checks selection
   internally and fails on invalid configuration. Never use a failed check as a version
   probe or retry it against worktree bytes. No Task invocation or remote refresh in hooks.

## Risks / Trade-offs

- Per-file processes cost time → measure a representative fixture before considering batching.
- Empty results can hide failing Git commands → check subprocess status before handling emptiness.
- Untracked scripts leave tree scope → document `git add` and keep tracked vendors unless excluded.
- A remote can advance independently → exercise the new remote with the frozen legacy engine,
  both matchers and a failing formatter before release. Verify that no fallback double-runs.

## Migration Plan

Update matching includes and run explicit sync. Review newly active
exclusions and record the synced base revision. Roll back by restoring both prior includes and
the corresponding reviewed managed files and manifest. Keep `fast` and `full` unchanged.
