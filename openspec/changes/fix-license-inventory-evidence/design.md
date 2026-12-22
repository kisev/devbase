# Design

## Context

The standalone pack trusts a nonempty pnpm scan, discards Trivy file paths and infers licenses from substrings.
Trivy 0.77.0 omits pnpm's separate tool document. The uv fallback currently inspects wheel availability only
when a cache exists. See [proposal](proposal.md).

## Goals / Non-Goals

Keep the standard-library pack offline and preserve policy identities. Do not solve marker satisfiability,
interpret arbitrary YAML, download missing metadata or change canonical license tiers.

## Decisions

- Request development inventory explicitly. Read generated pnpm package keys independently, handling scoped
  names and peer suffixes. Compare project identities per lock and account for tool entries separately,
  retaining UNKNOWN when Trivy provides no evidence. A count cannot detect substitutions. Reject unsupported
  structures rather than guessing. No registry lookups or additional YAML dependency.
- Collect all applicable incoming uv edges and resolution markers before reporting missing metadata.
  Distinguish an empty wheel list from absent local files without excluding any target based on host markers.
- Prefer explicit grants and narrow whole-license signatures. Retain classifier and notice provenance,
  including explicit bundled license labels. Block unresolved mixtures instead of choosing a permissive
  classifier or treating a compatibility clause as a declaration. Apply legacy aliases at the Cargo boundary
  to avoid expanding the shared expression grammar.
- Inspect Trivy file paths before deduplication. Restrict proof to the known test layout under an owned
  site-packages directory. Require unambiguous setuptools metadata, a unique matching RECORD row and
  verified bytes. Retain installed extras and unverified findings. Directory or name exclusions hide packages.

## Risks / Trade-offs

- New pnpm syntax could invalidate reconciliation → fail visibly and extend fixtures before accepting it.
- More UNKNOWN results require manual review → show document scope and metadata provenance.
- Local RECORD establishes ownership only within the installed environment → never treat it as upstream
  authentication or permission to exempt a separate installation.

## Migration Plan

Use reviewed sync and verify managed drift. Consumers prepare each lock separately and review new diagnostics.
Rollback uses explicit sync to the previous reviewed base revision with the corresponding include refs.
