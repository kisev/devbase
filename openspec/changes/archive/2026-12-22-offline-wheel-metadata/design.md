# Design

## Context

`multi-project-licenses` scopes installed metadata to the lock owner. Preserve this mandatory primary
environment and the existing target layout. A missing version can also use that owner's cached archives.

## Goals / Non-Goals

Cover alternate versions offline with the standard library. Avoid uv internals, automatic downloads,
platform selection, source builds and changes to CLI flags or license exceptions.

## Decisions

- Keep the wheel records alongside the locked identities. Consult them only after Trivy reconciliation
  and installed metadata checks. Missing license fields in installed packages remain policy findings.
- Use digest filenames below the owner's `.venv/devbase-wheels`. Reject links, verify the full file
  against the lock on the same handle used for ZIP reads and require one root dist-info metadata entry.
  Bound metadata at 1 MiB and reuse the installed header checks and license parser.
- Require every listed wheel to agree. A license expression describes one distribution archive, so a
  first match or a release-level API lookup could hide a denial. Detached metadata has no digest in the
  wheel lock entry. Direct network access would also violate the offline contract.

## Risks / Trade-offs

Large wheel sets cost bandwidth and storage. Consumers can continue staging installed target metadata
for those packages, source-only packages and locks lacking SHA-256. A digest authenticates bytes against
the reviewed lock only. Cache preparation stays separate and consumers must review download origins.

## Migration Plan

Sync the pack after integration. Populate the cache per owner as needed. To roll back, stage target
environments and remove the optional cache. No changes to lockfiles or policy configuration are required.
