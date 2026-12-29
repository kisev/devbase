# Design

## Context

At `187fe260ad71a16827f4c5aa905458c900fd63e00884bc6903e7114c73157abc`, a disposable pair of
identical npm v3 locks produced one external finding and one local workspace finding, both without a lock.
Cached metadata for defusedxml 0.7.1, python-dateutil 2.9.0.post0 and jsonpointer 3.2.1 yielded
`PSFL`, `UNKNOWN` and `UNKNOWN`. Their license texts contain more precise grants.

## Goals / Non-Goals

**Goals:** preserve owner paths and prove package-wide grants offline using the Python standard library.

**Non-Goals:** accepting registry lookups, introducing exceptions or weakening gates.

## Decisions

- The [Blue Oak Model License 1.0.0](https://blueoakcouncil.org/license/1.0.0.md) permits modification
  and distribution with a notice. Allow its exact SPDX identifier centrally. Other versions need review.
- Extend existing lock discovery and per-target reconciliation. Compare external identities independently
  for each lock, including nested installations and aliases. Use Trivy for license decisions. A workspace
  needs an in-lock link to a local member. A global identity set would obscure missing targets.
- Resolve only compatible legacy headers using reviewed full-text patterns independent of package names.
  Require non-endorsement for three-clause BSD and explicit universal scope for mixed grants. Preserve
  the original source and distinguish the partial Apache grant. Classifiers alone cannot prove a choice.
- Bind installed bytes to the distribution's RECORD. Read bounded wheel entries without extraction
  after verifying the lock digest. Reject ambiguous paths, conflicting evidence and truncated notices.
- Preserve active deltas. Integrate `fix-license-inventory-evidence`, then `thin-consumer-runtime`,
  then these additive license requirements. Refresh runtime provenance only after pack edits settle.

## Risks / Trade-offs

Unrecognized variants remain unresolved pending review. RECORD checks establish consistency within an
installation, not publisher authenticity. Existing wheel completeness and primary environment rules apply.
