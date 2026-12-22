# Proposal

## Why

Trivy omits the package manager and lacks terms for some optional platform packages.

## What Changes

Support offline tarballs pinned by the owning pnpm lock for missing license terms.
Keep Trivy reconciliation mandatory and preserve all current policy decisions on known terms.

## Capabilities

### Modified Capabilities

- `licenses`: verify pnpm archives for both lock documents.

## Impact

Consumers can stage evidence separately for each owner. No registry access, installation,
new scanner or policy exception is in scope.
