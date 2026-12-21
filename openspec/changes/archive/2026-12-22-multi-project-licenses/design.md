# Design

## Context

Trivy 0.77.0 emits a relative `Target` such as `app/uv.lock` with `Type: uv`. An offline fixture confirmed that
multiple versions can appear in one result. The CLI currently checks only root manifests before running Trivy,
discards the target, applies global local identities and deduplicates by package alone.

## Goals / Non-Goals

Keep the standard-library pack, Trivy invocation and policy evaluator. Support nested uv locks and platform forks.
Also address the same ownership loss for Cargo and pnpm. Do not implement a marker resolver or add a scanner.

## Decisions

- Discover locks before the no-manifest shortcut. Read `[[package]]` locally to cover versions missing from scanner
  results. Reconcile Trivy uv targets against discovered paths. Reject inconsistent ownership.
- Use the lock directory as the boundary. Workspace members share one lock. Scope local identities to the lock,
  retaining external dependencies even when another project uses the same name locally.
- Read the owner's `.venv` and optional `.venv/<target>` environment trees with the same dist-info adapter.
  Keep the primary environment mandatory for external dependencies. Merge identical evidence across environments
  and reject conflicting matches. Preserve installed extras and evaluate each owner's findings independently.
- Carry the relative lock path through deduplication and output. Keep `pypi:name@version` for policy matching.
- Trivy emits `app/Cargo.lock` and `app/pnpm-lock.yaml` in the same field. Group by discovered lock before
  supplementation. Run offline Cargo metadata at each lock root and retain strict registry fallback. Keep pnpm
  licenses from Trivy and fail on missing inventory for a nonempty lock even if sibling locks produced results.

## Risks / Trade-offs

Consumers must stage additional installed metadata when a single environment cannot represent all versions.
Document the directory convention and refresh instructions. Host-only filtering, network lookup, global environment
pooling and scanner exclusions would hide missing or denied dependencies. Reject these shortcuts.
