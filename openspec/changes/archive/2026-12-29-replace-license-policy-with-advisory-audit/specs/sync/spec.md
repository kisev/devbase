# Spec Delta

## MODIFIED Requirements

### Requirement: DevBase provenance is content-based and non-self-referential

The manifest MUST record selected profiles/components, `base_source` (public HTTPS URL and exact full commit SHA), a
deterministic content `base_fingerprint` over actual selected base inputs, and diagnostic `base_revision`. Tags resolve
at sync time and moving refs MUST NOT be stored. `dev:check` MUST compare content fingerprints, not git revisions, so
unchanged content with a new `HEAD` is not stale.

#### Scenario: Self-source commit does not create a sync loop

- **WHEN** DevBase uses itself as the source with `source = "."` and a commit changes `HEAD` without changing rendered
  base inputs
- **THEN** `dev:check` does not report stale base content and `dev:sync` remains a no-op

#### Scenario: Fingerprint covers selected base inputs

- **WHEN** the `base_fingerprint` of a project with selected profiles/components and license pack is inspected
- **THEN** it covers templates, scripts, components, catalog/profile metadata, checks, hooks, tool metadata,
  the selected audit adapter, selected LICENSE template and any active pack metadata
- **AND** revisions after the 0.3.0 policy retirement exclude the retired license-policy.toml
- **AND** altering the verified adapter still fails integrity checks

#### Scenario: Changed base content is reported

- **WHEN** the configured DevBase checkout changes a template, script, component, check, hook, profile check, license
  pack file or tool input
- **THEN** `dev:check` reports recorded and current fingerprints and leaves the project unchanged until explicit sync

#### Scenario: Git revision remains diagnostic only

- **WHEN** two source states have identical rendered base inputs but different git revisions
- **THEN** the content fingerprint remains equal and no stale-base error is emitted solely because the revisions differ

#### Scenario: Base source commit is exact and revision remains diagnostic

- **WHEN** two source states have identical base inputs but different git revisions, or a tag moved after sync
- **THEN** the content fingerprint is compared independently, `base_revision` does not trigger stale detection
  alone, and `base_source.commit` remains the exact stored full commit recorded at sync time
