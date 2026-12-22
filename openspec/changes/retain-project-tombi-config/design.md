# Design

## Context

`overrides.paths` feeds template placeholders. Excluding the component drops the checks and excluding a required
tool is invalid. Sync normally removes destinations absent from the new plan.

## Goals / Non-Goals

Keep both checks with a project-owned root `tombi.toml`. Leave tool discovery, scopes, templates and hooks intact.
No arbitrary destination exclusions, new network access or changes to consumers.

## Decisions

- Accept only the exact root name for selected `docs.tombi`. Require a regular non-symlink file in sync and both
  check paths. Arbitrary exclusions could release required runtime files.
- Omit empty overrides during normalization and serialization to preserve existing floating fingerprints.
  Record ownership through configuration and the managed file set. Leave project bytes outside fingerprints.
- Omit the template from desired outputs and protect the path during obsolete file removal. The reviewed sync
  changes the manifest. Pinned sync requires a clean state. Keep gate validation and check generation independent.

## Risks / Trade-offs

Tombi validates project rules. Projects must carry their own exclusions, including any needed for managed files.
Older engines may ignore the new key. Use a supporting revision before handoff and review conflicts on rollback.
