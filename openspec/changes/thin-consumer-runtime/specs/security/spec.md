# Spec Delta

## MODIFIED Requirements

### Requirement: Secret scanning uses pinned gitleaks with redaction in full tier

`security.secrets` MUST expose `dev:check-security-secrets` in full only, invoking
`gitleaks dir . --redact --no-banner --exit-code 1` with Gitleaks `8.30.1`.

#### Scenario: Gitleaks task contract and gate mapping

- **WHEN** the component is selected and synced
- **THEN** the runtime resolves its mapped task in full to the exact redacted command

#### Scenario: Secret check stays out of fast, pre-push and hooks

- **WHEN** security is selected
- **THEN** no fast, pre-push or staged security job appears and core retains the sole staged secret scan

#### Scenario: Redaction is mandatory and fixtures contain no secrets

- **WHEN** a fake binary reports findings
- **THEN** the redacted check fails without printing sensitive values or requiring secret material in fixtures or docs

### Requirement: Vulnerability scanning uses pinned Trivy offline in full tier

`security.vulnerabilities` MUST expose `dev:check-security-vulnerabilities` in full only with Trivy `0.77.0`:
`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`.

#### Scenario: Trivy task contract, tiers and gate mapping

- **WHEN** the component is selected and synced
- **THEN** the runtime resolves its mapped task to the exact offline command in full only without a hook

#### Scenario: Missing offline database fails closed

- **WHEN** Trivy lacks the required local database
- **THEN** the check fails with a cache error without downloading anything and a provisioned fixture can pass

#### Scenario: Offline prerequisite and provisioning are documented

- **WHEN** either security reference is read
- **THEN** it covers separate online provisioning, `TRIVY_CACHE_DIR`, offline flags and failure on missing data
- **AND** neither hooks nor unit fixtures fetch a database
