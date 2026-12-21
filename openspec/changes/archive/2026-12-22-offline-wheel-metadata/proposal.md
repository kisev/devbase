# Proposal

## Why

A universal uv lock can select versions unavailable on the host. Preparing another machine just to obtain
installed license metadata is expensive even when the lock already pins every wheel by digest.

## What Changes

- Accept complete verified wheel evidence for external versions missing from the owning environment.
- Document separate cache preparation and retain installed target metadata as an alternative.
- Keep the primary environment, offline Trivy reconciliation, policy tiers and gates unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: extend Python metadata sources for missing uv versions under strict lock ownership.

## Impact

Consumers selecting `core.license-policy` can prepare an optional local cache after syncing the pack.
This builds on `multi-project-licenses`. Network access during checks, marker resolution, source builds,
new pins, consumer edits and changes to other ecosystems are out of scope.
