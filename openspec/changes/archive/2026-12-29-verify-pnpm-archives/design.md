# Design

## Context

The existing v9 reader checks project identities and separates manager records. Some terms
remain unknown after a frozen install on the current platform.

## Goals / Non-Goals

Fill only absent terms. Never query registries, extract packages or infer a license choice.

## Decisions

Retain canonical SHA-512 integrity by document and package key. Use owner-relative
`node_modules/.devbase-archives/<sha512-hex>.tgz` after Trivy reconciliation. Hash bounded
compressed bytes before parsing the same verified data. Limit expanded data, entries and manifest
size. Like npm's single-directory stripping, require one safe top-level directory across all entries.
The directory may be `package`, `chai` or `unist v2.0`. Only its direct regular `package.json`
can supply the matching identity and unique JSON keys. Reject duplicate paths and multiple roots.
Nested manifests in bundled dependencies never supply the enclosing package's terms.
Allow one legacy license type. Preserve scope, evidence and normal SPDX evaluation.

## Risks / Trade-offs

Strict generated-lock syntax and resource limits may reject unusual packages. Absent archives
leave terms unknown. Invalid evidence fails inventory. Installers may remove the cache, so stage
archives after installing each owner. Registry metadata and cross-owner lookups cannot prove identity.
