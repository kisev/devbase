# governance Specification

## Purpose

Makes DevBase itself spec-driven and defines how its specifications act as meta-specifications for consuming projects.

## Requirements

### Requirement: DevBase evolves through OpenSpec changes

Every behavior change in DevBase MUST go through an OpenSpec change in `openspec/changes/<name>/` and MUST archive into
`openspec/specs/`. `openspec validate --all` MUST pass before and after archiving. Changes MUST follow the approved
order and readiness gate: `devbase-foundation` archives first so foundation base specs exist under `openspec/specs/`,
then `license-policy` validates its MODIFIED deltas and archives, then `base-source` validates and archives; optional
packs (Go/TypeScript/Python/Rust test tools, CI, security, VitePress docs-site, bootstrap, Tauri, `npx skills`) happen
only after license-policy and base-source as separate optional packs/changes, not in core. `license-policy` readiness
requires the standalone pack, generic core boundary, `pre-push`/`full` tier placement, no hook, and green baseline
evidence before archive/adoption. Base-source readiness requires the manifest/loader/CLI/check/sync contract,
fail-closed fingerprint verification, CI setup contract fixture, bilingual docs and green baseline evidence before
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
deviation in its own OpenSpec change. License policy overrides (`[license.policy]` allow/deny/exceptions) are project
deviations and MUST be recorded in the project's OpenSpec change; they MUST NOT silently weaken required gates or
bypass `core.license-policy`. Every future DevBase toolchain addition MUST be verified in the permissive/allow-tier
and clean-install/binary-start tested and recorded in toolchain documentation and both baselines before it is pinned;
non-permissive tools MUST be rejected and no second license scanner may replace Trivy `0.77.0`. For base provenance,
projects reference `base_source` and `base_fingerprint` semantics in their own OpenSpec change and record any
pin/update deviation; public HTTPS no-token resolution is the shared default.

#### Scenario: Project adopts shared behavior by reference

- **WHEN** a project adopts DevBase gate tiers, license policy or base-source provenance
- **THEN** its OpenSpec change references the DevBase capabilities and records only project-specific mappings,
  `[license.policy]` deviations, exceptions and pinned `base_source` interactions

#### Scenario: Project deviation is explicit

- **WHEN** a project cannot follow a shared DevBase requirement, wants a license exception or needs a different base
  checkout policy
- **THEN** its OpenSpec change names the deviation, the reason and the compensating local behavior, and no required
  pre-adoption or selected component check is removed from `full`

#### Scenario: Toolchain additions require permissive evidence

- **WHEN** a new tool is proposed for DevBase core or any pack
- **THEN** its license MUST be in the allow/permissive tier with clean-install and binary-start evidence recorded before
  pinning; Trivy `0.77.0` (`Apache-2.0`, `aqua:aquasecurity/trivy`) remains the only license inventory scanner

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

A consuming project's manifest MUST carry `base_source` with fields `url` and `commit` alongside `base_fingerprint`
and diagnostic `base_revision`. For this change the canonical values are
`base_source = { url = "https://github.com/kisev/devbase.git", commit = "<full 40- or 64-char commit SHA>" }`. The
commit MUST be an exact full commit SHA; tags MAY be resolved at sync time but moving refs MUST NOT be stored.
Manifests use `schema_version = 3`; legacy `schema_version = 1` and `2` manifests without `base_source` MUST be
accepted as outdated and upgraded only by explicit local sync, while unknown/unsupported versions MUST fail closed
naming the manifest path and version. Local self-hosted DevBase keeps `source = "."`. The later CI composite/setup
contract MUST resolve the public HTTPS `base_source.url` without a token, check out the exact `base_source.commit`
into a cache/temp directory and pass `--devbase <checkout>` to `dev:check` and `dev:sync`; the engine MUST recompute
the fingerprint from that checkout. `dev:check` reports `STALE_BASE`/outdated and MUST NOT write; local explicit
`dev:sync` is the reviewed update flow and writes the new provenance/managed diff; pinned CI `dev:sync` MUST fail
closed before writes on fingerprint or commit mismatch and on any planned file or manifest change (clean no-op state
required), otherwise requiring the explicit reviewed update flow. Hooks MUST NOT fetch, and an offline manifest-only
check MUST be rejected because it cannot detect base drift or fingerprint. Outdated base provenance MUST require
explicit sync.

#### Scenario: Outdated base is visible before update

- **WHEN** DevBase gains new base content and the project has not synced
- **THEN** `dev:check` reports recorded and current fingerprints and does not rewrite project files

#### Scenario: CI setup checks out the exact public commit

- **WHEN** CI setup resolves `base_source`
- **THEN** it uses public HTTPS `https://github.com/kisev/devbase.git` without a token, checks out the exact full
  commit SHA into cache/temp, and passes `--devbase` to `dev:check`/`dev:sync`; no moving ref is checked out

#### Scenario: Check reports mismatch, local sync updates and pinned CI fails closed

- **WHEN** the checked-out base produces a different `base_fingerprint` than the manifest records
- **THEN** `dev:check` exits non-zero naming recorded/current fingerprints and writes nothing; local explicit `dev:sync`
  applies the reviewed update and writes new provenance/managed diff; pinned CI `dev:sync` exits non-zero before writes
  and requires a clean no-op state via the explicit reviewed update flow

#### Scenario: Legacy manifests are outdated and unknown versions fail closed

- **WHEN** the manifest uses `schema_version = 1` or `2`, or an unknown/unsupported schema version
- **THEN** `dev:check` reports outdated for legacy versions without writes and explicit local `dev:sync` upgrades to
  version `3`; unknown/unsupported versions fail closed naming the manifest path and version with no writes

#### Scenario: Local self-hosted DevBase remains offline

- **WHEN** DevBase uses `source = "."` locally
- **THEN** `base_source` resolves from the local checkout with exact commit and content fingerprint, no network fetch
  occurs in hooks or engine commands, and an offline manifest-only check is rejected
