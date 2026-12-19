# Vertical, independently mergeable slices

Tasks MUST be vertical, independently mergeable slices of behavior, not horizontal layers such as "all models", "all
tests" or "all docs".

## Rules

- Each task delivers a coherent behavior slice together with the tests and supporting docs/config it needs to merge on
  its own.
- A task SHOULD leave the repository working and its stated verification passing when it lands.
- Avoid splitting implementation and its tests across separate tasks unless a preceding contract task intentionally
  enables parallel consumers.
- Prefer several small slices over one large task. Sequence slices that build on each other through declared
  dependencies rather than hiding ordering in prose.
- Mark the task complete only after its acceptance tests and verification commands pass.
- Shared surfaces are isolated into one owning task or a preceding contract task; dependent tasks reference it instead
  of editing it themselves.
