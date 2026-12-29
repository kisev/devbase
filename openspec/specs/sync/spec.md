# sync Specification

## Purpose

Materializes DevBase-owned configuration into consuming repositories deterministically, with provenance, drift detection
and explicit updates instead of hidden network-fetched hooks.

## Requirements

### Requirement: Local edits are protected on sync

Before applying a local refresh, sync MUST verify all affected paths. It MAY fill new, unoccupied
paths and replace selected editable files recoverable from HEAD. It MUST refuse conflicting or
uncertain destinations before any writes, preserve unrelated work and never automatically stage,
merge or commit files. Existing license and executable input protections MUST remain in force.

#### Scenario: Project-owned files are never written

- **WHEN** an unselected project file exists alongside refreshable settings
- **THEN** sync leaves the project file untouched even if the template catalog contains its name

#### Scenario: Review an update in Git

- **WHEN** a committed Ruff limit of 120 differs from the template and the template now targets
  py313
- **THEN** sync can offer the new defaults, the project can recover 120 in Git and keep py313, and
  checks accept the reconciled result

#### Scenario: Explicit refresh is repeatable

- **WHEN** the project commits a customization then explicitly refreshes the same template again
- **THEN** preview may offer the same defaults and shows the affected path before replacement

#### Scenario: Conflicting managed file blocks sync

- **WHEN** an affected path contains staged, unstaged, partially staged, untracked or ignored work,
  a tracked deletion, a link or uncertain recoverability
- **THEN** the entire operation fails before writes even with overwrite resolution and reports the
  affected paths

#### Scenario: Independent work

- **WHEN** a new destination is empty and unrelated files have pending changes
- **THEN** delivery can create that destination without touching unrelated paths or the index

#### Scenario: License collision

- **WHEN** the project already has a different LICENSE
- **THEN** selection of the template reports a conflict and exclusion leaves the file untouched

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

### Requirement: Explicit project ownership of Tombi configuration

With docs.tombi selected, a project MUST be able to opt out of refreshing the existing root
tombi.toml through Taskfile settings. Lint and format checks MUST still run against it. Omitting
the opt-out retains ordinary editable delivery.

#### Scenario: Guard the transition

- **WHEN** a maintainer resumes template refresh while local edits are pending
- **THEN** preview preserves all bytes and application fails before writing

#### Scenario: Transfer ownership

- **WHEN** a project elects to maintain its own tombi.toml
- **THEN** the file is omitted from refresh and no ownership record needs changing

#### Scenario: Adopt with project rules

- **WHEN** a project opts out of delivery and explicitly refreshes twice
- **THEN** the file survives unchanged and both offline checks use the project rules

#### Scenario: Reject unsupported ownership

- **WHEN** the option names an unsupported path, the component is absent or tombi.toml is missing,
  linked or not a regular file
- **THEN** setup, check and refresh reject the invalid selection before writing

### Requirement: Verify runtime inputs before execution

The reviewed source revision and verified runtime content MUST identify any external cache. Inputs
MUST cover the engine, selected templates, checks, hook definitions, tools and selected pack
code. Missing, linked, malformed or changed inputs MUST fail before executing cached code.
Validation MUST use trusted source evidence independent of the cache and consumer history.

#### Scenario: Tampered engine or policy

- **WHEN** the engine or selected pack differs from the verified source, including by symlink substitution
- **THEN** an offline check fails before any cached code runs and points to explicit setup for recovery

#### Scenario: Shared machine

- **WHEN** projects lock different inputs at one revision or two setups publish the same content
- **THEN** each consumer sees only its complete verified inputs and no persistent source checkout

### Requirement: Remote apply uses one verified target and refuses mismatches

Remote apply MUST use one reviewed exact source commit and verified include digest. Missing or
mismatched binding MUST fail before candidate execution, publication of a runtime or project
writes.

#### Scenario: Remote apply uses exactly the selected target

- **WHEN** the Taskfile points at a newly reviewed target
- **THEN** preview and apply use precisely that commit and its verified include

#### Scenario: Mismatched target or include refuses with no writes

- **WHEN** the fetched commit or include differs from the reviewed inputs
- **THEN** the operation fails before executing candidate code or modifying project files

### Requirement: Locked check and pinned CI sync stay separate from apply

An offline check MUST use the reviewed source even if the upstream branch advances. In CI, pinned
sync MUST only verify inputs and MUST NOT reapply templates.

#### Scenario: Upstream main advancement does not invalidate a correct locked check

- **WHEN** upstream advances after provisioning
- **THEN** an offline check still uses the reviewed source and never fetches a replacement

#### Scenario: Pinned CI sync remains separate from apply

- **WHEN** CI verifies a project with valid customized settings
- **THEN** verification succeeds without refreshing any file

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

In CI, setup MUST refuse before writes. Sync MUST require the verified local pair and check
required inputs without writing under any option. On success it MUST report No changes. A
mismatched source, altered executable input or invalid mandatory configuration MUST fail.

#### Scenario: CI setup cannot modify fresh or existing projects

- **WHEN** CI requests setup with either a fresh or a configured checkout
- **THEN** setup fails before any write

#### Scenario: Verified pair clean sync is a pinned no-op

- **WHEN** CI requests sync with a valid source pair and approved custom settings, including dry-run
  or overwrite resolution
- **THEN** the project stays unchanged and the result is No changes

#### Scenario: Drift and changed templates fail closed under pinned sync

- **WHEN** CI requests sync after source substitution or executable input corruption
- **THEN** validation fails without writing even when overwrite was requested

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
- **THEN** setup fails closed while preserving the symlink, target bytes and project files, and no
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

### Requirement: Explicit delivery to native destinations

On the supporting revision after 0.3.0, setup and sync MUST use the reviewed root Taskfile and
selected templates at standard paths. They MUST NOT create or require .devbase, a manifest or
equivalent private project state. Only explicit local sync MAY refresh existing editable
destinations.

#### Scenario: New project

- **WHEN** the root Taskfile selects Ruff and the project has no prior installation
- **THEN** setup can deliver missing defaults and check works without a hidden DevBase directory

#### Scenario: Preview matches delivery

- **WHEN** a local sync previews new and changed files at a reviewed revision
- **THEN** it lists affected paths without writes and apply uses the same selection and verified
  inputs

#### Scenario: Repeat delivery

- **WHEN** all selected destinations already contain the offered bytes
- **THEN** sync leaves them unchanged and reports no pending changes

#### Scenario: Deselect a setting

- **WHEN** a component is no longer selected
- **THEN** sync stops offering its settings and leaves existing files intact
- **AND** existing project tasks and custom hooks are reconciled in Git without automatic pruning

### Requirement: Validation respects native configuration

dev:check MUST identify missing or invalid required inputs, broken project mappings and
mismatched executable sources without writing. Differences between a template and editable
project settings MUST NOT alone fail setup, checks or CI. Required checks MUST still use the
actual project files.

#### Scenario: Ruff uses project settings

- **WHEN** a project changes the offered line limit from 100 to 120
- **THEN** repeat setup, validation and CI leave 120 intact and Ruff runs with the project settings

#### Scenario: Invalid settings

- **WHEN** the project settings are malformed or a required file is missing
- **THEN** the relevant check fails and names the problem without silently restoring defaults

#### Scenario: Real failures

- **WHEN** a selected test fails or the runtime has been changed
- **THEN** a customized native configuration does not waive the failure

### Requirement: Reviewed inputs establish source identity

Remote consumers MUST identify the exact public base revision and reviewed Task include checksum
in their root Taskfile. Project history MUST suffice to recover the prior selection and settings.
No update may rely on retained template hashes or private installation history.

#### Scenario: Fresh checkout

- **WHEN** a clean clone restores the reviewed revision with empty caches
- **THEN** the same Taskfile and source produce the same defaults without a prior manifest or
  persistent base checkout

#### Scenario: Local source

- **WHEN** DevBase uses its own reviewed checkout for verification
- **THEN** the candidate checkout identifies its source without embedding its own future commit
