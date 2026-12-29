# Spec Delta

## MODIFIED Requirements

### Requirement: Changes are verified against artifacts before archiving

Before readiness or archive, agents SHOULD run advisory openspec-verify-change (opsx verify), fix
CRITICAL issues and record results. Verify MUST NOT replace tests, fast, pre-push, full or OpenSpec
validation, add a gate or authorize commit or archive. DevBase MUST ship copyable guidance in
templates/planning-rules/ and agent docs. The self-hosted local coverage rule in gates applies only
to DevBase on supporting revisions after 0.3.0.

#### Scenario: Advisory verify reports findings before archive

- **WHEN** an agent prepares to archive a change or declare it ready
- **THEN** it runs `openspec-verify-change` (or `opsx verify`), fixes CRITICAL findings, records the result and waits
  for explicit operator confirmation before archiving

#### Scenario: Verify does not replace required gates

- **WHEN** the advisory verify report is clean or has only non-critical notes
- **THEN** tests, `task fast`, `task pre-push`, `task full` and `openspec validate --all` still remain mandatory and
  the advisory review supplies no execution evidence for them

#### Scenario: Verify skill availability is discoverable

- **WHEN** the OpenSpec verify skill is missing in a checkout
- **THEN** the repository guidance explains enabling it via `openspec config profile` and `openspec update`

#### Scenario: Inherited projects receive copyable guidance

- **WHEN** a consuming project adopts DevBase
- **THEN** it copies the advisory verify closeout from the planning-rule fragments and agent/documentation guidance
  into its own `AGENTS.md` and OpenSpec workflow because sync does not manage `AGENTS.md`, docs or
  `openspec/config.yaml`

#### Scenario: Archive still requires operator approval

- **WHEN** verify has been run and its findings are resolved
- **THEN** the change is still not committed or archived without an explicit operator command

#### Scenario: Existing change receives a correction

- **WHEN** a correction is verified during iteration
- **THEN** the author uses relevant focused checks and updates only the current change's verified task boxes
- **AND** final acceptance still requires full evidence on the corrected candidate before closeout
