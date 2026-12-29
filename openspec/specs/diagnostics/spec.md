# diagnostics Specification

## Purpose

Diagnose a cold or broken DevBase setup before loading Task or the runtime. Report verified facts and unknowns
in a single JSON document without writing files, executing project tools or using the network.

## Requirements

### Requirement: Troubleshooting through existing entrypoints

After retirement of the standalone diagnostic from the 0.3.0 baseline, DevBase MUST retain
actionable setup and check errors and surface native prek failures. The supported instructions MUST distinguish
manual checks before loading a project from operating on a trusted, prepared checkout.
They MUST NOT require a separate doctor, JSON protocol or installation step.

#### Scenario: Task cannot load the project

- **WHEN** a Taskfile is missing or malformed
- **THEN** troubleshooting guidance covers inspecting entrypoint files and tool availability
  without requiring a successful Task invocation or running project code first

#### Scenario: Existing offline checks

- **WHEN** a trusted project with the supporting synced revision runs its existing checks
- **THEN** dev:check and measurement retain their outputs and native hook errors are visible
- **AND** no path requires the retired pre-Task script or its protocol
