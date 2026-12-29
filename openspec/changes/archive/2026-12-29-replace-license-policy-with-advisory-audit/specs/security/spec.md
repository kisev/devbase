# Spec Delta

## MODIFIED Requirements

### Requirement: Security checks preserve license policy and gate integrity

Security components MUST NOT modify `packs/licenses/`, `core.license-policy`, its reporting boundary, no-hook rule or
`pre-push`/`full` placement, MUST NOT scan licenses or add license rules, and MUST NOT replace Trivy `0.77.0` as the
inventory scanner. Selected security checks MUST remain required in `full`; exclusions MUST remove only their own tasks.

#### Scenario: License policy stays authoritative and unchanged

- **WHEN** security components are selected, excluded or fail and the license pack is inspected
- **THEN** `packs/licenses/` and `core.license-policy` are unchanged, no security command uses `--scanners license` or
  invokes the license pack, and `core.license-policy` remains mapped in `pre-push`/`full` with no hook when selected

#### Scenario: Missing security gate mapping is rejected

- **WHEN** a selected security check is omitted from `[profile_checks]` or its mapped task is removed from `full`
- **THEN** gate validation fails non-zero and names the missing `security.*` check or `full` tier requirement

#### Scenario: Excluding a security component removes only its own requirement

- **WHEN** a project excludes `security.secrets` or `security.vulnerabilities` with `exclude_components`
- **THEN** only that component's generated task and gate requirement are omitted, while the other security component
  and selected core checks stay required, including scheduling the advisory report
- **AND** on supporting revisions after 0.3.0 a license warning does not mask a failed security command
