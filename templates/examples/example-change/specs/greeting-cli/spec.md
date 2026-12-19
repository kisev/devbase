# Greeting CLI Specification (delta)

## Purpose

Defines deterministic greeting output for named locales and the small command-line entrypoint used by the planning
rules example.

## ADDED Requirements

### Requirement: Greeting formatting is deterministic

The system MUST format a greeting for a non-empty name and a supported locale, defaulting to English, and MUST reject
an empty name with a validation error.

#### Scenario: Default English greeting

- **WHEN** the caller requests a greeting for `Ada` without a locale
- **THEN** the system returns the English greeting for `Ada`

#### Scenario: Explicit supported locale

- **WHEN** the caller requests a greeting for `Ada` with locale `es`
- **THEN** the system returns the Spanish greeting for `Ada`

#### Scenario: Empty name is rejected

- **WHEN** the caller requests a greeting for an empty name
- **THEN** the system raises a validation error and the CLI exits non-zero

### Requirement: Supported locales are inspectable

The system MUST expose the list of supported locales and MUST reject an unknown locale.

#### Scenario: List supported locales

- **WHEN** a caller asks which locales are supported
- **THEN** the system returns an immutable sequence containing English and Spanish

#### Scenario: Unknown locale is rejected

- **WHEN** the caller requests a greeting with an unknown locale
- **THEN** the system raises a validation error and does not emit a greeting

### Requirement: CLI exposes greeting behavior

The CLI MUST accept a name and optional locale argument and print the same greeting as the library contract.

#### Scenario: CLI prints greeting

- **WHEN** the CLI runs with name `Ada` and locale `en`
- **THEN** it prints the English greeting for `Ada` and exits zero
