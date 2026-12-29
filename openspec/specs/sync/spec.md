# sync Specification

## Purpose

Materializes DevBase-owned configuration into consuming repositories deterministically, with provenance, drift detection
and explicit updates instead of hidden network-fetched hooks.

## Requirements

### Requirement: Sync is explicit and deterministic

`task dev:sync` MUST write only selected managed destinations and a schema 3 manifest with their hashes,
components, check keys, configuration fingerprint, `base_fingerprint`, diagnostic `base_revision`, exact
`base_source` and runtime integrity evidence. Only config, gates and manifest SHALL belong under `.devbase/`.
Only explicit local sync MAY upgrade outdated evidence. Unknown schemas MUST fail closed.

#### Scenario: Repeated sync changes nothing

- **WHEN** a project syncs twice at unchanged inputs
- **THEN** the second invocation reports `No changes` and writes no project files

#### Scenario: Dry-run shows the diff and writes nothing

- **WHEN** a sync dry run would create, update or remove files
- **THEN** it lists the plan and leaves project files and manifest untouched

#### Scenario: License pack files and LICENSE are managed destinations

- **WHEN** both license components are selected
- **THEN** `LICENSE` renders holder and year through generic placeholders without license schema logic
- **AND** pack files remain external and are covered by runtime integrity evidence

#### Scenario: Tag resolves to an immutable full commit

- **WHEN** a project syncs an immutable release tag
- **THEN** the resolved commit identifies the exact base

#### Scenario: Manifest records canonical base provenance

- **WHEN** a tag or main is synced
- **THEN** the manifest records only canonical public `https://github.com/kisev/devbase.git` and the resolved
  lower-case 40- or 64-character commit as source, without credentials or moving refs

#### Scenario: Local self-hosted source resolves from local checkout

- **WHEN** DevBase uses `source = "."` and local inputs change
- **THEN** explicit local sync records the local revision and reviewed diff offline subject to edit protection

#### Scenario: Legacy schema versions are outdated and explicitly upgraded

- **WHEN** a version 1 or 2 manifest or a version 3 manifest without runtime evidence is checked
- **THEN** check reports outdated provenance without writing and explicit local sync can upgrade it
- **AND** unknown versions fail naming path and version

#### Scenario: CI sync requires matching fingerprint, commit and clean no-op state

- **WHEN** CI supplies the pinned checkout
- **THEN** sync reports `No changes` only for matching commit, fingerprints and zero planned writes
- **AND** any mismatch fails before writes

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

After explicit installation, selected local hooks MUST run with the pinned tools through prek
and the project’s root `.pre-commit-config.yaml`. Hook execution MUST NOT acquire DevBase or
require a DevBase hook cache. Only explicit setup, update and CI provisioning MAY fetch
the source. The engine MUST use supplied local inputs offline.

#### Scenario: Commit works offline

- **WHEN** a prepared project stages an invalid Python file and commits with no network
- **THEN** the selected Ruff job rejects the commit and the developer can correct the file
- **AND** a missing required binary fails the job without a network repair

#### Scenario: CI setup resolves base_source before invoking engine

- **WHEN** CI needs the pinned base
- **THEN** setup verifies public HTTPS and exact commit and supplies the checkout to check and sync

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

### Requirement: Explicit project ownership of Tombi configuration

With `docs.tombi` selected, `overrides.project_owned_configs = ["tombi.toml"]` MUST preserve the existing root
file and omit it from managed outputs while retaining both required checks, offline jobs and synced base revision
provenance. Omitted or empty selection MUST retain managed defaults.

#### Scenario: Adopt with project rules

- **WHEN** a project opts in and syncs twice at the same revision
- **THEN** the second sync reports no changes, Tombi uses project rules for offline lint and format checks, and
  missing required gate mappings still fail validation

#### Scenario: Transfer ownership

- **WHEN** explicit sync releases a previously managed file, including one edited locally
- **THEN** only its manifest entry is dropped, the file survives even with overwrite resolution, and subsequent
  project edits cause no drift while other managed edits still trigger drift and conflicts

#### Scenario: Guard the transition

- **WHEN** ownership changes before explicit sync
- **THEN** check and pinned sync fail without writes, dry-run preserves all bytes, and reverting to management
  conflicts by default with a different project file

#### Scenario: Reject unsupported ownership

- **WHEN** the list names another destination, `docs.tombi` is unselected, or the opted-in file is missing,
  a directory or a symlink
- **THEN** sync and check, including floating checks, fail without writes

### Requirement: Verify runtime inputs before execution

The synced revision and deterministic runtime digest MUST identify an external private cache. Its inputs
MUST cover the engine, shared launchers, selected templates, checks, hook definitions, tools and selected
pack code and policy. Missing, linked, malformed or changed inputs MUST fail before executing cached code.
The base fingerprint MUST still cover these inputs independently of HEAD.

#### Scenario: Tampered engine or policy

- **WHEN** the engine or selected policy differs from the synced bytes, including by symlink substitution
- **THEN** an offline check fails before any cached code runs and points to explicit setup for recovery

#### Scenario: Shared machine

- **WHEN** projects lock different inputs at one revision or two setups publish the same content
- **THEN** each consumer sees only its complete verified inputs and no persistent source checkout

### Requirement: Retire managed copies safely

Local migration MUST remove only known retired regular files matching recorded ownership and content.
It MUST reject unsafe paths and protect modified and project-owned files even on forced migration.

#### Scenario: Pilot with local changes

- **WHEN** an old managed pack was edited or a destination has a linked ancestor
- **THEN** migration reports the conflict before writes and preserves all files

#### Scenario: Clean migration

- **WHEN** all old runtime copies match their managed hashes
- **THEN** sync retires them without deleting unrelated content or changing project-owned entrypoints

### Requirement: Manifest lists have deterministic wrapping

Sync MUST keep schema 3 provenance and list order intact. It MUST render `profiles`, `components`
and `check_keys` inline when the complete JSON line fits 100 columns, including indentation and
any trailing comma, and otherwise write one item per line.

#### Scenario: Consumer formatting agrees with sync

- **WHEN** a project syncs core with shell.shfmt, python.uv and ci.zizmor at a fixed base revision
- **THEN** Oxfmt 0.84.0 with two spaces and default width accepts the manifest and the next
  preview reports no changes

#### Scenario: Boundary includes punctuation

- **WHEN** a list would produce a 100-column or 101-column line
- **THEN** only the 100-column line stays inline and both round-trip without value changes

### Requirement: Remote apply uses one verified target and refuses mismatches

Remote apply MUST use one verified target commit and include digest and MUST fetch exactly that commit. It MUST refuse
missing or mismatched binding before launching candidate code or writing project files or runtime.

#### Scenario: Remote apply uses exactly the selected target

- **WHEN** a project applies a verified update target commit that differs from the manifest commit
- **THEN** the manifest records that target commit and the runtime contains that commit's verified include bytes

#### Scenario: Mismatched target or include refuses with no writes

- **WHEN** remote apply receives a target whose fetched commit or include digest differs from the verified target
- **THEN** it exits non-zero before launching candidate code or writing project files and runtime

### Requirement: Locked check and pinned CI sync stay separate from apply

Locked offline `dev:check` MUST remain valid from the verified manifest runtime while `main` advances and the
reviewed include checksum stays unchanged. Pinned CI `sync --devbase` without remote semantics MUST remain a clean
no-op only.

#### Scenario: Upstream main advancement does not invalidate a correct locked check

- **WHEN** upstream main advances while the project retains its reviewed include/checksum and verified runtime
- **THEN** offline check of the unchanged project still succeeds without fetching or comparing to the new main

#### Scenario: Pinned CI sync remains separate from apply

- **WHEN** CI runs `sync --devbase <checkout>` without `--remote`
- **THEN** a matching clean no-op prints `No changes`; any planned project or manifest write fails closed

### Requirement: CI direct engine invocations require a verified bound pair

When `CI` is set, direct engine operations that resolve a base source MUST require non-empty matching local
`DEVBASE_SOURCE` and `DEVBASE_TASKFILE` paths, an explicit `--devbase` resolving to that source, and no `--remote`.

#### Scenario: Missing incomplete or mismatched pair fails before source access or writes

- **WHEN** a direct `sync` runs with `CI=true` and a relative configured source after a template change, with a missing
  pair, an incomplete pair or a mismatched taskfile path
- **THEN** it fails non-zero before resolving the source or writing files and the project snapshot is unchanged

#### Scenario: Foreign pair missing devbase or remote option is refused without writes

- **WHEN** a direct `sync` runs with `CI=true` and a foreign pair, a verified pair without `--devbase`, or a verified
  pair with `--remote`
- **THEN** it fails non-zero and leaves the project snapshot unchanged

#### Scenario: Read-only generated helper commands remain callable

- **WHEN** generated checks invoke the engine's read-only `check-shfmt` or `component-enabled` helpers in CI
- **THEN** they do not require their own `--devbase` argument and do not write project files

### Requirement: CI setup is disabled and verified-pair sync stays pinned

When `CI` is set, `setup` MUST be refused before writes and sync with the verified pair MUST remain pinned: clean state
prints exactly `No changes` with no writes, including with `--resolve overwrite` or `--dry-run` applied separately,
while drift, template/fingerprint or commit mismatch or any pending change MUST fail before writes under any option.

#### Scenario: CI setup cannot modify fresh or existing projects

- **WHEN** `setup` runs with `CI=true` with or without a verified pair against a fresh or existing project
- **THEN** it fails non-zero and leaves the project snapshot unchanged

#### Scenario: Verified pair clean sync is a pinned no-op

- **WHEN** a direct or composite engine `sync` runs with the verified pair, matching `--devbase` and a clean manifest
  and working tree, with no options or with `--resolve overwrite` or `--dry-run` applied separately
- **THEN** each run exits zero with exactly `No changes` and leaves the project snapshot unchanged

#### Scenario: Drift and changed templates fail closed under pinned sync

- **WHEN** a verified-pair `sync` sees managed-file drift, a changed base template fingerprint or any pending change,
  with no options or with `--resolve overwrite` or `--dry-run`
- **THEN** it fails non-zero before writes and the project snapshot remains unchanged

### Requirement: Runtime cache recovery preserves a complete verified generation

Runtime publication and recovery MUST serialize cooperating writers for one content-addressed key.
Readers MUST launch only a complete runtime whose files and directory structure match the expected
inputs and fingerprint. Recovery MUST either retain the prior record or publish one complete
verified generation, and MUST refuse unsafe or unrecognized content without moving, copying, or
deleting it.

#### Scenario: Concurrent writers and reader observe verified runtime only

- **WHEN** two cooperating writers publish or restore the same runtime key while a reader checks or
  launches it
- **THEN** each writer succeeds only when the key names a complete verified generation, and the
  reader either refuses or launches only a fully verified generation; no partial or damaged bytes
  are launched

#### Scenario: Valid runtime is reused without mutation

- **WHEN** publication or restore targets a valid runtime record
- **THEN** it succeeds as a no-op and preserves the record's bytes, inode, mode, and modification
  time

#### Scenario: Damaged known-only runtime is interrupted during recovery

- **WHEN** recovery of a damaged record is interrupted before or after a filesystem rename
- **THEN** the expected key contains either the exact prior record or one complete verified
  replacement, never a missing or mixed record; an identical retry succeeds or is a no-op

#### Scenario: Unknown content or links block recovery

- **WHEN** a damaged runtime record contains an unrecognized entry, symlink, hardlink, or unsafe
  cache/key root
- **THEN** recovery refuses without changing or relocating the record or external targets, and
  guarded launch does not execute its bytes

#### Scenario: A symlink in a known runtime path requires owner action

- **WHEN** a known runtime file is replaced with a symlink and `dev:setup` attempts recovery
- **THEN** setup fails closed while preserving the symlink, target bytes, and manifest, and no
  marker from the damaged runtime executes
- **AND** after the owner removes the symlink, an explicit setup retry restores the expected regular
  file

#### Scenario: Concurrent publication leaves only the expected lock entry

- **WHEN** cooperating publishers complete publication of one runtime key
- **THEN** the key parent contains exactly the runtime directory and its expected private,
  single-link regular per-key lock file, with no other leftovers

#### Scenario: Missing expected runtime file is restored

- **WHEN** a runtime record contains only expected regular files and expected directories but one or
  more expected files are missing
- **THEN** recovery publishes one complete verified generation without treating the missing known
  path as unknown content

#### Scenario: Corrupted runtime cannot be launched

- **WHEN** a runtime file has been corrupted and a caller attempts a guarded launch
- **THEN** validation fails before process execution and no marker or other effect from the
  corrupted program appears
