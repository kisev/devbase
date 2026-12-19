# Sync Specification (delta)

## Purpose

Materializes DevBase-owned configuration and pack files into consuming repositories deterministically, with provenance,
drift detection and explicit updates. This MODIFIED delta matches the foundation requirement names and adds the
managed license pack files and LICENSE destination.

## MODIFIED Requirements

### Requirement: Sync is explicit and deterministic

`task dev:sync` MUST materialize only files declared as managed for the project's selected profiles and components. It
MUST record each managed destination, its rendered hash, the selected components, the deterministic content
fingerprint and the diagnostic base revision in `.devbase/manifest.json`. When the license components are selected,
the managed destinations MUST include `LICENSE` rendered from `packs/licenses/LICENSE.tmpl` using generic
`@@CONFIG:license.*@@` placeholders and the selected pack files under `.devbase/packs/licenses/` (including
`license_policy.py` and `license-policy.toml`). Core MUST NOT validate a `license.spdx` field. Running sync again with
the same inputs MUST be a no-op.

#### Scenario: Repeated sync changes nothing

- **WHEN** `task dev:sync` runs twice in a row against an unchanged project and DevBase source
- **THEN** the first run writes managed files and the manifest, and the second run reports no changes and writes no
  files

#### Scenario: Dry-run shows the diff and writes nothing

- **WHEN** `task dev:sync --dry-run` runs
- **THEN** it prints the files that would be created, updated or removed and leaves the working tree and manifest
  unchanged

#### Scenario: License pack files and LICENSE are managed destinations

- **WHEN** a project selects `core.license` and `core.license-policy` and runs `task dev:sync`
- **THEN** `LICENSE`, `.devbase/packs/licenses/license_policy.py` and
  `.devbase/packs/licenses/license-policy.toml` are materialized from `packs/licenses/` and recorded in the manifest,
  and `LICENSE` renders configured holder/year through generic placeholders without license schema validation

### Requirement: Drift is visible

`task dev:check` MUST compare the working tree and manifest against the selected profile/component output and current
base inputs. It MUST report missing managed files, modified managed files, undesired destinations and stale base
content when the content fingerprint changes, and it MUST exit non-zero when drift exists. It MUST NOT rely only on a
git revision comparison.

#### Scenario: Managed file was edited by hand

- **WHEN** a file listed in the manifest differs from its recorded rendered hash
- **THEN** `task dev:check` reports the path as modified and exits non-zero without changing the file

#### Scenario: Changed license pack content is reported

- **WHEN** a selected file under `packs/licenses/` changes so the base fingerprint no longer matches the manifest
- **THEN** `task dev:check` reports the recorded and current fingerprints, exits non-zero and leaves project files
  unchanged until an explicit sync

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

### Requirement: DevBase provenance is content-based and non-self-referential

The manifest MUST record the effective selected profiles/components and a deterministic fingerprint of the base inputs
used to render the files, not only `git HEAD`. The base fingerprint MUST include the selected license pack inputs
(`packs/licenses/license_policy.py`, `packs/licenses/license-policy.toml`, `packs/licenses/LICENSE.tmpl` and selected
pack metadata) together with templates/scripts, selected hooks, catalog/profile metadata, checks and tool metadata.
The git revision MAY be stored only as diagnostic metadata. `dev:check` MUST compare the recorded and current content
fingerprints and MUST NOT require a new sync merely because a self-hosted DevBase checkout received a commit with
unchanged source content.

#### Scenario: Self-source commit does not create a sync loop

- **WHEN** DevBase uses itself as the source and a commit changes `HEAD` without changing the rendered base inputs
- **THEN** `dev:check` does not report stale base content and `dev:sync` remains a no-op

#### Scenario: Changed base content is reported

- **WHEN** the configured DevBase source changes a template, script, profile check, license pack file or tool input
  used by the project
- **THEN** `dev:check` reports the recorded and current fingerprints and leaves the project unchanged until an
  explicit sync

#### Scenario: Git revision remains diagnostic only

- **WHEN** two source states have identical rendered base inputs but different git revisions
- **THEN** the content fingerprint remains equal and no stale-base error is emitted solely because the revisions differ
