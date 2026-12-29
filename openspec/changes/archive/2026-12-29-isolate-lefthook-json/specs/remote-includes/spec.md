# Hook inspection

## ADDED Requirements

### Requirement: Verbose hook inspection

After sync, DevBase MUST isolate `LEFTHOOK_VERBOSE` only for machine-readable configuration
inspection. It MUST preserve job diagnostics, staged checks and failure propagation.

#### Scenario: Verbose and ordinary hooks

- **WHEN** running the installed hook with verbosity enabled or absent on empty and valid indexes
- **THEN** inspection succeeds and project jobs inherit the requested verbosity

#### Scenario: Invalid staged input

- **WHEN** a staged file fails a shared check with verbosity enabled
- **THEN** Git rejects the hook and the check diagnostic remains visible

#### Scenario: Invalid configuration output

- **WHEN** dump fails or returns malformed or non-object JSON
- **THEN** inspection fails before jobs, identifies Lefthook and never echoes the raw dump
