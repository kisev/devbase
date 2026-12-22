# Design

## Context

At `66ad231` the tree dispatcher runs Task and staged jobs run inside Lefthook.
Tombi 1.12.1 resolves the built-in pyproject schema's uv reference through ambient cache.

## Goals / Non-Goals

Keep both existing checks intact. Add a narrow guarantee for explicitly selected working
copies. No general schema resolver, network fallback or validation of index bytes.

## Decisions

Keep the ordinary command first. Pass the staged job's paths to the additional check.
Use a private working directory with relative snapshots and native file and lint filters:
absolute external paths lose relative exclusions. Bind `tool.uv` through a local JSON
Schema reference in `[[schemas]]`. Keep other tables open. Require strict diagnostics
only in this batch. Block directives that could override or suppress validation.

Bind original MIT data, notice and provenance to the synced revision and uv pin.
Avoid a global cache swap, cache layout assumptions, fetching at setup and per-file launches.

## Risks / Trade-offs

The extra read and parse are opt-in. Reject unsafe paths and ambiguous inputs.
Ordinary external references retain their existing cache behavior. Test native exclusions,
schema corruption, partial staging and cache independence before recording timings.
