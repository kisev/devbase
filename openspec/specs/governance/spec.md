# governance Specification

## Purpose

Makes DevBase itself spec-driven and defines how its specifications act as meta-specifications for consuming projects.

## Requirements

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

### Requirement: Synced projects expose their base provenance

A project's manifest MUST carry `base_source` (`url`, `commit`), `base_fingerprint` and `base_revision`. `base_source`
MUST use public HTTPS `https://github.com/kisev/devbase.git` without a token and an exact full 40/64-character commit
SHA, never moving refs. Manifests use `schema_version = 3`; legacy versions require explicit sync, unknown versions MUST
fail closed. `dev:check` reports `STALE_BASE` without writing; local `dev:sync` is the reviewed update; pinned CI sync
MUST be a clean no-op.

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

### Requirement: Commits follow Conventional Commits 1.0.0

DevBase commits and commits in projects generated or run via DevBase MUST follow Conventional Commits 1.0.0 using
`<type>[optional scope]: <description>`. Descriptions MUST use concise English imperative mood; body and footer are
optional; breaking changes MUST use `!` and/or a `BREAKING CHANGE:` footer, and messages MUST NOT contain secrets. The
rule applies to subsequent commits without history rewriting, and commits require an explicit operator command.

#### Scenario: Commit header follows the conventional format

- **WHEN** a contributor or agent creates a subsequent commit in DevBase or in a project generated or run via DevBase
- **THEN** the commit header has `<type>[optional scope]: <description>` with an allowed type (`feat`, `fix`, `docs`,
  `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`) and an imperative English description, and a
  free-form message without a valid type and colon is corrected before committing

#### Scenario: Breaking changes are explicit

- **WHEN** a commit introduces a breaking change
- **THEN** its header uses the `!` marker before the colon and/or its footer includes `BREAKING CHANGE:` describing the
  break

#### Scenario: Commit content stays safe and operator-gated

- **WHEN** a commit message includes a body or footer or a commit is requested
- **THEN** the message contains no secrets and the commit is created only on an explicit operator command

#### Scenario: Existing history is not rewritten

- **WHEN** the rule is adopted in a repository with older nonconforming commits
- **THEN** existing commits remain unchanged and the rule applies only to commits created after adoption

### Requirement: Commit convention is documented and inherited without a new gate

DevBase MUST document the commit convention in `AGENTS.md`, `openspec/config.yaml`, `templates/planning-rules/commits.md`,
the governance and planning-rules explanations in English and Russian, and tests. Consuming projects MUST inherit the
rule by copying that copyable fragment or through generated-project agent instructions; sync MUST NOT need to manage
`AGENTS.md`, docs or `openspec/config.yaml`. The rule MUST stay a documented convention without a new required task,
hook, check or tool.

#### Scenario: DevBase documentation and tests state the rule

- **WHEN** the repository guidance, configuration, copyable fragments and bilingual explanations are inspected
- **THEN** each states the Conventional Commits 1.0.0 format, allowed types, breaking-change syntax, English
  imperative descriptions, secret prohibition and scope for DevBase and consuming/generated projects, and tests assert
  the rule and reject stale free-form or new-gate claims

#### Scenario: Consuming and generated projects inherit the rule

- **WHEN** a consuming project copies `templates/planning-rules/commits.md` into its own documentation or a generated
  project composes its `AGENTS.md` from bootstrap agent instructions
- **THEN** the inherited project receives the same Conventional Commits 1.0.0 rule without sync managing its
  `AGENTS.md`, docs or `openspec/config.yaml`

#### Scenario: No new required gate or tool is introduced

- **WHEN** hooks, tasks, CI configuration and tool pins are inspected after this change
- **THEN** existing gates remain unchanged, no Conventional Commits hook, task, CI check or commitlint-style tool is
  added, and the rule remains a documented convention with commits still requiring explicit operator approval
