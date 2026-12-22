# Proposal

## Why

Installing dependencies can break a clean shell format check. A consumer using Lefthook's
`doublestar` matcher can also commit a badly formatted nested script without running shfmt.

## What Changes

- **BREAKING**: limit `shell.shfmt` tree discovery to tracked regular `.sh` files. Add new scripts
  to the index to include them. Apply the same exclusions to staged and explicit candidates.
- Check staged script bytes from the active Git index, including partial staging and alternate
  indexes. Respect project EditorConfig settings and keep the hook offline.
- Preserve the legacy check when a floating remote reaches an older synced engine.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `stacks`: define file selection, staged content and compatibility for `shell.shfmt`.

## Impact

The synced engine, shell check declaration, generated and remote hooks, offline tests and
localized documentation change together. Keep the existing component, task, tiers and tool pin.
Consumers retain their editor settings by excluding `core.editorconfig`. ShellCheck, workspace
execution, other formatters, generic config ownership and consumer migrations are out of scope.
