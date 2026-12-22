# Proposal

## Why

Projects need lint coverage for vendored TOML without imposing their formatter. Tombi supports this natively,
but the staged `*.toml` glob misses nested paths with Lefthook's `doublestar` matcher.

## What Changes

- Document native `[[overrides]]` in project-owned `tombi.toml` and prove both offline checks with real tools.
- Include root and nested TOML in both synced and floating jobs with both matchers.
- Keep both tasks required. No engine, ownership, staging model, template rules, tool pins or consumer changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `stacks`: align Tombi staged paths with native per-check rules.

## Impact

Lefthook jobs, integration tests and localized guidance change. Projects using `doublestar` gain nested checks.
