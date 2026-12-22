# Spec Delta

## ADDED Requirements

### Requirement: Unicode approval is specific to the reviewed grant

The synced pack MUST allow exactly `Unicode-3.0` among Unicode identifiers by default, preserve project
denials and conjunctions, and document the notice and prior written authorization conditions in both locales.

#### Scenario: An allowed alternative still requires the Unicode grant

- **WHEN** a package declares `(MIT OR Apache-2.0) AND Unicode-3.0`
- **THEN** it passes by default and fails when the project denies `Unicode-3.0`

#### Scenario: No family-wide grant

- **WHEN** the default policy sees `Unicode-3.1` or `Unicode-3.0 AND MPL-2.0`
- **THEN** the former remains unknown and the latter is denied

### Requirement: Reviewed historical Cargo license spellings

Only the Cargo adapter at the synced revision MUST normalize whole `MIT/Apache-2.0`, `Apache-2.0/MIT`,
`Unlicense/MIT` and `BSD-3-Clause/MIT` pairs to SPDX alternatives, allowing spaces or tabs around `/`.
Other slash forms and other ecosystems MUST retain their previous semantics.

#### Scenario: Context and boundaries matter

- **WHEN** Cargo reports `Apache-2.0 / MIT`, `MIT/Unlicense` or `BSD-3-Clause/MIT AND MIT`
- **THEN** only the first becomes an alternative and the remaining two stay unknown

#### Scenario: Other ecosystems

- **WHEN** npm or Python reports `Unlicense/MIT`
- **THEN** the metadata stays unknown
