# Design

## Context

Task 3.55.0 removes the user Git checkout cache when its reader finishes. Linux resolves this
directory through `XDG_CACHE_HOME`. `--remote-cache-dir` controls a separate file cache.

## Goals / Non-Goals

Isolate independent top-level invocations before discovery. Leave project writes, nested concurrent
Task processes, offline hooks and tool-specific caches under the caller's control.

## Decisions

- Ship a standalone Python standard-library script. A task in the include starts too late.
- Use a private temporary directory per call, pass both cache locations to Task and reject a
  competing remote cache flag. Forward other arguments directly, preserving Task's prompts and pins.
- Expose the prior effective XDG directory as `DEVBASE_ORIGINAL_CACHE_HOME` for leaf commands.
  Leave explicit tool cache settings alone. Restoring XDG globally during execution would expose
  nested Task processes to the shared Git cache again.
- Keep plain Task for serialized offline work. Never seed private caches with unverified downloads,
  add automatic trust or retry a failed verification against another ref.

## Risks / Trade-offs

- Cold caches → expect fresh downloads and potential prompts. Use a reviewed checksum for automation.
- Child tools inherit temporary XDG state → use explicit cache paths or serialize normal Task.
- Forced termination can leave temporary files → use disposable job storage where cleanup is critical.

## Migration Plan

Copy the reviewed helper into a project and opt in per command. Roll back by resuming serial Task calls.
