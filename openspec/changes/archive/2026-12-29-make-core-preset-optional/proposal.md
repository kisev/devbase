# Proposal

## Why

DevBase 0.3.0 adds the core preset even to an explicit Ruff selection. The charter promises independent
practices without unrelated license, editor or CI defaults.

## What Changes

- Allow an explicit preset list, including an empty one, alongside component additions and exclusions.
  Preserve the historical profile form and its implicit core behavior.
- Resolve technical prerequisites separately from optional practices. Show a minimal Ruff installation and a
  preset plus customization.
- Use one root Taskfile selection for delivery, checks, prek jobs and updates.
- Support Ruff with or without the optional core.gates component. Keep existing project checks.
- Out of scope are changing existing projects, automatic migration, dropping the full gate of a project, new
  preset registries and changing the license pack.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `profiles`: Explicit opt-in to a selection with no implicit core preset.
- `skill`: Describe both forms and the compatibility boundary.

## Impact

Changes Taskfile inputs, selection, fixtures and both documentation languages. Existing
consumers and bootstrap templates keep their current selection unless explicitly converted. No global
installation.
