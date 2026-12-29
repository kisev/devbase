# Spec Delta

## ADDED Requirements

### Requirement: DevBase runs native pytest tests through the public test task

DevBase MUST run its full pytest suite with pytest-xdist by default via `task test`.
The same task MUST run once per invocation of each longer tier and stay out of fast
and commit hooks. Serial execution MUST remain available for diagnosis. Required
test failures MUST propagate to the caller.

#### Scenario: Equivalent serial and parallel coverage

- **WHEN** a prepared checkout runs the suite serially and with multiple workers offline
- **THEN** both runs execute the same cases exactly once and report the same outcomes
- **AND** concurrent tests cannot share mutable Git state, caches, ports or project files
- **AND** all DevBase test modules use native pytest tests without unittest discovery,
  TestCase inheritance or a custom runner

#### Scenario: A broken check fails the gate

- **WHEN** a test fails on one worker, collection fails, no tests are collected,
  or a required runner or plugin is missing
- **THEN** the test task and any tier invoking it fail with a visible cause
- **AND** a missing plugin cannot silently switch the suite to serial execution

#### Scenario: Integration coverage survives optimization

- **WHEN** repeated cases are consolidated
- **THEN** every distinct behavior and failure remains covered, including real Task
  ordering and failure, Git hooks, both supported Git object formats, offline
  restoration, source verification, and separation of advisory and blocking checks

### Requirement: Full gate timing includes all required work

DevBase MUST evaluate the local 60-second target against elapsed wall time of
the entire public `task full` on the reference machine with prepared dependencies.
This target MUST NOT impose a CI timeout or excuse a missing check.

#### Scenario: Compare a complete run

- **WHEN** the final candidate is verified
- **THEN** report the revision, environment, worker count, test and whole-gate durations,
  outcomes and skips alongside the 317.85-second baseline on the 24-logical-CPU host
- **AND** if the target is missed, report the gap and slowest remaining work explicitly
- **AND** failed, incomplete or reduced runs cannot establish a successful timing result
