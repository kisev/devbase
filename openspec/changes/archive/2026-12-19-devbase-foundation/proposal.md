# Proposal

## Why

Every repository currently re-invents its development baseline: Taskfile facades, lefthook jobs, linter configuration, tool
versions and verification tiers drift between `vibe`, `gitlaw`, `skills` and future projects. The drift produces
duplicated maintenance, inconsistent agent instructions and gates that are too heavy at the wrong moment, while there is
no single place where the shared process can be reviewed or evolved. DevBase is created as that place, and it must
itself be developed through OpenSpec so its behavior is specified before it is propagated into consuming repositories.

## What Changes

- **Spec-driven base repository**: DevBase is initialized with OpenSpec; its `openspec/specs/` are the canonical
  meta-specifications for shared development behavior, and every base change follows proposal -> delta specs -> design ->
  tasks -> implementation -> archive.
- **Composable components and profiles**: templates and executable checks are independently selectable named
  components; profiles (`core`, `docs`, `shell`, `python`, `rust`, `node`) are additive presets over those components.
  A project declares profiles and/or individual components, exclusions and extensions in `.devbase/config.toml`, and
  DevBase itself dogfoods this selection.
- **Deterministic materialization**: DevBase is the template source; consuming repositories receive managed files through
  an explicit `task dev:sync` that records provenance, hashes and a content fingerprint of the base in a manifest and
  supports dry-run. `task dev:check` detects drift and stale base content. Hooks never fetch configs from the network.
- **Managed vs project-owned boundary**: DevBase owns only declared managed files; project-owned tasks, configs, source
  and documentation stay in the project. Local Taskfile includes may compose the managed fragment without network access.
- **Verification tiers**: shared gates are partitioned into `fast`, `pre-push` and `full` tiers. Repartitioning MUST NOT
  remove checks; the full gate remains mandatory before merge. Generative LLM/OCR review is not a commit hook.
- **Executable profile contracts**: each profile defines not only configuration files but also the required checks and
  their tier mapping, so adoption cannot silently produce a gate that never invokes the selected tools.
- **Reproducible toolchain**: every pinned tool declaration is validated against an actual clean installation and
  invocation; registry-only or uninstalled placeholder versions are not accepted as a baseline.
- **Provenance without self-reference**: the base fingerprint is derived from source content, not only `git HEAD`, so a
  self-hosted DevBase checkout does not enter a commit/sync/stale-base loop after committing its own manifest.
- **Evidence-based baseline**: merge-gate evidence includes the actual lint, format, type, validation and test commands
  that ran and their results; unit tests alone are not accepted as proof that the profile gates work.
- **Parallel planning rules**: OpenSpec authoring rules require owned paths, dependencies, contracts, acceptance tests and
  serialization points so changes can be decomposed into independently mergeable tasks before implementation starts.
- **Pilot**: the first consuming project is `vibe`; its adoption is a separate OpenSpec change in that repository and
  includes before/after measurement of the current verification stages.

Out of scope for this change: the task orchestrator/control plane, Paperclip integration, remote Taskfile/lefthook
includes fetched at commit time, merge-queue implementation, and changes inside consuming repositories.

## Capabilities

### New Capabilities

- `profiles`: composable profile selection, toolchain pins, project overrides and deterministic materialization inputs.
- `sync`: managed-file materialization, provenance manifest, drift detection, dry-run and explicit base updates.
- `gates`: fast/pre-push/full verification tiers, deterministic hooks and non-weakening rules.
- `planning-rules`: OpenSpec authoring rules that make changes parallelizable and merge-safe.
- `governance`: spec-driven evolution of DevBase and the meta-spec contract with consuming projects.

### Modified Capabilities

- none.

## Impact

- New repository `devbase`: `openspec/`, `core/`, `stacks/`, `scripts/devbase.py`, `templates/`, `taskfile.yml`,
  `lefthook.yml`, tests and documentation.
- Consuming repositories (`vibe` first, later `gitlaw` and `skills`): new `.devbase/` configuration/manifest, generated
  managed files and a local Taskfile include; project-specific tasks and docs remain project-owned.
- Process: DevBase changes become OpenSpec changes; every consuming project's adoption or deviation is recorded in its own
  OpenSpec change with a reference to the DevBase base revision.
- Non-goals: no orchestration platform, no new task queue and no replacement for Paperclip/gitlaw.
