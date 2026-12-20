# Security Specification (delta)

## Purpose

Defines the optional security profile, its selected-component secret and offline vulnerability checks, redaction and
offline database prerequisites, gate integrity, license-policy/CI/stack boundaries, offline tests and bilingual
security documentation and baseline evidence.

## ADDED Requirements

### Requirement: Optional security profile provides selected-component checks

The profile catalog MUST add an optional `security` profile over check-only components `security.secrets` and
`security.vulnerabilities` in the centralized catalog. The profile MUST NOT be selected by a `core`-only project, and
the `security` preset MUST equal selecting both components explicitly.

#### Scenario: Core-only selection has no security components

- **WHEN** a project selects only `profiles = ["core"]` and runs sync or check
- **THEN** the manifest, generated tasks and gate requirements contain neither `security.secrets` nor
  `security.vulnerabilities`, and existing core checks, hooks and gates are unchanged

#### Scenario: Security preset equals its components

- **WHEN** a project selects `profiles = ["core", "security"]` and another selects `core` with components
  `security.secrets` and `security.vulnerabilities`
- **THEN** both produce the same generated security tasks, `[profile_checks]` requirements and manifest component
  selection, with no security artifacts or hook snippets materialized

#### Scenario: Security components stay selectable and centralized

- **WHEN** a project adds or excludes an individual security component, or the catalog is inspected
- **THEN** only the effective selection renders its check task and gate requirement, while profile/component metadata
  remains in `scripts/devbase.py`, `stacks/security/checks.toml` and `core/tools.toml` with no declarative manifests

### Requirement: Secret scanning uses pinned gitleaks with redaction in full tier

`security.secrets` MUST declare check id `secrets` with tool `gitleaks`, command
`gitleaks dir . --redact --no-banner --exit-code 1`, tiers `["full"]` only, and generated task
`dev:check-security-secrets`. It MUST reuse `gitleaks = "8.30.1"` without adding a pin or duplicate hook.

#### Scenario: Gitleaks task contract and gate mapping

- **WHEN** a project selects `security.secrets` and runs sync
- **THEN** `.devbase/taskfile.yml` contains `dev:check-security-secrets` invoking the exact redacted command, and
  `[profile_checks]` maps `"security.secrets"` to `dev:check-security-secrets` with that task present in `full`

#### Scenario: Secret check stays out of fast, pre-push and hooks

- **WHEN** generated tasks and `.devbase/lefthook.yml` are inspected for a project selecting `security`
- **THEN** `dev:check-security-secrets` appears only in `full` (not `fast` or `pre-push`), no `security.secrets` hook
  snippet exists, and the existing `core.lefthook` staged `secret-scan` hook remains the only secret hook

#### Scenario: Redaction is mandatory and fixtures contain no secrets

- **WHEN** the security check is exercised with a fake gitleaks binary on a finding and tests/docs are inspected
- **THEN** the command arguments include `--redact`, `--no-banner` and `--exit-code 1`, findings fail non-zero, raw
  secret values are not echoed, and fixtures/docs contain no secret material

### Requirement: Vulnerability scanning uses pinned Trivy offline in full tier

`security.vulnerabilities` MUST declare check id `vulnerabilities` with tool `trivy`, command
`trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update --skip-version-check --exit-code 1 .`,
tiers `["full"]` only, and generated task `dev:check-security-vulnerabilities`. It MUST reuse `trivy = "0.77.0"`.

#### Scenario: Trivy task contract, tiers and gate mapping

- **WHEN** a project selects `security.vulnerabilities` and runs sync
- **THEN** `.devbase/taskfile.yml` contains `dev:check-security-vulnerabilities` with the exact offline command,
  `[profile_checks]` maps `"security.vulnerabilities"` to that task in `full`, and the check is absent from
  `fast`/`pre-push` and has no hook

#### Scenario: Missing offline database fails closed

- **WHEN** the check runs with the exact offline command and the Trivy vulnerability database/cache is missing or
  unavailable
- **THEN** the check exits non-zero with a database/cache error and is never reported as a clean scan; the check does
  not download a database, and a cached-database fixture passes only when the simulated cache is present

#### Scenario: Offline prerequisite and provisioning are documented

- **WHEN** a reader consults either security reference page
- **THEN** both locales document the pre-populated Trivy cache prerequisite (for example `TRIVY_CACHE_DIR` with
  `trivy fs --download-db-only --cache-dir "$TRIVY_CACHE_DIR" .` in a separate online setup step), fail-closed
  missing-DB behavior, offline flags and that no hook or unit fixture fetches the database

### Requirement: Security checks preserve license policy and gate integrity

Security components MUST NOT modify `packs/licenses/`, `core.license-policy`, its tiers, overrides, no-hook rule or
`pre-push`/`full` placement, MUST NOT scan licenses or add license rules, and MUST NOT replace Trivy `0.77.0` as the
sole scanner pin. Selected security checks MUST remain required in `full`; exclusions MUST remove only their own tasks.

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
  and all selected core and license checks remain required

### Requirement: Security pack keeps CI and stack integration boundaries explicit

This change MUST NOT add CI workflow files, composite actions or workflow linters, and MUST NOT add stack-specific
scanner components. Documentation MUST state that the later CI security stage owned by `ci-pack` reuses these commands,
pins and redaction rules with separately provisioned offline cache, and that stack-specific security work belongs to
`stack-expansion`; docs MUST NOT claim an unimplemented workflow file exists.

#### Scenario: CI boundary reuses the same security contract

- **WHEN** the change and documentation are reviewed before `ci-pack` implementation
- **THEN** no workflow files are added, and docs describe the `ci-pack` security stage as an integration boundary that
  calls the same gitleaks/Trivy commands and pins with a separately provisioned cache and no license-policy replacement

#### Scenario: Stack-specific scanners stay out of this change

- **WHEN** the security profile, checks and docs are inspected
- **THEN** no stack-specific vulnerability component, scanner pin, check or guidance is added, and the toolchain pins
  and `mise.toml` remain unchanged apart from registering the new security profile over existing gitleaks and Trivy

### Requirement: Security behavior has offline tests and bilingual docs/evidence

The change MUST add `tests/test_security.py` with offline fake-binary and command-contract coverage and MUST update
EN/RU security documentation, toolchain/license boundary pages and both baseline pages with exact evidence.

#### Scenario: Offline security test suite covers contracts and failures

- **WHEN** `tests/test_security.py` runs offline with unreachable proxies and no network
- **THEN** it covers exact commands/tools/tiers, generated tasks, gate mappings and missing mapping/full rejection,
  selection and exclusions, offline Trivy missing-DB failure and cached-DB pass, gitleaks redaction wiring, absence of
  duplicate hooks, unchanged license-policy gates, and no secret material in fixtures or docs

#### Scenario: Bilingual docs and baselines record security evidence

- **WHEN** implementation docs and both baseline pages are inspected before archive
- **THEN** EN/RU pages with language-switch links document the security profile/components, commands, `full`-only tiers,
  exclusions, redaction, offline DB prerequisite/fail-closed behavior, license/CI boundaries, and both baselines record
  exact commands, exit codes and durations for security fixtures, existing pin binary starts, gates and required tiers
  without hiding failures

#### Scenario: Advisory verify closeout is recorded without automatic archive

- **WHEN** the change is declared ready for archive
- **THEN** `task full` and `openspec validate --all` pass, advisory `openspec-verify-change` (`opsx verify`) result is
  recorded with CRITICAL findings fixed, and no commit or archive occurs without explicit operator approval
