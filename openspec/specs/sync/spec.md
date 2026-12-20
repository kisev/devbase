# sync Specification

## Purpose

Materializes DevBase-owned configuration into consuming repositories deterministically, with provenance, drift detection
and explicit updates instead of hidden network-fetched hooks.

## Requirements

### Requirement: Sync is explicit and deterministic

`task dev:sync` MUST materialize only files managed for selected profiles/components and record each destination,
rendered hash, selected components, `base_fingerprint`, `base_revision` and `base_source` in `.devbase/manifest.json`
(`schema_version = 3`). Legacy versions MUST be outdated, upgraded only by explicit sync; unknown versions MUST fail
closed. Repeated sync MUST be a no-op; explicit local sync is the reviewed update; pinned CI sync MUST match
fingerprint/commit and be a clean no-op.

#### Scenario: Repeated sync changes nothing

- **WHEN** `task dev:sync` runs twice in a row against an unchanged project and DevBase source
- **THEN** the first run writes managed files and the manifest with `base_source`, and the second run reports no
  changes and writes no files

#### Scenario: Dry-run shows the diff and writes nothing

- **WHEN** `task dev:sync --dry-run` runs
- **THEN** it prints files that would be created, updated or removed and leaves the working tree and manifest
  unchanged

#### Scenario: License pack files and LICENSE are managed destinations

- **WHEN** a project selects `core.license` and `core.license-policy` and runs `task dev:sync`
- **THEN** `LICENSE`, `.devbase/packs/licenses/license_policy.py` and
  `.devbase/packs/licenses/license-policy.toml` are materialized from `packs/licenses/` and recorded in the manifest,
  and `LICENSE` renders configured holder/year through generic placeholders without license schema validation

#### Scenario: Tag resolves to an immutable full commit

- **WHEN** a project syncs from a DevBase source described by a tag such as `1.2.3`
- **THEN** the manifest stores the resolved full 40- or 64-character commit SHA in `base_source.commit` and never
  stores the moving tag or branch name

#### Scenario: Manifest records canonical base provenance

- **WHEN** sync writes `.devbase/manifest.json` from a public source or a tag
- **THEN** `base_source.url` is canonical public HTTPS `https://github.com/kisev/devbase.git` with no token,
  `base_source.commit` is a full 40- or 64-character lowercase SHA resolved at sync time and moving refs are never
  stored, and the manifest records managed destination hashes, selected components, `base_fingerprint` and diagnostic
  `base_revision` with `schema_version = 3`

#### Scenario: Local self-hosted source resolves from local checkout

- **WHEN** DevBase uses `source = "."` locally and local base content changes
- **THEN** `base_source` resolves from the local checkout, explicit local sync writes the new provenance/managed diff
  subject to local-edit conflict protection, and no network fetch occurs

#### Scenario: Legacy schema versions are outdated and explicitly upgraded

- **WHEN** a project manifest has `schema_version = 1` or `2` without `base_source`
- **THEN** `dev:check` reports `OUTDATED .devbase/manifest.json` and writes nothing, explicit local `dev:sync` upgrades
  it to `schema_version = 3`, and an unknown/unsupported schema version fails closed naming the path and version

#### Scenario: CI sync requires matching fingerprint, commit and clean no-op state

- **WHEN** a CI job runs `dev:sync --devbase <exact-commit-checkout>` with matching fingerprint and commit and no
  planned changes
- **THEN** sync reports no changes; when the fingerprint or commit differs, or any file/manifest change is required, CI
  sync fails closed before writes and requires the explicit reviewed update flow instead of auto-updating

### Requirement: Drift is visible

`task dev:check` MUST compare the working tree and manifest against selected profile/component output and current base
inputs, recomputing `base_fingerprint` from the supplied local base checkout rather than relying only on git revision.
It MUST report drift and `base_source` problems, exit non-zero without writing, and report `STALE_BASE`/outdated when
fingerprints differ. Pinned CI sync MUST fail closed; explicit local sync is the reviewed update; offline manifest-only
check MUST be rejected.

#### Scenario: Managed file was edited by hand

- **WHEN** a file listed in the manifest differs from its recorded rendered hash
- **THEN** `task dev:check` reports the path as modified and exits non-zero without changing the file

#### Scenario: Missing, modified and undesired destinations are reported

- **WHEN** managed files are missing or modified, an undesired destination exists, or `base_source` has a schema or
  commit problem
- **THEN** `task dev:check` reports each problem, exits non-zero naming recorded/current fingerprints where relevant,
  and writes nothing

#### Scenario: Changed license pack content is reported

- **WHEN** a selected file under `packs/licenses/` changes so the base fingerprint no longer matches the manifest
- **THEN** `task dev:check` reports the recorded and current fingerprints, exits non-zero and leaves project files
  unchanged until an explicit sync

#### Scenario: Check reports stale content and local explicit sync updates it

- **WHEN** the local base checkout recomputes a different `base_fingerprint` than the manifest records
- **THEN** `dev:check` reports `STALE_BASE`/outdated with recorded and current fingerprints and writes nothing; local
  explicit `dev:sync` writes the new provenance and managed diff as the reviewed update flow

#### Scenario: Pinned CI sync fails closed on mismatch or planned drift

- **WHEN** a pinned `dev:sync --devbase <checkout>` sees a fingerprint/commit mismatch or would create, update, remove,
  conflict or change the manifest
- **THEN** it exits non-zero before writing, requires a clean no-op state, and directs the operator to `dev:check`,
  drift fixes and the explicit reviewed update flow

#### Scenario: Offline manifest-only check is rejected

- **WHEN** a caller attempts to check only the manifest without a local base checkout for fingerprint recomputation
- **THEN** the command fails closed explaining that base drift and fingerprint verification require the base source

### Requirement: Local edits are protected on sync

When a managed destination differs from both its previously recorded hash and the newly rendered output, sync MUST
refuse to overwrite it by default and MUST list the conflicting paths. Explicit resolution MUST be possible without
affecting project-owned files. An existing unmanaged `LICENSE` MUST be treated as a conflict when `core.license` is
selected; an excluded `core.license` leaves the project's own license untouched.

#### Scenario: Conflicting managed file blocks sync

- **WHEN** a managed file or an unmanaged existing `LICENSE` was locally modified and a newer DevBase output would
  replace it
- **THEN** sync stops with a non-zero exit, names the file and leaves all other files untouched unless overwrite
  resolution is explicitly requested

#### Scenario: Project-owned files are never written

- **WHEN** sync runs with any profile selection
- **THEN** it writes only destinations declared in the manifest and never edits project-owned files; excluding
  `core.license` preserves an existing project `LICENSE`

### Requirement: Hooks do not depend on the network

Commit and push hooks generated or included by DevBase MUST NOT fetch DevBase, `base_source`, packs or any
configuration over the network. `base_source` HTTPS resolution and exact-commit checkout happen only in the CI
composite/setup or caller-provided local checkout and are passed to VCS commands as `--devbase <checkout>`. The engine
MUST read only the supplied local checkout and MUST NOT perform network fetches in `check`, `sync` or render paths.

#### Scenario: Commit works offline

- **WHEN** a developer commits in a repository with DevBase hooks installed and no network access
- **THEN** commit hooks run from local managed files and complete or fail based only on local checks without resolving
  or fetching `base_source`

#### Scenario: CI setup resolves base_source before invoking engine

- **WHEN** a CI job needs the DevBase base source
- **THEN** the CI setup resolves public HTTPS `base_source.url` without a token, checks out the exact
  `base_source.commit` into a cache/temp directory, and passes that directory via `--devbase` to `dev:check` and
  `dev:sync`; hooks and engine themselves perform no fetch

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
  `packs/licenses/license_policy.py`, `packs/licenses/license-policy.toml`, `packs/licenses/LICENSE.tmpl` and selected
  pack metadata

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
