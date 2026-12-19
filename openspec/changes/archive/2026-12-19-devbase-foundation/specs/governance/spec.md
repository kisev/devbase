# Governance Specification (delta)

## Purpose

Makes DevBase itself spec-driven and defines how its specifications act as meta-specifications for consuming projects.

## ADDED Requirements

### Requirement: DevBase evolves through OpenSpec changes

Every behavior change in DevBase MUST go through an OpenSpec change in `openspec/changes/<name>/` and MUST archive into
`openspec/specs/`. `openspec validate --all` MUST pass before and after archiving.

#### Scenario: Shared behavior change has a spec delta

- **WHEN** a change alters sync behavior, profile composition, gate semantics or planning rules
- **THEN** the change includes the corresponding delta spec, is validated, and updates `openspec/specs/` on archive

#### Scenario: Pure hygiene change is explicitly marked

- **WHEN** a change only reforms repository hygiene without changing observable behavior
- **THEN** it records `skip_specs: true` with a reason and still passes validation

### Requirement: DevBase specs are meta-specifications

DevBase `openspec/specs/` MUST define shared behavior for consuming projects. A consuming project MUST reference the
applicable DevBase capability/spec instead of duplicating shared requirements, and MUST record any intentional deviation
in its own OpenSpec change.

#### Scenario: Project adopts shared behavior by reference

- **WHEN** a project adopts DevBase gate tiers
- **THEN** its OpenSpec change references the DevBase `gates` capability and records only project-specific mappings and
  deviations

#### Scenario: Project deviation is explicit

- **WHEN** a project cannot follow a shared DevBase requirement
- **THEN** its OpenSpec change names the deviation, the reason and the compensating local behavior

### Requirement: Changes are verified against artifacts before archiving

Before archiving or declaring a change ready, agents SHOULD run the advisory `openspec-verify-change` (`opsx verify`)
implementation-vs-artifacts verification, fix CRITICAL findings and record the verification result in the change or
closeout record. Verify is advisory: it MUST NOT replace or weaken tests, `task fast`, `task pre-push`, `task full` or
`openspec validate --all`, MUST NOT become a required task gate or CI step, and MUST NOT authorize commit or archive
without an explicit operator command. When the verify skill is unavailable, repositories SHOULD document that it can be
enabled with `openspec config profile` and `openspec update`. DevBase MUST ship this guidance in copyable
`templates/planning-rules/` fragments and agent/documentation materials; consuming projects copy it into their own
`AGENTS.md` and OpenSpec workflow because sync does not manage `AGENTS.md`, docs or `openspec/config.yaml`. Archiving
remains operator-only.

#### Scenario: Advisory verify reports findings before archive

- **WHEN** an agent prepares to archive a change or declare it ready
- **THEN** it runs `openspec-verify-change` (or `opsx verify`), fixes CRITICAL findings, records the result and waits
  for explicit operator confirmation before archiving

#### Scenario: Verify does not replace required gates

- **WHEN** the advisory verify report is clean or has only non-critical notes
- **THEN** tests, `task fast`, `task pre-push`, `task full` and `openspec validate --all` still remain mandatory and
  verify is not added as a required gate or CI step

#### Scenario: Verify skill availability is discoverable

- **WHEN** the OpenSpec verify skill is missing in a checkout
- **THEN** the repository guidance explains enabling it via `openspec config profile` and `openspec update`

#### Scenario: Inherited projects receive copyable guidance

- **WHEN** a consuming project adopts DevBase
- **THEN** it copies the advisory verify closeout from the planning-rule fragments and agent/documentation guidance
  into its own `AGENTS.md` and OpenSpec workflow because sync does not manage those files

#### Scenario: Archive still requires operator approval

- **WHEN** verify has been run and its findings are resolved
- **THEN** the change is still not committed or archived without an explicit operator command

### Requirement: Synced projects expose their base provenance

A consuming project's manifest MUST carry the DevBase `base_fingerprint` so the project can report which meta-spec state
it corresponds to; git revision MAY be stored as diagnostic metadata. Updating to newer base content MUST require an
explicit sync that produces a reviewable diff.

#### Scenario: Outdated base is visible before update

- **WHEN** DevBase gains new base content and the project has not synced
- **THEN** `dev:check` reports the project's recorded and current base fingerprints and does not rewrite project files
