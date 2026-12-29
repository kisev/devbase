# Spec Delta

## ADDED Requirements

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

## REMOVED Requirements

### Requirement: Diagnostic entry runs read-only before Task

**Reason**: The optional pre-Task entrypoint duplicates project selection and is being retired.

**Migration**: Check entrypoint files first. Use existing checks in a trusted, prepared checkout.

### Requirement: Safe bounded reads refuse unsafe inputs

**Reason**: The removed reader was the only client of these diagnostic-specific filesystem rules.

**Migration**: No new file reader is introduced. Verify Task inputs and validate the root configuration with prek.

### Requirement: One fail-closed JSON v1 document per handled invocation

**Reason**: The standalone JSON producer is retired along with its request and exit protocol.

**Migration**: Remove direct calls. A reviewed 0.3.0 copy retains the historical interface.

### Requirement: Facts and unknown boundaries are separated

**Reason**: The static readiness report cannot establish actual tool or worktree readiness.

**Migration**: Consult real tool errors and native hook checks. Do not treat unknown information as success.

### Requirement: Real negative controls prove no write, network or execution

**Reason**: The negative controls tested only the removed diagnostic and its JSON consumer.

**Migration**: Retain setup, runtime and measurement integrity tests. Exercise native hooks offline.
