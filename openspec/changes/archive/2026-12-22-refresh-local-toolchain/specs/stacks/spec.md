# stacks specification delta

## MODIFIED Requirements

### Requirement: TypeScript toolchain pins Node LTS with npm

The `typescript` profile MUST use existing `node = "26.15.1"` with npm as the pinned default runtime and MUST pin
`"npm:typescript" = "7.1.2"`, `"npm:vitest" = "5.1.2"`, `"npm:oxlint" = "1.99.0"` and `"npm:oxfmt" = "0.84.0"` in the
canonical tool table and project toolchain mirror, without pinning Bun.

#### Scenario: TypeScript toolchain pins are canonical and Bun-free

- **WHEN** `core/tools.toml`, `mise.toml` and `[profile_tools]` are inspected for the `typescript` profile
- **THEN** `node = "26.15.1"` and the four npm tool pins match between canonical and project toolchain metadata, the
  profile tool list contains those five tools, and no `bun` pin or Bun profile tool exists
