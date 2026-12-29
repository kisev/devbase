# Design

## Context

The runtime checks native launcher bytes and merged jobs. Only installation checks the single
pre-commit file. Git resolves hooks and Lefthook remotes in the common Git directory.

## Goals / Non-Goals

Use the existing pinned tools and standard library. Leave project filters, Task definitions,
personal jobs and unconfigured paths under their owners' control.

## Decisions

- Derive the inventory from the effective native dump after validating the launcher. Share the
  same expected bytes between setup and read-only verification. Parsing root YAML alone would
  miss merged jobs. Direct Lefthook installation could overwrite the preflight.
- Keep pre-commit's offline runtime and tagged staged run. For additional hooks separate the
  offline check (with closed input) from native dispatch with quoted arguments and untouched
  stdin. Guard recursive dispatch. Isolate Task repository bindings before include loading
  without clearing the staged index for shared checks. Never fetch to recover a missing input.
- Recognize previous launchers by exact reviewed bytes per hook. Check all paths before
  publication, retain recoverable originals on migration and publish without clobbering.
  Coordinate changes across linked worktrees and compare adoption inputs before replacing
  shared files. Never execute another worktree's project to infer compatibility.

## Risks / Trade-offs

- Legacy checkouts or divergent sibling inputs → refuse with paths and independent clone guidance.
- Concurrent edits → serialize setup, verify before publication and preserve unexpected files.
- Git cannot invoke a deleted hook → verify independently after setup and on recovery.

## Migration Plan

Review sync and native include checksums. Inspect the proposed transition, coordinate all
worktree owners, approve stock migration explicitly and check every worktree offline.
For rollback restore reviewed originals and matching project inputs together. Leave unknown
hooks and older conflicting remote checkouts for their owners to resolve.
