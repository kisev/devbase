# Design

## Context

On `9953931`, a disposable clone returned 0 for an empty pre-commit and 201 with
`LEFTHOOK_VERBOSE=1`. Both direct dumps exited 0. Only the verbose one prefixed JSON with Git traces.

## Goals / Non-Goals

Keep offline inspection reliable without suppressing real job diagnostics or changing index handling.

## Decisions

Drop only `LEFTHOOK_VERBOSE` from a private environment for `lefthook dump --format json`.
Keep stderr inherited. Require a complete JSON object and report its origin on parse failure.
Reject trace stripping, retries, global environment changes and bypassing preflight.

## Risks / Trade-offs

Other sources of unexpected stdout still block execution. Never include the raw dump in errors.
