# Design

## Context

The standalone pack discovers locks before invoking the offline adapters. Each adapter already owns identity
reconciliation. Discovery alone cannot distinguish deletion from a project that never had an independent lock.

## Goals / Non-Goals

Require known owners and nonempty aggregate evidence. Keep the existing policy, JSON schema, toolchain and tiers.
Avoid a second inventory parser or any dependency on a consumer's repository layout.

## Decisions

- Apply after `fix-license-inventory-evidence`, `thin-consumer-runtime` and `reconcile-npm-and-python-evidence`.
  This delta updates the empty-inventory rule and preserves all per-lock requirements.
- Parse the optional table in the pack. Reject empty, duplicate or noncanonical paths and unknown inventory keys.
  Compare paths with discovered locks before the no-manifest shortcut. This avoids opening arbitrary configured paths.
- Use a subset check. A list used as a filter could skip newly added dependencies. Preserve valid local-only
  workspaces alongside other packages by requiring nonempty findings across the project.
- Reject competing uv source kinds before classifying packages. Keep metadata and wheel verification offline
  and scoped to each owner. Reuse normal CLI failures for missing evidence and policy decisions.

## Risks / Trade-offs

Moving a required workspace requires updating its entry. Removing the declaration restores default discovery,
so consumers must protect the declaration in their own configuration reviews. Discovering paths from files
alone or fetching missing locks would hide accidental deletions.
