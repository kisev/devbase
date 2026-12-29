# Proposal

## Why

The local DevBase runtime cache can be damaged or interrupted during restore: recovery currently
moves the damaged entry away before publishing its replacement, so a failed second rename can leave
no runtime at the expected key. Restore can also remove unrecognized content and then report
success, despite losing data that the cache does not own.

## What Changes

- Serialize cooperating publishers for one runtime cache key.
- Reuse a runtime only after complete validation; recover known-only damaged records through a
  verified replacement without a missing-key interval.
- Refuse recovery when unknown files, links, or unsafe cache paths are present, preserving them in
  place.
- Verify setup refusal and owner-directed retry for a symlink inside a known runtime path, while
  retaining the separate unknown-link refusal case.
- Validate the cached runtime immediately before use and never execute damaged bytes.
- Cover concurrency, interruption, retries, valid reuse, unknown-content preservation, links, and
  guarded launch with isolated regression tests.

Out of scope: automatic cache cleanup, quarantine, sync transactions, documentation/changelog
updates, changes to hooks, and protection from non-cooperating processes or filesystems that do not
provide the required local atomic filesystem operations.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sync`: define safe publication and recovery behavior for the local immutable DevBase runtime
  cache.

## Impact

Changes are limited to `scripts/devbase.py`, runtime and integration regressions in
`tests/test_isolated_runtime.py` and `tests/test_runtime.py`, and this OpenSpec change. Runtime
cache paths remain content-addressed and existing valid records remain reusable without mutation. No
dependencies or public CLI options are added. Consumers may now receive a clear refusal rather than
automatic destructive repair when a runtime record contains unrecognized content.
