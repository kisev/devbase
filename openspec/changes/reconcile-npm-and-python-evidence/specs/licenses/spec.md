# Spec Delta

## ADDED Requirements

### Requirement: Blue Oak permission is version-specific

The synced policy MUST allow exactly `BlueOak-1.0.0` in this family and document the obligation to include
the license text or a link when distributing copies or portions. All denial rules MUST remain in force.

#### Scenario: An unknown version or a denied conjunct

- **WHEN** a dependency declares `BlueOak-1.0.1` or `BlueOak-1.0.0 AND MPL-2.0`
- **THEN** the former remains unknown and the latter is denied

### Requirement: npm inventory belongs to each package-lock

The synced pack MUST reconcile root and nested `package-lock.json` external names and exact versions with
their own offline Trivy targets, including development and optional records. It MUST retain lock paths
in text and JSON, keep exception identities stable and fail closed on incomplete or ambiguous evidence.

#### Scenario: Identical graphs

- **WHEN** two locks contain the same dependency version
- **THEN** each yields its own finding and omission of either target fails with its path

#### Scenario: Linked workspace

- **WHEN** an unlicensed local workspace link coexists with external development and platform packages
- **THEN** the proven local member is excluded, external missing licenses stay unknown and denials still block

#### Scenario: Ambiguous ownership

- **WHEN** a link cannot be resolved safely or a local identity could hide an external package
- **THEN** the check fails with lock context

### Requirement: Python fallback grants require complete evidence

The synced pack MUST preserve explicit expressions and denials. It MAY resolve ambiguous legacy headers
using compatible metadata and complete grant text verified in the same distribution. Installed METADATA
and license files MUST match unique RECORD paths, SHA-256 and sizes. Cached evidence MUST stay within the
verified wheel and its unique metadata directory. Findings MUST identify the evidence source.

#### Scenario: Precise grants

- **WHEN** installed or locked wheel evidence proves PSF version 2 or a three-condition BSD grant
- **THEN** the result is PSF-2.0 or BSD-3-Clause, including BSD covering all code alongside partial Apache terms

#### Scenario: Unproven alternatives

- **WHEN** only unspecified BSD, a dual label, multiple classifiers, altered evidence or conflicting notices exist
- **THEN** no permissive grant or alternative is inferred and the default check fails

#### Scenario: Denial takes precedence

- **WHEN** a denied explicit expression accompanies a recognized permissive text
- **THEN** the default policy still denies the dependency
