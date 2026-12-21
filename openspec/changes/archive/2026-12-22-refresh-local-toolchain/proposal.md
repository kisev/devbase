# Proposal

## Why

Seven existing local pins differ from the shared catalog. A local upgrade leaves bootstrap projects and CI on older
versions and causes drift warnings.

## What Changes

- Align Python, Node LTS, Rust, Tombi, markdownlint-cli2, Oxlint and Oxfmt across the catalog and affected templates.
- Refresh npm locks, CI inputs, guidance and verification evidence alongside the pins.
- Prevent duplicate linting through eight local Claude links to generated OpenSpec skills.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `profiles`: define the refreshed tool baseline.
- `bootstrap`: update Rust and TypeScript defaults.
- `ci`: align the docs workflow runtime.
- `docs-site`: update the site runtime.
- `skill`: describe current defaults.
- `stacks`: update TypeScript tooling.
- `tauri`: align frontend dependencies.

## Impact

New projects receive updated defaults. Existing projects retain their own pins and see drift on check. Global tools,
consumer repositories, minimum Python compatibility, license policy and gate membership are out of scope.
