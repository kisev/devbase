# Spec Delta

## ADDED Requirements

### Requirement: Reserved UNKNOWN marker is rejected in allow configuration

The pack MUST reject the reserved `UNKNOWN` license marker, exactly after trimming whitespace, in
`[license.policy] allow` and in the `allow` array of a supplied policy table. Rejection MUST fail closed with the
invalid field named before any inventory scan in legacy and `mit-v1`/preview modes.

#### Scenario: Project allow contains the reserved marker

- **WHEN** `.devbase/config.toml` has `allow = ["UNKNOWN"]` or a whitespace-padded variant such as `" UNKNOWN "`
- **THEN** the CLI exits non-zero naming `license.policy.allow` before scanning inventory, in text and JSON output
  and in both legacy and `mit-v1`/preview modes, without reporting a clean policy result

#### Scenario: Custom policy table allow contains the reserved marker

- **WHEN** a `--policy` table with `schema_version = 1` has `UNKNOWN` or a whitespace-padded variant in `allow`
- **THEN** the CLI exits non-zero naming the `allow` field before scanning inventory while valid additional
  identifiers in the same table remain accepted without changing the schema

#### Scenario: Explicit exceptions and precedence remain intact

- **WHEN** missing, malformed or unlisted metadata is evaluated with no allow marker and a matching per-package
  exception containing `UNKNOWN` and a non-empty reason, or with project deny containing the same token
- **THEN** the result remains `UNKNOWN` without an exception, `EXCEPTION` with the reason for a matching
  exception, and `DENIED` when project deny applies; reviewed additional IDs and AND/OR/WITH decisions and
  legacy JSON v1 output remain unchanged
