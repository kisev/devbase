# Governance Specification (delta)

## Purpose

Makes DevBase itself spec-driven and defines how its specifications act as meta-specifications for consuming projects.
This MODIFIED delta matches the foundation requirement names and records pack boundary/readiness/order rules and the
permissive toolchain admission rule for the license policy rework.

## MODIFIED Requirements

### Requirement: DevBase evolves through OpenSpec changes

Every behavior change in DevBase MUST go through an OpenSpec change in `openspec/changes/<name>/` and MUST archive into
`openspec/specs/`. `openspec validate --all` MUST pass before and after archiving. Shared behavior MUST follow the
approved archive/readiness order: `devbase-foundation` archives first so foundation base specs exist under
`openspec/specs/`, then `license-policy`'s MODIFIED deltas validate and it archives, then `base-source` follows.
Optional packs (Go/TypeScript/Python/Rust test tools, CI, security, VitePress docs-site, bootstrap, Tauri,
`npx skills`) happen as separate follow-up changes, not in core. `license-policy` readiness requires the standalone
pack, generic core boundary, `pre-push`/`full` tier placement, no hook, and green baseline evidence before
archive/adoption.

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
- **THEN** the pack tests, offline prerequisite/deny/unknown fixtures, `task fast` excluding the license check,
  `task pre-push`/`full` including it, no-hook check and both baselines are green and recorded

### Requirement: DevBase specs are meta-specifications

DevBase `openspec/specs/` MUST define shared behavior for consuming projects. A consuming project MUST reference the
applicable DevBase capability/spec instead of duplicating shared requirements, and MUST record any intentional deviation
in its own OpenSpec change. License policy overrides (`[license.policy]` allow/deny/exceptions) are project deviations
and MUST be recorded in the project's OpenSpec change; they MUST NOT silently weaken required gates or bypass
`core.license-policy`. Every future DevBase toolchain addition MUST be verified in the permissive/allow-tier and
clean-install/binary-start tested and recorded in toolchain documentation and both baselines before it is pinned;
non-permissive tools MUST be rejected and no second license scanner may replace Trivy `0.77.0`.

#### Scenario: Project adopts shared behavior by reference

- **WHEN** a project adopts DevBase gate tiers or license policy
- **THEN** its OpenSpec change references the DevBase capabilities and records only project-specific mappings,
  `[license.policy]` deviations and exceptions

#### Scenario: Project deviation is explicit

- **WHEN** a project cannot follow a shared DevBase requirement or wants a license exception
- **THEN** its OpenSpec change names the deviation, the reason and the compensating local behavior, and no required
  pre-adoption or selected component check is removed from `full`

#### Scenario: Toolchain additions require permissive evidence

- **WHEN** a new tool is proposed for DevBase core or any pack
- **THEN** its license MUST be in the allow/permissive tier with clean-install and binary-start evidence recorded before
  pinning; Trivy `0.77.0` (`Apache-2.0`, `aqua:aquasecurity/trivy`) remains the only license inventory scanner
