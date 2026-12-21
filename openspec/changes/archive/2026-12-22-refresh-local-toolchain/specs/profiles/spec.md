# profiles specification delta

## ADDED Requirements

### Requirement: Shared tool versions match the local baseline

The catalog and applicable bootstrap pins MUST match Python `3.15.3`, Node `26.15.1`, Rust `1.100.1`, Tombi `1.12.1`,
markdownlint-cli2 `0.25.0`, Oxlint `1.99.0` and Oxfmt `0.84.0` in the project toolchain.

#### Scenario: Check after explicit sync

- **WHEN** DevBase syncs twice against the same base revision with these pins
- **THEN** the second sync reports no changes and check reports no tool drift for those pins
