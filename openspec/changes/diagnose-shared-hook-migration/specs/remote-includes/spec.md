# Setup diagnostics

## ADDED Requirements

### Requirement: Actionable shared setup refusals

After sync, setup MUST identify the conflicting path, preserve unknown wrappers even with approval,
and recommend owner review or an independent clone without printing hook contents.

#### Scenario: Unknown wrapper

- **WHEN** a configured executable differs from both reviewed variants during preview or approval
- **THEN** setup explains that approval cannot replace it and preserves all wrappers

#### Scenario: Incompatible linked trees

- **WHEN** a shared input is missing, different or linked on either side or an old remote checkout exists
- **THEN** setup refuses migration and identifies the incompatible input or checkout
