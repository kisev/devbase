# Proposal

## Why

Lefthook 2.3.3 skips every pre-push job or command when the pushed tree differs from upstream in no files, even
when the entry is unconditional. DevBase already forces a group of simple unconditional `jobs`, but the equivalent
`commands` form still loses protection. The classifier also relies on a narrow projection of the Lefthook dump,
so supported entries with `tags` and personal configuration need explicit, tested boundaries.

## What Changes

- Classify simple unconditional `pre-push` `commands` and `jobs` from the effective `lefthook dump --format json`,
  including merged `lefthook-local.yml`, and force execution only when the whole group consists of supported entries.
- Keep a strict fail-closed allowlist for group and entry keys and reject filters, conditions, file templates and
  unknown options. Support `tags` only as confirmed inert for skip decisions under the wrapper's fixed invocation.
- Preserve the existing single wrapper invocation: one call per push, no repeated group or LFS run, unchanged
  arguments, stdin, multiplicity, ordering, failures and native file filtering for unsupported groups.
- Document the exact supported forms, mixed/filtered boundaries and behavior change for previously skipped commands
  in English and Russian CLI references and changelog. Add real isolated regression tests and a separate synthetic
  local Git push probe recorded in this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-includes`: define which simple unconditional pre-push commands and jobs are forced on every push, and
  preserve native behavior for all other groups.

## Impact

The hook runtime classifier, runtime hook tests, CLI references, changelog, OpenSpec change evidence and the
self-hosted manifest refreshed by standard local sync. Installed Git wrapper bytes, hook installation and default
jobs are unchanged. Out of scope: mixed groups, conditional or file-filtered groups, group-level tag selection,
wrapper migration, consumer repositories, publication, archive and baseline/advisory verification before review.
