# Design

## Context

The manifest has three top-level lists of ASCII identifiers. The Linux launcher already captures
the effective cache home before moving Task to a temporary directory.

## Goals / Non-Goals

Keep the engine offline, preserve provenance and share only the verified DevBase runtime between
ordinary and isolated invocations. Arbitrary JSON formatting and parallel project writes are out of scope.

## Decisions

- Encode sorted manifest fields with the standard JSON encoder. Count the complete compact list
  line before choosing its layout. Running Oxfmt during sync would require an optional tool in core.
- Use the launcher's existing `DEVBASE_ORIGINAL_CACHE_HOME` for DevBase runtime lookup and publication,
  falling back to ordinary XDG and home defaults. Keep Task and its children on private caches.
  Keep path, ownership, permissions, inventory and digest checks. A fallback download on failure
  would hide missing or corrupt runtime evidence.

## Risks / Trade-offs

- Concurrent ordinary Task 3.55.0 loads can remove another clone's staging directory, including
  when a warm hook overlaps an online load. Serialize shared loads or isolate online checks.
- A changed include requires checksum review. Keep ordinary setup for warming offline hooks.

## Migration Plan

Review the new include and sync explicitly. To roll back, restore the previous reviewed include,
matching ref and manifest, then run ordinary setup.
