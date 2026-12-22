# Design

## Context

The engine already rejects linked local state files. Shared setup compares two
worktrees before acquiring the setup lock and installing wrappers.

## Goals / Non-Goals

Apply one filesystem rule to both sides. Retain the stock matcher, offline
verification and existing single-worktree behavior.

## Decisions

Require `st_nlink == 1` for every regular input before comparing contents.
Comparing inode pairs would miss aliases elsewhere. Fail with the path instead
of unlinking anything. Keep the existing owner coordination requirement.

## Risks / Trade-offs

Metadata describes the instant of inspection. Stop concurrent changes during setup.
Read-only lint commands can populate ignored caches through links. Document this
boundary and use disposable data rather than copying entire dependency trees.
