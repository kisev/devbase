# Spec Delta

## MODIFIED Requirements

### Requirement: DevBase evolves through OpenSpec changes

Every behavior change in DevBase MUST go through an OpenSpec change in `openspec/changes/<name>/` and MUST archive into
`openspec/specs/`. `openspec validate --all` MUST pass before and after archiving. Changes MUST follow the approved
order: `devbase-foundation` archives first, then `license-policy` and `base-source`, with optional packs (stacks, CI,
security, docs-site, bootstrap, Tauri, `npx skills`) only after them as separate changes, not in core.

#### Scenario: Shared behavior change has a spec delta

- **WHEN** a change alters sync behavior, profile composition, gate semantics, pack boundaries or planning rules
- **THEN** the change includes the corresponding delta spec, is validated, and updates `openspec/specs/` on archive

#### Scenario: Pure hygiene change is explicitly marked

- **WHEN** a change only reforms repository hygiene without changing observable behavior
- **THEN** it records `skip_specs: true` with a reason and still passes validation

#### Scenario: Changes validate and archive in dependency order

- **WHEN** `license-policy` has MODIFIED deltas for foundation capabilities while `devbase-foundation` is not yet
  archived
- **THEN** validation reports the missing base requirements and `license-policy` archives only after
  `devbase-foundation` archives; optional packs remain separate changes after `license-policy` and `base-source`

#### Scenario: License policy readiness is evidenced

- **WHEN** the license policy rework is proposed for archive or adoption
- **THEN** the pack tests, offline reporting and failure fixtures, `task fast` excluding the license check,
  `task pre-push`/`full` including it, no-hook check and both baselines are green and recorded

#### Scenario: Base source archives after prerequisites and before optional packs

- **WHEN** base-source has MODIFIED deltas against foundation capabilities while foundation or license-policy are not
  archived
- **THEN** validation reports missing base requirements and base-source archives only after `devbase-foundation` and
  `license-policy`; optional packs remain separate follow-up changes, not core

#### Scenario: Base-source readiness is evidenced

- **WHEN** base-source is proposed for archive or adoption
- **THEN** manifest schema/loader/CLI/check/sync tests (including legacy v1/v2 outdated upgrade and unknown schema
  fail-closed), tag resolution, check stale reporting without writes, local explicit update, pinned CI mismatch and
  planned-drift fail-closed gating, CI setup exact-commit checkout fixture, hooks no-fetch checks, bilingual docs
  checks, both baselines and `openspec validate --all` are green and recorded

### Requirement: DevBase specs are meta-specifications

DevBase `openspec/specs/` MUST define shared behavior for consuming projects. A consuming project MUST reference the
applicable DevBase capability/spec instead of duplicating shared requirements, and MUST record any intentional
deviation in its own OpenSpec change. DevBase tool additions require license review, clean installation and binary start
before pinning. Separate tool selection criteria still apply. The advisory report never vetoes publication.

#### Scenario: Project adopts shared behavior by reference

- **WHEN** a project adopts DevBase gate tiers, license policy or base-source provenance
- **THEN** its OpenSpec change references the DevBase capabilities and records only project-specific mappings,
  legacy license settings, coverage expectations and pinned `base_source` interactions

#### Scenario: Project deviation is explicit

- **WHEN** a project cannot follow a shared DevBase requirement, changes audit scope or needs a different base
  checkout policy
- **THEN** its OpenSpec change names the deviation, the reason and the compensating local behavior, and no required
  pre-adoption or selected component check is removed from `full`

#### Scenario: Toolchain additions require permissive evidence

- **WHEN** a new tool is proposed under the DevBase permissive pin selection criteria
- **THEN** maintainers review the tool license and intended use with clean-install and binary-start evidence
- **AND** supporting revisions after 0.3.0 do not use the retired license tables for admission

#### Scenario: License overrides and base provenance remain recorded deviations

- **WHEN** a project migrates legacy license overrides or records base provenance pin/update deviations
- **THEN** the deviation and reason are recorded in the project's OpenSpec change, public HTTPS no-token resolution stays
  the shared default, and existing project-specific checks remain visible for separate migration
