# Design

## Context

Tombi 1.12.1 rejects `[format].exclude` and `[lint].exclude`. Its `[[overrides]]` entries accept
`files.include` with `format.enabled` or `lint.enabled` for directories and explicit filenames.

## Goals / Non-Goals

Use the existing project-owned configuration for separate exclusions. Keep both tasks and jobs mandatory
for selected projects. Leave the engine, config schema, other tools and partial staging behavior unchanged.

## Decisions

- Keep native file arguments. A separate walker would duplicate Tombi discovery and stdin can bypass native
  exclusions. No network lookup or extra dependency is required.
- Use the existing shfmt glob pair with a TOML suffix in both hook sources. Keep remote component selection
  unchanged so previously synced engines work.

## Risks / Trade-offs

The hooks select staged paths and Tombi reads their working copies. Partially staged changes may differ.
Projects must own the root config to customize overrides. Shared managed exclusions still apply to both checks.
