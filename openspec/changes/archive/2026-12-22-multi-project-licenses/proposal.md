# Proposal

## Why

The pack drops Trivy's lock path and checks every Python dependency against the root environment. The Vibe pilot
found 182 missing dependencies and incompatible `httpx` versions across three independent locks.

## What Changes

- Discover nested `uv.lock` files even without a root manifest. Keep each lock's dependencies and findings separate.
- Check every locked version offline against its owner's installed metadata, including alternate platform versions.
- Report the affected path and remediation for incomplete or ambiguous evidence.
- Resolve each Cargo lock with its own workspace metadata and preserve pnpm lock paths through evaluation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `licenses`: scope reconciliation and diagnostics to the owning uv, Cargo or pnpm lock.

## Impact

Consumers syncing the updated pack must provision each independent environment and retain metadata for other targets.
The CLI gains provenance on uv, Cargo and pnpm findings. Policy tiers, overrides, gates, other adapters, tool pins and
consumer repository changes are out of scope.
