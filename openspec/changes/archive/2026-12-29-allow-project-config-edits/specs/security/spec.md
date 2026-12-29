# Spec Delta

## MODIFIED Requirements

### Requirement: Vulnerability scanning uses pinned Trivy offline in full tier

`security.vulnerabilities` MUST expose `dev:check-security-vulnerabilities` directly and, for tier adopters,
in full only with Trivy `0.77.0`:
`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`.

#### Scenario: Trivy task contract, tiers and gate mapping

- **WHEN** the component is selected and synced in a tiered project
- **THEN** the runtime resolves its mapped task to the exact offline command in full only without a hook

#### Scenario: Missing offline database fails closed

- **WHEN** Trivy lacks the required local database
- **THEN** the check fails with a cache error without downloading anything and a provisioned fixture can pass

#### Scenario: Offline prerequisite and provisioning are documented

- **WHEN** either security reference is read
- **THEN** it covers separate online provisioning, `TRIVY_CACHE_DIR`, offline flags and failure on missing data
- **AND** neither hooks nor unit fixtures fetch a database

### Requirement: Secret scanning uses pinned gitleaks with redaction in full tier

`security.secrets` MUST expose `dev:check-security-secrets` directly and, for tier adopters,
in full only, invoking
`gitleaks dir . --redact --no-banner --exit-code 1` with Gitleaks `8.30.1`.

#### Scenario: Gitleaks task contract and gate mapping

- **WHEN** the component is selected and synced in a tiered project
- **THEN** the runtime resolves its mapped task in full to the exact redacted command

#### Scenario: Secret check stays out of fast, pre-push and hooks

- **WHEN** security is selected
- **THEN** no fast, pre-push or staged security job appears and no additional secret scan is installed

#### Scenario: Redaction is mandatory and fixtures contain no secrets

- **WHEN** a fake binary reports findings
- **THEN** the redacted check fails without printing sensitive values or requiring secret material in fixtures or docs

### Requirement: Optional security profile provides selected-component checks

The profile catalog MUST add an optional `security` profile over check-only components `security.secrets` and
`security.vulnerabilities` in the centralized catalog. The profile MUST NOT be selected by a `core`-only project, and
the `security` preset MUST equal selecting both components explicitly.

#### Scenario: Core-only selection has no security components

- **WHEN** a project selects only core in `DEVBASE_PROFILES` and runs sync or check
- **THEN** the selected components, generated tasks and gate requirements contain neither `security.secrets` nor
  `security.vulnerabilities`, and existing core checks, hooks and gates are unchanged

#### Scenario: Security preset equals its components

- **WHEN** a project selects core and security in `DEVBASE_PROFILES` and another selects `core` with components
  `security.secrets` and `security.vulnerabilities`
- **THEN** both produce the same generated security tasks, Taskfile checks and effective component
  selection, with no security artifacts or hook snippets materialized

#### Scenario: Security components stay selectable and centralized

- **WHEN** a project adds or excludes an individual security component, or the catalog is inspected
- **THEN** only the effective selection renders its check task and gate requirement, while profile/component metadata
  remains in `scripts/devbase.py`, `stacks/security/checks.toml` and `core/tools.toml` with no declarative manifests

### Requirement: Security checks preserve license policy and gate integrity

Security components MUST NOT modify `packs/licenses/`, `core.license-policy`, its reporting boundary, no-hook rule or
`pre-push`/`full` placement, MUST NOT scan licenses or add license rules, and MUST NOT replace Trivy `0.77.0` as the
inventory scanner. Tier adopters MUST keep selected security checks in `full`. Exclusions apply only to
selected delivery outputs.

#### Scenario: License policy stays authoritative and unchanged

- **WHEN** security components are selected, excluded or fail and the license pack is inspected
- **THEN** `packs/licenses/` and `core.license-policy` are unchanged, no security command uses `--scanners license` or
  invokes the license pack, and `core.license-policy` remains mapped in `pre-push`/`full` with no hook when
  both the report and tiers are selected

#### Scenario: Missing security gate mapping is rejected

- **WHEN** a tier adopter’s selected security check is omitted from the Taskfile or its mapped task is removed
  from `full`
- **THEN** gate validation fails non-zero and names the missing `security.*` check or `full` tier requirement

#### Scenario: Excluding a security component removes only its own requirement

- **WHEN** a project excludes `security.secrets` or `security.vulnerabilities` with `exclude_components`
- **THEN** only that component's generated task and gate requirement are omitted, while the other security component
  and selected core checks stay required, including any adopted advisory report schedule
- **AND** on supporting revisions after 0.3.0 a license warning does not mask a failed security command
